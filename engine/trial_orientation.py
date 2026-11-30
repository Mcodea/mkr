"""Orientation AVANT l'identification (protocole docs/science/lot4/protocole-orientation-identification.md, figé avant ce code).

Deux dimensions INDÉPENDANTES : le MODE D'ACQUISITION (boucle ouverte / fermée) et la DYNAMIQUE du procédé (autorégulant / intégrateur / indéterminé), plus l'ADÉQUATION des données et
les FAMILLES plausibles. Aucun seuil saisi. Un état « indéterminé » est une réponse légitime et s'accompagne d'un essai complémentaire.
Principe scientifique : « autorégulant » exige une PREUVE POSITIVE d'établissement (réponse significative et dérive du dernier quart, bornée à 99 %, inférieure à 2 % de la réponse) ; une pente
simplement non significative ne prouve rien (bruit fort, pente faible, réponse pas encore commencée). En boucle fermée, l'action intégrale ramène la mesure à la consigne : la forme de la
réponse ne renseigne PAS sur la dynamique du procédé, qui reste donc indéterminée."""
import math

import numpy as np
from scipy import stats

import fopdt

VERSION = "1.0.0"
CONFIDENCE = 0.99
SETTLING_BAND = 0.02                    # bande d'établissement à 2 % (Åström & Hägglund 2006 ; Ogata) : même convention que les mesures de l'étude
MIN_SAMPLES_PER_QUARTER = 8
EXCITATION_MULTIPLE = 10.0              # règle de fopdt.read_step : échelon > 10 x tolérance de commande


def crit_base(n):
    return float(stats.t.ppf(1 - (1 - CONFIDENCE) / 2, n - 2))


def _slope(t, y):
    n = len(t)
    tm, ym = float(np.mean(t)), float(np.mean(y))
    sxx = float(np.sum((t - tm) ** 2))
    slope = float(np.sum((t - tm) * (y - ym)) / sxx)
    residual = y - (ym + slope * (t - tm))
    return slope, math.sqrt(float(np.sum(residual ** 2)) / (n - 2) / sxx)


def _declared_mode(source):
    """Mode déclaré par la colonne MANUAL (écrite par l'acquisition MKR) : 'manual', 'auto' ou None (colonne absente)."""
    headers, rows = fopdt.read_table(source)
    if fopdt.MANUAL_COLUMN not in headers:
        return None
    fmt = fopdt.from_payload(source, source["delimiter"])
    index = headers.index(fopdt.MANUAL_COLUMN)
    if "rowStart" in source:
        rows = rows[source["rowStart"]:source["rowEnd"] + 1]
    for row in rows:
        try:
            if fopdt.number(row[index], fmt) != 1.0:
                return "auto"
        except (ValueError, IndexError):
            return "auto"
    return "manual"


def _acquisition(declared, plateau_clean, step_found):
    if declared == "manual":
        return dict(mode="open_loop", evidence="declared_manual", proof="declared")
    if declared == "auto":
        return dict(mode="closed_loop", evidence="declared_automatic", proof="declared")
    if not step_found:
        return dict(mode="undetermined", evidence="no_clean_step", proof="none")
    if plateau_clean:
        return dict(mode="open_loop", evidence="clean_command_step", proof="probable")       # une boucle fermée saturée ou en manuel y ressemble : jamais une preuve
    return dict(mode="closed_loop", evidence="command_not_constant_after_step", proof="possible")


def _dynamics(t, y, base, base_t, acquisition, policy="v3"):
    """Dynamique à preuve positive. base = valeurs de la ligne de base avant l'échelon ; t, y = après l'échelon."""
    n = len(y)
    s_base = float(np.std(base, ddof=1))
    base_mean = float(np.mean(base))
    quarter = (n - n // 2) // 2
    out = dict(category="undetermined", reason=None, slopes=None, standardErrors=None, response=None, responseSignificant=None, driftBound=None, driftBoundOverResponse=None,
               confidence=CONFIDENCE, settlingBand=SETTLING_BAND, samplesPerQuarter=quarter)
    if acquisition["mode"] != "open_loop":
        out["reason"] = "closed_loop_response_reflects_the_loop" if acquisition["mode"] == "closed_loop" else "no_clean_step"
        return out
    if quarter < MIN_SAMPLES_PER_QUARTER:
        out["reason"] = "too_few_samples"
        return out
    q1, q2 = slice(n // 2, n // 2 + quarter), slice(n - quarter, n)
    s1, se1 = _slope(t[q1], y[q1])
    s2, se2 = _slope(t[q2], y[q2])
    crit = float(stats.t.ppf(1 - (1 - CONFIDENCE) / 2, quarter - 2))
    response = float(abs(np.mean(y[q2]) - base_mean))
    n_base = len(base)
    z = response / (s_base * math.sqrt(1 / n_base + 1 / quarter)) if s_base > 0 else math.inf
    significant = z >= float(stats.t.ppf(1 - (1 - CONFIDENCE) / 2, n_base - 1))
    drift = (abs(s2) + crit * se2) * float(t[q2][-1] - t[q2][0])
    out.update(slopes=[s1, s2], standardErrors=[se1, se2], response=response, responseSignificant=bool(significant), driftBound=drift,
               driftBoundOverResponse=drift / response if response > 0 else None)
    if not significant:
        out["reason"] = "no_significant_response"
        return out
    # ligne de base NON stationnaire = dérive SIGNIFICATIVE (99 %) ET MATÉRIELLE (> 2 % de la réponse). On n'exige pas la preuve d'équivalence ici : avec ~20 points elle exigerait une réponse
    # d'au moins ~110 sigma ; la preuve positive d'équivalence est réservée au plateau final, seul endroit où une fausse conclusion « autorégulant » serait dangereuse.
    sb, seb = _slope(base_t, base)
    base_drift = abs(sb) * float(base_t[-1] - base_t[0])
    out["baselineDrift"] = base_drift
    if abs(sb) > crit_base(n_base) * seb and base_drift > SETTLING_BAND * response:
        out["reason"] = "baseline_not_stationary"
        return out
    if drift <= SETTLING_BAND * response:
        out.update(category="self_regulating", reason="settled_tail")
        return out
    if policy == "v3":
        # protocole F3 : preuve statistique d'une pente finale encore non nulle sans ralentissement démontré (erreur-type robuste à l'autocorrélation ; R3 adopté en W3 v2)
        from tail_test import integrating_evidence
        if integrating_evidence(np.asarray(t, float), np.asarray(y, float), 0.0, math.copysign(1.0, float(np.mean(y[q2])) - base_mean), True, "no_slowdown")["state"] == "admissible":
            out.update(category="integrating", reason="constant_slope")
            return out
    elif abs(s1) > crit * se1 and abs(s2) > crit * se2 and s1 * s2 > 0 and abs(s1 - s2) <= crit * math.hypot(se1, se2):
        out.update(category="integrating", reason="constant_slope")
        return out
    out["reason"] = "noise_too_high_to_settle" if abs(s2) <= crit * se2 else "slope_not_constant_or_not_settled"
    return out


def _adequacy(times, inputs, outputs, i, delta, mv_tolerance, base, dyn):
    t = times[i:] - times[i]
    y = outputs[i:]
    s_base = float(np.std(base, ddof=1))
    base_mean = float(np.mean(base))
    direction = 1.0 if dyn.get("response") is None or np.mean(y[-max(3, len(y) // 8):]) >= base_mean else -1.0
    threshold = float(stats.t.ppf(1 - (1 - CONFIDENCE) / 2, len(base) - 1)) * s_base
    dead = None
    if s_base > 0:
        beyond = direction * (y - base_mean) > threshold
        for j in range(len(y) - 2):
            if beyond[j] and beyond[j + 1] and beyond[j + 2]:
                dead = float(t[j])
                break
    duration = float(t[-1])
    excursion = float(np.max(np.abs(base - base_mean)))
    return dict(excitationOverTolerance=abs(delta) / mv_tolerance, excitationSufficient=bool(abs(delta) > EXCITATION_MULTIPLE * mv_tolerance),
                samplesAfterStep=int(len(y)), durationSeconds=duration, baselineSamples=int(len(base)), baselineStd=s_base,
                responseOverNoise=(dyn["response"] / s_base) if dyn.get("response") is not None and s_base > 0 else None,
                apparentDeadTimeSeconds=dead, deadTimeOverDuration=(dead / duration) if dead is not None and duration > 0 else None,
                baselineOutlierP=fopdt.grubbs_p_value(excursion / s_base, len(base)) if s_base > 0 else None)


def _families(acquisition, dynamics, policy="v3"):
    """Table de règles : chaque ligne repose sur une précondition DÉJÀ codée dans le moteur. Aucune famille n'est imposée quand l'état est indéterminé."""
    mode, category = acquisition["mode"], dynamics["category"]
    if mode == "closed_loop":
        return dict(plausible=[], advice=["repeat_in_open_loop_or_use_closed_loop_identification"], reason="closed_loop_trial")
    if mode == "undetermined":
        return dict(plausible=[], advice=["apply_a_clean_command_step"], reason="no_clean_step")
    if category == "self_regulating":
        return dict(plausible=["FOPDT", "SOPDT"], advice=["compare_automatically_on_independent_validation"], reason="settled_tail")
    if policy == "v3" and category == "integrating":
        return dict(plausible=["Integrateur", "IntegrateurInertie", "FOPDT"], primary="Integrateur", advice=["extend_the_trial_to_confirm", "compare_automatically_on_independent_validation"], reason="constant_slope")
    if category == "integrating":
        # une pente constante sur un essai court n'exclut pas un procédé autorégulant très lent : FOPDT reste plausible, la comparaison sur l'essai indépendant et un essai plus long tranchent
        return dict(plausible=["Integrateur", "FOPDT"], primary="Integrateur", advice=["extend_the_trial_to_confirm", "compare_automatically_on_independent_validation"], reason="constant_slope")
    reason = dynamics["reason"]
    if policy == "v3" and reason in ("noise_too_high_to_settle", "slope_not_constant_or_not_settled", "no_significant_response", "too_few_samples", "baseline_not_stationary"):
        # AIDE, pas condition : dynamique indéterminée en boucle ouverte -> les quatre familles sont examinées par la porte de validation et la comparaison, sans qu'aucune soit imposée
        return dict(plausible=["Integrateur", "FOPDT", "IntegrateurInertie", "SOPDT"], advice=["compare_automatically_on_independent_validation", "extend_the_trial"], reason=reason, examinedBecauseUndetermined=True)
    advice = {"too_few_samples": ["extend_the_trial"], "no_significant_response": ["apply_a_larger_step_or_wait_longer", "reduce_measurement_noise"],
              "noise_too_high_to_settle": ["reduce_measurement_noise", "apply_a_larger_step"], "slope_not_constant_or_not_settled": ["extend_the_trial"],
              "baseline_not_stationary": ["wait_for_a_steady_baseline_before_the_step"]}.get(reason, ["extend_the_trial"])
    return dict(plausible=[], advice=advice, reason=reason)


def orient(payload):
    """Opération IPC `orient_trial` : {trial: source (mêmes champs que identify_fopdt), mvTolerance}."""
    if not isinstance(payload, dict) or not {"trial", "mvTolerance"} <= payload.keys() <= {"trial", "mvTolerance", "policy"}:
        raise ValueError("fit_mapping")
    policy = payload.get("policy", "v3")        # v3 adoptée (étude F3 + confirmation) ; v2 (bloquante) reste disponible pour la reproductibilité
    if policy not in ("v2", "v3"):
        raise ValueError("fit_mapping")
    mv = payload["mvTolerance"]
    if type(mv) not in (float, int) or not 1e-100 <= mv <= 1e100:
        raise ValueError("fit_tolerance")
    declared = _declared_mode(payload["trial"])
    try:
        dates, times, inputs, outputs, i, delta = fopdt._locate_step(payload["trial"], mv, strict=False)
    except ValueError as error:
        if str(error) != "fit_step":
            raise
        acquisition = _acquisition(declared, False, False)
        dyn = dict(category="undetermined", reason="no_clean_step", slopes=None, standardErrors=None, response=None, responseSignificant=None, confidence=CONFIDENCE)
        return dict(algorithmVersion=VERSION, acquisition=acquisition, dynamics=dyn, adequacy=None, families=_families(acquisition, dyn, policy))
    plateau = inputs[i:]
    clean = bool(np.max(np.abs(plateau - float(np.mean(plateau)))) <= mv and abs(delta) > EXCITATION_MULTIPLE * mv)
    acquisition = _acquisition(declared, clean, True)
    base = outputs[:i]
    t, y = times[i:] - times[i], outputs[i:]
    dyn = _dynamics(t, y, base, times[:i], acquisition, policy) if len(base) >= 4 else dict(category="undetermined", reason="too_few_samples", slopes=None, standardErrors=None, response=None, responseSignificant=None, confidence=CONFIDENCE)
    return dict(algorithmVersion=VERSION, acquisition=acquisition, dynamics=dyn, adequacy=_adequacy(times, inputs, outputs, i, delta, mv, base, dyn), families=_families(acquisition, dyn, policy), policy=policy)
