"""Échelle de recours du réglage : wrapper DÉTERMINISTE autour de `recommend.py` (ADR 0011 ; protocole figé docs/science/lot4/protocole-echelle-de-recours.md v1.0).

Règle (aucune vérité du procédé, aucun résultat de la porte de validation, aucune donnée hors du rapport d'identification) :
  1. A = réglage de `recommend.calculate` à l'objectif demandé ; B = même modèle, objectif « robust » (Ms <= 1,4 sur tous les coins).
  2. Ensemble M de modèles COMPATIBLES avec les essais : {(K, tau, theta) : SSE conjointe <= SSE(estimé) (1 + p/(N-p) F_{p,N-p}(0,95))}, p = 3, plus le modèle nominal.
     L'erreur de structure est incluse par la SSE OBSERVÉE. C'est une ESTIMATION du pire cas (tirage), pas une garantie (Morari & Zafiriou 1989).
  3. STABILITÉ INTERNE D'ABORD : pour chaque candidat et chaque membre de M, la boucle ÉCHANTILLONNÉE (maintien d'ordre zéro exact, retard fractionnaire,
     intégrale en Euler avant ET arrière) doit être stable ; sinon le candidat est écarté SANS évaluer son Ms.
  4. Ms du pire membre (boucle échantillonnée, pire des deux discrétisations, signes du gain respectés) <= `admissibleMs` (seule constante calibrée).
  5. Le premier candidat admissible de [A, B] est émis ; sinon ABSTENTION avec cause et action. Un réglage instable n'est jamais émis.
Références : Skogestad 2003 (SIMC), Åström & Hägglund 2006 (Ms), Grimholt & Skogestad 2012/2018 (frontière performance/robustesse, utilisée par l'ÉVALUATION),
Morari & Zafiriou 1989 (robustesse sur un ensemble d'incertitude). Les limites d'actionneur déclarées sont REPRISES dans la sortie mais ne servent pas à la décision (v0.1).
"""
import math

import numpy as np
from scipy import stats

import recommend
from sampled_loop import DISCRETISATIONS, worst_peak_sensitivity

VERSION = "0.1.0"
SEED = 20261129                       # figé par le protocole : même entrée -> même sortie
SAMPLES = 3000                        # tirages par échelle
SCALES = (1.0, 2.0, 4.0)              # élargissement successif de la boîte d'échantillonnage
HALF_WIDTH_SIGMAS = 6.0               # demi-largeur de la boîte = 6 écarts types du moteur
MIN_INSIDE = 30                       # on élargit tant que moins de 30 membres sont dans la région de confiance
MEMBER_CAP = 200
CONFIDENCE = 0.95
OBJECTIVES = ("robust", "balanced", "performance")
STABILITY_EPSILON = 1e-9


def _number(x):
    return type(x) in (int, float) and math.isfinite(x)


def _points(trial):
    seconds = np.array([p["seconds"] for p in trial["points"]], dtype=float)
    observed = np.array([p["observed"] for p in trial["points"]], dtype=float)
    return seconds, observed, float(trial["baseline"]), float(trial["inputStep"])


def _prediction(seconds, baseline, step, gain, tau, delay):
    """Réponse indicielle FOPDT ; gain, tau, delay peuvent être des vecteurs (n_tirages, 1)."""
    elapsed = np.maximum(seconds[None, :] - delay, 0.0)
    return baseline + gain * step * (1.0 - np.exp(-elapsed / tau)) * (seconds[None, :] >= delay)


def compatible_models(report, sample):
    """Ensemble M : liste de (gain, tau, delay), le modèle nominal en premier. Déterministe (graine figée)."""
    gain, tau, delay = float(report["gain"]), float(report["tauSeconds"]), float(report["delaySeconds"])
    trials = [_points(report["training"]), _points(report["validation"])]

    def sse(k, t, d):
        total = 0.0
        for seconds, observed, baseline, step in trials:
            total = total + np.sum((observed[None, :] - _prediction(seconds, baseline, step, k, t, d)) ** 2, axis=1)
        return total

    n_total = sum(len(t[0]) for t in trials)
    p = 3
    nominal_sse = float(sse(np.array([[gain]]), np.array([[tau]]), np.array([[delay]]))[0])
    threshold = nominal_sse * (1.0 + p / (n_total - p) * stats.f.ppf(CONFIDENCE, p, n_total - p))
    errors = report.get("standardErrors")
    if errors:
        half = np.array([HALF_WIDTH_SIGMAS * errors["gain"], HALF_WIDTH_SIGMAS * errors["tauSeconds"], HALF_WIDTH_SIGMAS * errors["delaySeconds"]])
    else:
        half = np.array([0.3 * abs(gain), 0.3 * tau, 0.5 * (delay + sample)])
    rng = np.random.default_rng(SEED)
    members = [(gain, tau, delay)]
    inside = 0
    for scale in SCALES:
        draws = rng.uniform(-1.0, 1.0, size=(SAMPLES, 3)) * half[None, :] * scale
        k, t, d = gain + draws[:, 0], tau + draws[:, 1], delay + draws[:, 2]
        valid = (t > 0) & (d >= 0) & (k * gain > 0)
        if np.any(valid):
            values = np.full(SAMPLES, np.inf)
            values[valid] = sse(k[valid, None], t[valid, None], d[valid, None])
            for index in np.nonzero(values <= threshold)[0]:
                members.append((float(k[index]), float(t[index]), float(d[index])))
                inside += 1
        if inside >= MIN_INSIDE:
            break
    return members[:MEMBER_CAP], inside


def sampled_pi_stable(gain, tau, delay, h, kp, ti, scheme):
    """Stabilité de la boucle ÉCHANTILLONNÉE d'un FOPDT avec un PI discret (polynôme caractéristique exact, racines).

    G(z) = gain z^-(m+1) (b0 + b1 z^-1) / (1 - a z^-1), m = floor(delay/h), f = delay - m h, a = exp(-h/tau), c = exp(f/tau), b0 = 1 - c a, b1 = a (c - 1)
    (forme rationnelle de la réponse impulsionnelle du maintien d'ordre zéro de sampled_loop.plant_pulse_response, vérifiée par test).
    PI : C = kp [(1 - x) + (h/ti) g(x)] / (1 - x), x = z^-1, g = x (Euler avant) ou 1 (Euler arrière).
    Stable <=> toutes les racines x de (1 - a x)(1 - x) + kp gain x^(m+1) (b0 + b1 x)[(1 - x) + (h/ti) g(x)] sont de module > 1."""
    m = int(math.floor(delay / h + 1e-12))
    f = max(delay - m * h, 0.0)
    a = math.exp(-h / tau)
    c = math.exp(f / tau)
    b0, b1 = 1.0 - c * a, a * (c - 1.0)
    r = h / ti
    c0, c1 = (1.0 + r, -1.0) if scheme == "backward_euler_integral" else (1.0, r - 1.0)
    kg = kp * gain
    degree = m + 4
    coefficients = np.zeros(degree + 1)                      # puissances croissantes de x
    coefficients[0] += 1.0
    coefficients[1] += -(1.0 + a)
    coefficients[2] += a
    for shift, value in ((m + 1, b0 * c0), (m + 2, b0 * c1 + b1 * c0), (m + 3, b1 * c1)):
        coefficients[shift] += kg * value
    descending = np.trim_zeros(coefficients[::-1], "f")
    if len(descending) < 2:
        return True
    roots = np.roots(descending)
    return bool(len(roots) == 0 or np.min(np.abs(roots)) > 1.0 + STABILITY_EPSILON)


def _candidate_payload(report, sample, objective):
    return dict(family="FOPDT", gain=float(report["gain"]), tauSeconds=float(report["tauSeconds"]), delaySeconds=float(report["delayIntervalSeconds"][1]),
                secondTauSeconds=None, sampleSeconds=sample, standardErrors={k: float(v) for k, v in report["standardErrors"].items()} if report.get("standardErrors") else None,
                objective=objective, derivativeFilterRatio=None, processVariationPercent=None, optimise=False)


def _evaluate(plan, members, sample):
    controller = plan["recommendation"]["controller"]
    kp, ti = controller["kp"], controller["tiSeconds"]
    unstable = 0
    for gain, tau, delay in members:
        for scheme in DISCRETISATIONS:
            if not sampled_pi_stable(gain, tau, delay, sample, kp, ti, scheme):
                unstable += 1
                break
    result = dict(internallyStable=unstable == 0, unstableMembers=unstable, worstPeakSensitivity=None)
    if unstable == 0:                                        # le Ms n'est évalué QUE si la stabilité interne est établie
        result["worstPeakSensitivity"] = float(max(worst_peak_sensitivity(gain, [tau], delay, sample, controller)[0] for gain, tau, delay in members))
    return result


def calculate(payload):
    required = {"report", "sampleSeconds", "objective", "admissibleMs"}
    optional = {"controllerPeriodSeconds", "actuatorLimits"}
    if not isinstance(payload, dict) or not required <= payload.keys() <= required | optional:
        raise ValueError("recourse_input")
    report, sample, objective, admissible = payload["report"], payload["sampleSeconds"], payload["objective"], payload["admissibleMs"]
    if (objective not in OBJECTIVES or not _number(sample) or sample <= 0 or not _number(admissible) or not 1.0 < admissible <= 10.0 or not isinstance(report, dict) or
            not all(key in report for key in ("gain", "tauSeconds", "delaySeconds", "delayIntervalSeconds", "training", "validation")) or
            not all(isinstance(report[k], dict) and report[k].get("points") for k in ("training", "validation")) or report["tauSeconds"] <= 0):
        raise ValueError("recourse_input")
    period = payload.get("controllerPeriodSeconds")
    if period is not None and (not _number(period) or period <= 0):
        raise ValueError("recourse_input")
    limits = payload.get("actuatorLimits")
    if limits is not None and not (isinstance(limits, dict) and limits.keys() == {"low", "high"} and all(_number(v) for v in limits.values()) and limits["low"] < limits["high"]):
        raise ValueError("recourse_input")
    sample_used = float(period) if period is not None else float(sample)
    members, inside = compatible_models(report, sample_used)
    ladder = [("requested", objective)] if objective == "robust" else [("requested", objective), ("more_robust", "robust")]
    candidates, chosen = [], None
    for step, name in ladder:
        try:
            plan = recommend.calculate(_candidate_payload(report, float(sample), name) | ({"controllerPeriodSeconds": float(period)} if period is not None else {}))
        except ValueError:
            plan = None
        entry = dict(step=step, objective=name, available=bool(plan and plan.get("decision") == "recommended"))
        if entry["available"]:
            entry.update(_evaluate(plan, members, sample_used))
            entry["admissible"] = bool(entry["internallyStable"] and entry["worstPeakSensitivity"] <= admissible)
            entry["controller"] = plan["recommendation"]["controller"]
            if entry["admissible"] and chosen is None:
                chosen = (step, plan)
        else:
            entry.update(internallyStable=None, unstableMembers=None, worstPeakSensitivity=None, admissible=False)
        candidates.append(entry)
    evidence = dict(members=len(members), insideConfidenceRegion=inside, confidence=CONFIDENCE, admissibleMs=float(admissible), candidates=candidates,
                    note="worst_case_is_an_estimate_from_sampled_compatible_models_not_a_guarantee")
    warnings = ["actuator_limits_declared_but_not_used_in_the_decision"] if limits is not None else []
    base = dict(algorithmVersion=VERSION, recommendVersion=recommend.VERSION, evidence=evidence, warnings=warnings, qualification="model_based_unqualified",
                actuatorLimits=limits)
    if chosen is not None:
        step, plan = chosen
        return recommend._plain(dict(base, decision="recommended", step=step, objectiveUsed=plan["objective"], recommendation=plan["recommendation"], family=plan["family"],
                                     structure=plan["structure"], reasons=[], actions=[],
                                     explanation="requested_tuning_kept" if step == "requested" else "requested_tuning_not_admissible_robust_tuning_used"))
    unstable_all = all(c["available"] and c["internallyStable"] is False for c in candidates if c["available"]) and any(c["available"] for c in candidates)
    reasons = ["no_candidate_available"] if not any(c["available"] for c in candidates) else (["candidates_not_internally_stable_on_compatible_models"] if unstable_all else ["worst_peak_sensitivity_above_admissible_limit"])
    return recommend._plain(dict(base, decision="abstained", step="abstained", objectiveUsed=None, recommendation=None, family="FOPDT", structure=None, reasons=reasons,
                                 actions=["repeat_a_more_informative_trial_larger_amplitude_longer_duration_or_open_loop", "do_not_use_a_tuning_from_this_model"],
                                 explanation="abstained_evidence_insufficient"))
