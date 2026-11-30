"""Réglage PI/PID d'un procédé intégrateur avec constante de temps et retard : G(s) = K e^{-θs} / (s (τ s + 1)).

Règle : SIMC pour intégrateur avec inertie (Skogestad 2003, J. Process Control 13:291-309, tableau 1) : Kc = 1 / (K (τc + θ)), τI = 4 (τc + θ), τD = τ (forme série,
convertie en forme idéale comme `recommend._simc`). Réduction de modèle (règle de la moitié, Skogestad 2003 §4) : si τ ≤ θ, l'inertie est absorbée dans le retard
(θ' = θ + τ/2, intégrateur pur) et un PI suffit ; sinon PID avec τD = τ. La robustesse est JUGÉE sur le modèle COMPLET (jamais sur le modèle réduit), sur les coins de la
boîte d'incertitude (gain, τ, θ), avec stabilité EXACTE de la boucle échantillonnée (valeurs propres, deux schémas d'intégrale) et pic de sensibilité de la boucle échantillonnée.
Le temps de réponse retenu est le plus rapide dont la boucle est stable sur tous les coins ET dont Ms ≤ limite de l'objectif sur tous les coins."""
import math

import recommend as rec
import sampled_stability as ss

VERSION = "1.0.0"
FAMILY = "IntegrateurInertie"


def simc(gain, tau, delay, tauc, filter_ratio=rec.DEFAULT_FILTER_RATIO):
    """(contrôleur, modèle réduit ou None). `delay` = retard effectif (retard + h/2)."""
    if tau <= delay:                                              # règle de la moitié : intégrateur pur, retard augmenté de τ/2
        effective = delay + tau / 2
        return (dict(structure="PI", kp=1 / (gain * (tauc + effective)), tiSeconds=4 * (tauc + effective), tdSeconds=0.0, filterSeconds=0.0),
                dict(kind="pure_integrator", effectiveDelaySeconds=effective))
    kc, ti = 1 / (gain * (tauc + delay)), 4 * (tauc + delay)
    ti_ideal = ti + tau
    td = ti * tau / ti_ideal
    return dict(structure="PID", kp=kc * ti_ideal / ti, tiSeconds=ti_ideal, tdSeconds=td, filterSeconds=td / filter_ratio), None


def _plants(gain, tau, delay, errors, variation):
    try:
        plants, quantified = rec._corners(gain, tau, delay, None, errors, variation)
    except ValueError:
        return None, False
    return plants, quantified


def _judge(controller, plants, sample, points):
    """(stable sur tous les coins, Ms échantillonné pire cas, coin pire cas, schéma)."""
    stable, worst = True, (0.0, None, None)
    for name, k, t, d, _ in plants:
        numerator, denominator = [k], [t, 1.0, 0.0]
        if not ss.analyze(numerator, denominator, d, sample, controller)["stable"]:
            return False, (math.inf, name, None)
        for scheme in ss.SCHEMES:
            peak = ss.sensitivity_peak(numerator, denominator, d, sample, controller, scheme, points)
            if peak > worst[0]:
                worst = (peak, name, scheme)
    return stable, worst


def calculate(payload):
    required = {"family", "gain", "tauSeconds", "delaySeconds", "secondTauSeconds", "sampleSeconds", "standardErrors", "objective", "derivativeFilterRatio",
                "processVariationPercent", "optimise"}
    if not isinstance(payload, dict) or not required <= payload.keys() <= required | {"controllerPeriodSeconds"}:
        raise ValueError("recommend_input")
    gain, tau, delay, sample = (payload[k] for k in ("gain", "tauSeconds", "delaySeconds", "sampleSeconds"))
    errors, objective, variation = payload["standardErrors"], payload["objective"], payload["processVariationPercent"]
    ratio = payload["derivativeFilterRatio"]
    if payload["secondTauSeconds"] is not None or objective not in rec.OBJECTIVES or type(payload["optimise"]) is not bool:
        raise ValueError("recommend_input")
    if not all(rec._number(x) for x in (gain, tau, delay, sample)):
        raise ValueError("recommend_input")
    if ratio is not None and (not rec._number(ratio) or not 2 <= ratio <= 100):
        raise ValueError("recommend_input")
    if variation is not None and (not rec._number(variation) or not 0 < variation <= 50):
        raise ValueError("recommend_input")
    if errors is not None and (not isinstance(errors, dict) or errors.keys() != {"gain", "tauSeconds", "delaySeconds"} or
                               not all(rec._number(v) and v >= 0 for v in errors.values())):
        raise ValueError("recommend_input")
    period = payload.get("controllerPeriodSeconds")
    if period is not None and (not rec._number(period) or period <= 0):
        raise ValueError("recommend_input")
    if gain == 0 or tau <= 0 or delay < 0 or sample <= 0:
        raise ValueError("recommend_domain")
    ratio = rec.DEFAULT_FILTER_RATIO if ratio is None else float(ratio)
    limit = rec.OBJECTIVES[objective]
    notes = ["controller_period_assumed_equal_to_data_cadence"] if period is None else []
    if period is not None:
        sample = float(period)
    notes += ["integrating_with_lag_simc", "sampled_loop_exact_stability_both_integral_schemes", "robustness_judged_on_the_full_model"]
    if errors is None and variation is None:                      # étude W8-IPDT (protocole figé, politique P1 adoptée) : jamais de réglage sur le seul modèle nominal
        return rec._plain(rec._refusal(FAMILY, objective, limit, ["uncertainty_not_quantified"],
                          ["Refaire l'identification avec un essai plus long ou moins bruité pour que l'incertitude des paramètres soit quantifiée.",
                           "Ou déclarer la variation du procédé (en pourcentage) pour borner l'incertitude."], notes))
    plants, quantified = _plants(gain, tau, delay, errors, variation)
    if plants is None:
        return rec._plain(rec._refusal(FAMILY, objective, limit, ["parameter_uncertainty_excludes_the_model"],
                          ["Refaire l'identification avec un essai plus ample ou plus long pour réduire l'incertitude des paramètres."], notes))
    if not quantified:
        notes.append("uncertainty_not_quantified")
    if payload["optimise"]:
        notes.append("optimisation_not_available_for_integrator_with_lag")
    effective = delay + sample / 2
    reduction = None
    chosen_index = None
    for index, multiple in enumerate(rec.MULTIPLES):                       # recherche rapide, grille de fréquences réduite
        controller, reduction = simc(gain, tau, effective, multiple * effective, ratio)
        stable, worst = _judge(controller, plants, sample, 1200)
        if stable and worst[0] <= limit:
            chosen_index = index
            break
    count = len(rec.MULTIPLES)
    window = range(count - 3, count) if chosen_index is None else range(max(0, chosen_index - 2), min(count, chosen_index + 4))
    evaluated, chosen = [], None
    for index in window:
        multiple = rec.MULTIPLES[index]
        controller, reduction = simc(gain, tau, effective, multiple * effective, ratio)
        stable, worst = _judge(controller, plants, sample, 4000)
        entry = dict(responseSeconds=multiple * effective, multipleOfEffectiveDelay=multiple, controller=controller, stableOnAllCorners=stable,
                     worstPeakSensitivity=worst[0], worstCase=worst[1], sampledWorstPeakSensitivity=worst[0], sampledWorstCase=worst[1], sampledDiscretisation=worst[2])
        evaluated.append(entry)
        if index == chosen_index and stable and worst[0] <= limit:
            chosen = entry
    if chosen is None:
        best = min(evaluated, key=lambda e: e["worstPeakSensitivity"], default=None)
        return rec._plain(rec._refusal(FAMILY, objective, limit, ["no_tuning_meets_the_objective_on_the_uncertainty_set"],
                          ["Réduire l'incertitude (essai plus long, deuxième échelon).", "Ou choisir un objectif moins exigeant en connaissance du compromis."],
                          notes, best, evaluated))
    if reduction is not None:
        notes.append("half_rule_lag_not_above_delay")
    elif tau > delay:
        notes.append("pid_lag_exceeds_delay")
    performance = None
    try:
        controller = chosen["controller"]
        performance = dict(recommended=rec.closed_loop_performance(gain, 1.0, None, effective, controller, integrating=True, inertia=tau))
        performance["recommended"]["noiseToControlGain"] = rec.noise_to_control_gain(gain, 1.0, None, effective, controller, sample, integrating=True, inertia=tau)
        notes.append("performance_is_nominal_without_actuator_limits")
    except ValueError:
        notes.append("performance_simulation_failed_recommended")
    return rec._plain(dict(algorithmVersion=VERSION, decision="recommended", objective=objective, maximumPeakSensitivity=limit, family=FAMILY,
                structure=chosen["controller"]["structure"], recommendation=chosen, uncertaintyCoverageSigma=rec.COVERAGE if errors is not None else None,
                uncertaintyQuantified=quantified, processVariationPercent=variation, effectiveDelaySeconds=effective, samplePeriodSeconds=sample,
                modelReduction=reduction, optimized=None, optimizedPid=None, performance=performance,
                derivativeFilterRatio=ratio if chosen["controller"]["tdSeconds"] > 0 else None,
                alternatives=rec._alternatives(evaluated, chosen), warnings=notes, qualification="model_based_unqualified",
                references=["Skogestad 2003, doi:10.1016/S0959-1524(02)00062-8", "Astrom & Hagglund 2006, Advanced PID Control"]))
