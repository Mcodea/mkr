"""Guided PI/PID tuning from an ACCEPTED model, with explicit design objective, uncertainty and refusal.

The user states a design objective (robustness level), never a response time. MKR searches the SIMC family
(Skogestad 2003) for the FASTEST tuning whose peak sensitivity stays within the objective's limit for the nominal model
AND for every corner of the declared parameter uncertainty. When no tuning satisfies this, MKR refuses and says what
data or checks are missing: it never returns a number just to give an answer.

References (all public):
- S. Skogestad, "Simple analytic rules for model reduction and PID controller tuning", J. Process Control 13 (2003) 291-309.
  SIMC rules: Kc = tau1 / (K (tauc + theta)), tauI = min(tau1, 4 (tauc + theta)), tauD = tau2; half rule for the
  second time constant when tau2 <= theta; the effective delay includes half the sampling period.
  Derivative filter: Tf = Td / N, N = 10 by default (usual range 2-20), included in the margins of the loop that is judged.
- K. J. Astrom and T. Hagglund, Advanced PID Control, ISA (2006): the maximum sensitivity Ms is the robustness measure of a
  PID design; values between about 1.2 and 2.0 are the usual design range (lower = more robust).
  Integrating processes: Kc = 1 / (k' (tauc + theta)), tauI = 4 (tauc + theta).
- M. Morari and E. Zafiriou, Robust Process Control (1989): robustness must be assessed on the model uncertainty set.
Limits: the model is linear (FOPDT / SOPDT), the loop is the nominal ideal PI/PID (no actuator limits, no filter of the derivative
is modelled), and the uncertainty set is the box of +/- two standard errors (about 95 % of a Gaussian estimate) of the identified
parameters, widened to the process variation (percent of gain, time constant and delay) that the user declares for the operating range. This is a design aid, not a stability proof and not a qualification of a vendor block.
"""
import itertools
import math

from pi_tuning_integrator import loop_margins
from sampled_loop import worst_peak_sensitivity
from stability_margins import analyze

VERSION = "1.4.0"   # 1.4.0 (F36b/F36c) : demi-largeur de retard `delayUncertaintyHalfWidthSeconds` issue de la vraisemblance de profil (clé optionnelle, FOPDT/SOPDT) ; 1.3.0 (F20, D1) : réglage de l'intégrateur jugé aussi sur l'ensemble de modèles (région de profil IPDT) lorsque `structure` est fourni ; 1.2.1 : signe du gain dans la vérification de la boucle échantillonnée (F-REC-1) ; 1.2.0 : voir docs
# Design objectives = maximum sensitivity peak Ms accepted on every corner (Astrom & Hagglund 2006: 1.2 - 2.0 usual range).
OBJECTIVES = {"robust": 1.4, "balanced": 1.7, "performance": 2.0}
# Derivative filter Tf = Td / N: N between 2 and 20 is the usual range (Astrom & Hagglund 2006); 10 is the default when the user gives none.
DEFAULT_FILTER_RATIO = 10.0
COVERAGE = 2.0                      # +/- 2 standard errors: ~95 % of a Gaussian parameter estimate
# Closed-loop time constant tauc searched as multiples of the effective delay (SIMC: tauc = theta is "tight", larger = smoother).
MULTIPLES = [0.25 * 1.25 ** i for i in range(0, 25)]          # 0.25 ... about 53 effective delays, 25 steps


def _plain(value):
    """numpy scalars -> Python scalars (the JSON bridge accepts nothing else)."""
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value.item() if hasattr(value, "item") and not isinstance(value, (int, float, str)) else value


def _number(x):
    return type(x) in (int, float) and math.isfinite(x) and abs(x) <= 1e100


def _simc(gain, tau1, delay, tauc, tau2=None, filter_ratio=DEFAULT_FILTER_RATIO):
    """SIMC ideal-form coefficients; tau2 given -> PID (series form converted to ideal), otherwise PI."""
    kc = tau1 / (gain * (tauc + delay))
    ti = min(tau1, 4 * (tauc + delay))
    if tau2 is None:
        return dict(structure="PI", kp=kc, tiSeconds=ti, tdSeconds=0.0, filterSeconds=0.0)
    ti_ideal = ti + tau2
    td = ti * tau2 / ti_ideal
    return dict(structure="PID", kp=kc * ti_ideal / ti, tiSeconds=ti_ideal, tdSeconds=td, filterSeconds=td / filter_ratio)


def _half_widths(gain, tau1, delay, errors, variation, tau2=None, delay_floor=0.0):
    """Half-width of the uncertainty box per parameter: the larger of +/- COVERAGE standard errors and the declared process variation.
    The fourth half-width (second time constant, study F13) exists only when the standard error of the second pole is provided with a second-order model."""
    sg, st, sd = (errors["gain"], errors["tauSeconds"], errors["delaySeconds"]) if errors is not None else (0.0, 0.0, 0.0)
    fraction = 0.0 if variation is None else variation / 100.0
    widths = (max(COVERAGE * sg, fraction * abs(gain)), max(COVERAGE * st, fraction * tau1), max(COVERAGE * sd, fraction * delay, delay_floor))      # delay_floor : demi-largeur de retard du profil de vraisemblance (F36b/F36c)
    if tau2 is not None and errors is not None and "secondTauSeconds" in errors:
        return widths + (max(COVERAGE * errors["secondTauSeconds"], fraction * tau2),)
    return widths


def _corners(gain, tau1, delay, tau2, errors, variation=None, delay_floor=0.0):
    """Nominal plant plus the corners of the uncertainty box (gain, slow time constant, delay; and the second time constant when its standard error is provided: 16 corners, F13)."""
    plants = [("nominal", gain, tau1, delay, tau2)]
    if errors is None and variation is None and not delay_floor:
        return plants, False
    widths = _half_widths(gain, tau1, delay, errors, variation, tau2, delay_floor)
    hg, ht, hd = widths[:3]
    h2 = widths[3] if len(widths) == 4 else None
    if tau1 - ht <= 0 or abs(gain) - hg <= 0 or (h2 is not None and tau2 - h2 <= 0):
        raise ValueError("recommend_uncertainty")          # the gain sign or a positive time constant is no longer established
    for g, t, d, q in itertools.product((-1, 1), (-1, 1), (-1, 1), (-1, 1) if h2 is not None else (0,)):
        t1 = tau1 + t * ht
        name = f"gain{'+' if g > 0 else '-'},tau{'+' if t > 0 else '-'},delay{'+' if d > 0 else '-'}" + ("" if h2 is None else f",tau2{'+' if q > 0 else '-'}")
        plants.append((name, gain + g * hg, t1, max(delay + d * hd, 0.0), tau2 if h2 is None else min(tau2 + q * h2, t1)))     # tau2 <= tau1 on every corner (domain of the identification)
    return plants, True


def _evaluate(controller, plants, sampling_delay, stop_above=None):
    """Margins on every plant; with `stop_above`, stops at the first plant whose peak sensitivity exceeds it (the tuning is then rejected)."""
    rows, worst = [], None
    for name, k, t1, d, t2 in plants:
        taus = [t1] if t2 is None else [t1, t2]
        margins = analyze(k, taus, d + sampling_delay, controller["kp"], controller["tiSeconds"], controller["tdSeconds"], controller["filterSeconds"])
        rows.append((name, margins))
        if worst is None or margins["peakSensitivity"] > worst[1]["peakSensitivity"]:
            worst = (name, margins)
        if stop_above is not None and margins["peakSensitivity"] > stop_above:
            break
    return rows, worst


def _sampled_worst(controller, plants, sample):
    """Worst peak sensitivity of the SAMPLED loop over the plant set and the two integral discretisations: (value, plant name, scheme)."""
    worst = (0.0, None, None)
    for name, k, t1, d, t2 in plants:
        taus = [t1] if t2 is None else [t1, t2]
        # The controller carries the SIGN of the gain (kp = tau1 / (K (tauc + theta)) < 0 for K < 0): the plant must keep its sign too, otherwise the sampled loop is
        # evaluated with its feedback inverted (F-REC-1: Ms 1.135 instead of 1.660 for K = -2). The loop is C(z) G(z): signs cancel for a correct direction of action.
        value, scheme = worst_peak_sensitivity(k, taus, d, sample, controller)
        if value > worst[0]:
            worst = (value, name, scheme)
    return worst


def _sampled_safe(search, limit, plants, sample):
    """Optimum of `search(design_limit)` whose SAMPLED loop meets `limit`: the continuous optimum sits exactly on its design limit, so the design
    limit is tightened by 3 % steps (at most 8) until the loop that is really executed respects the objective. None when it never does."""
    for step in range(9):
        design = limit * (1.0 - 0.03 * step)
        candidate = search(design)
        if candidate is None:
            return None
        if _sampled_worst(candidate["controller"], plants, sample)[0] <= limit:
            if step > 0:
                candidate["designPeakSensitivityLimit"] = design
            return candidate
    return None


def _is_stable(rows):
    return all("nominal_unstable" not in m["warnings"] and m["phaseMarginDegrees"] is not None and m["phaseMarginDegrees"] > 0 for _, m in rows)


def calculate(payload):
    required = {"family", "gain", "tauSeconds", "delaySeconds", "secondTauSeconds", "sampleSeconds", "standardErrors", "objective", "derivativeFilterRatio",
                "processVariationPercent", "optimise"}
    optional = {"controllerPeriodSeconds", "structure", "delayUncertaintyHalfWidthSeconds"}          # execution period of the controller block, when the user knows it (LOT 0b, P0-3c) ; structure : ensemble de modèles de l'intégrateur (F20)
    if not isinstance(payload, dict) or not required <= payload.keys() <= required | optional:
        raise ValueError("recommend_input")
    if isinstance(payload, dict) and payload.get("family") == "IntegrateurInertie":
        from recommend_ipdt import calculate as calculate_ipdt          # intégrateur avec inertie : module dédié (stabilité exacte échantillonnée)
        return calculate_ipdt(payload)
    controller_period = payload.get("controllerPeriodSeconds")
    if controller_period is not None and (not _number(controller_period) or controller_period <= 0):
        raise ValueError("recommend_input")
    delay_floor = payload.get("delayUncertaintyHalfWidthSeconds")          # F36b/F36c : demi-largeur de retard issue de la vraisemblance de profil (FOPDT/SOPDT seulement)
    if delay_floor is not None and (not _number(delay_floor) or delay_floor < 0 or payload.get("family") not in ("FOPDT", "SOPDT")):
        raise ValueError("recommend_input")
    delay_floor = float(delay_floor or 0.0)
    structure = payload.get("structure")
    if structure is not None and (payload.get("family") != "Integrateur" or not _valid_structure(structure)):
        raise ValueError("recommend_input")
    family, gain, tau, delay, second, sample = (payload[k] for k in ("family", "gain", "tauSeconds", "delaySeconds", "secondTauSeconds", "sampleSeconds"))
    errors, objective = payload["standardErrors"], payload["objective"]
    ratio = payload["derivativeFilterRatio"]
    if ratio is not None and (not _number(ratio) or not 2 <= ratio <= 100):
        raise ValueError("recommend_input")
    ratio = DEFAULT_FILTER_RATIO if ratio is None else float(ratio)
    if type(payload["optimise"]) is not bool:
        raise ValueError("recommend_input")
    optimise = payload["optimise"]
    variation = payload["processVariationPercent"]
    if variation is not None and (not _number(variation) or not 0 < variation <= 50):
        raise ValueError("recommend_input")
    if family not in ("FOPDT", "SOPDT", "Integrateur") or objective not in OBJECTIVES:
        raise ValueError("recommend_input")
    if family == "Integrateur":
        if tau is not None or second is not None or not all(_number(x) for x in (gain, delay, sample)):
            raise ValueError("recommend_input")
        tau = 1.0                       # unused placeholder for the shared checks below
        if errors is not None and errors.get("tauSeconds") != 0:
            raise ValueError("recommend_input")
    elif not all(_number(x) for x in (gain, tau, delay, sample)) or (family == "SOPDT") != (second is not None):
        raise ValueError("recommend_input")
    if second is not None and not _number(second):
        raise ValueError("recommend_input")
    base_keys = {"gain", "tauSeconds", "delaySeconds"}
    if errors is not None and (not isinstance(errors, dict) or not (errors.keys() == base_keys or (family == "SOPDT" and errors.keys() == base_keys | {"secondTauSeconds"})) or
                               not all(_number(v) and v >= 0 for v in errors.values())):
        raise ValueError("recommend_input")
    if gain == 0 or tau <= 0 or delay < 0 or sample <= 0 or (second is not None and not 0 < second <= tau):
        raise ValueError("recommend_domain")

    limit = OBJECTIVES[objective]
    # The sampling that matters is the controller's execution period, not the cadence of the recorded data (LOT 0b, P0-3c): when it is not
    # declared, the data cadence is used and the result says so.
    period_note = "controller_period_assumed_equal_to_data_cadence" if controller_period is None else None
    if controller_period is not None:
        sample = float(controller_period)
    if family == "Integrateur":
        return _integrator(gain, delay, sample, errors, objective, limit, variation, optimise, ratio, structure)
    notes, tau1, tau2, theta = [] if period_note is None else [period_note], tau, None, delay
    notes.append("sampled_loop_checked_on_the_worst_of_forward_and_backward_euler_integral")
    # The plant on which robustness is JUDGED is the identified model. The half rule only serves to COMPUTE the PI from a reduced model: judging
    # the loop on that reduced model announced a peak sensitivity the true second-order process then exceeded (LOT 0b, P0-3a).
    judged_tau, judged_delay, judged_second = tau, delay, None
    if family == "SOPDT":
        if second > delay:
            tau2 = second                  # PID: the second time constant is worth cancelling (Skogestad 2003)
            judged_second = second
            notes.append("pid_second_pole_exceeds_delay")
        else:
            tau1, theta = tau + second / 2, delay + second / 2          # half rule (Skogestad 2003)
            judged_second = second
            notes.append("half_rule_second_pole_not_above_delay")
    else:
        notes.append("first_order_model_pi_is_the_rule")
    sampling_delay = sample / 2        # effective delay includes half the sampling period (Skogestad 2003)
    effective = theta + sampling_delay
    try:
        plants, quantified = _corners(gain, judged_tau, judged_delay, judged_second, errors, variation, delay_floor)
    except ValueError as error:
        return _refusal(family, objective, limit, ["parameter_uncertainty_excludes_the_model"] if str(error) == "recommend_uncertainty" else [str(error)],
                        ["Refaire l'identification avec un essai plus ample ou plus long pour réduire l'incertitude des paramètres."], notes)
    if not quantified:
        notes.append("uncertainty_not_quantified")
    else:
        notes.append("robustness_judged_on_box_vertices")          # F14: the worst case is searched on the vertices of the box and the nominal plant, not proven to be a vertex (interior maximum observed, 1.2e-4 on a 504-case grid)
        if family == "SOPDT" and not (errors is not None and "secondTauSeconds" in errors):
            notes.append("second_pole_uncertainty_not_propagated")

    # Phase 1: the fastest grid point that is stable with Ms within the limit on every corner (rejecting early on the first violation).
    chosen_index = None
    for index, multiple in enumerate(MULTIPLES):
        controller = _simc(gain, tau1, effective, multiple * effective, tau2, ratio)
        try:
            rows, worst = _evaluate(controller, plants, sampling_delay, stop_above=limit)
        except ValueError:
            continue
        if _is_stable(rows) and len(rows) == len(plants) and worst[1]["peakSensitivity"] <= limit:
            # the loop that is really executed is sampled: the h/2 delay of the continuous analysis is optimistic when h is not small (LOT 0b, P0-3b)
            if _sampled_worst(controller, plants, sample)[0] <= limit:
                chosen_index = index
                break
    # Phase 2: complete evidence (all corners) for the chosen tuning and its neighbours on the speed / robustness trade-off.
    window = range(len(MULTIPLES) - 3, len(MULTIPLES)) if chosen_index is None else range(max(0, chosen_index - 2), min(len(MULTIPLES), chosen_index + 4))
    evaluated, chosen = [], None
    for index in window:
        multiple = MULTIPLES[index]
        tauc = multiple * effective
        controller = _simc(gain, tau1, effective, tauc, tau2, ratio)
        try:
            rows, worst = _evaluate(controller, plants, sampling_delay)
        except ValueError:
            continue
        sampled_ms, sampled_case, sampled_scheme = _sampled_worst(controller, plants, sample)
        entry = dict(responseSeconds=tauc, multipleOfEffectiveDelay=multiple, controller=controller, stableOnAllCorners=_is_stable(rows),
                     worstPeakSensitivity=worst[1]["peakSensitivity"], worstCase=worst[0], nominalMargins=rows[0][1],
                     sampledWorstPeakSensitivity=sampled_ms, sampledWorstCase=sampled_case, sampledDiscretisation=sampled_scheme)
        evaluated.append(entry)
        if index == chosen_index:
            chosen = entry
    if chosen is None:
        best = min((e for e in evaluated), key=lambda e: e["worstPeakSensitivity"], default=None)
        reasons = ["no_tuning_meets_the_objective_on_the_uncertainty_set"]
        actions = ["Réduire l'incertitude (essai d'identification plus long, deuxième échelon, bruit plus faible).",
                   "Ou choisir un objectif moins exigeant (« équilibré » ou « performance ») en connaissance du compromis.",
                   "Ou envisager une structure différente (compensation du retard) hors du périmètre de MKR."]
        return _refusal(family, objective, limit, reasons, actions, notes, best, evaluated)

    warnings = list(notes)
    if chosen["responseSeconds"] > tau1:
        warnings.append("closed_loop_slower_than_the_process")
    optimized = None
    if optimise and tau2 is None:
        optimized = _sampled_safe(lambda design: optimise_pi(family, gain, tau1, effective, plants, design, sampling_delay), limit, plants, sample)
        if optimized is None:
            warnings.append("optimized_pi_unavailable_on_the_sampled_loop")
        else:
            c = chosen["controller"]
            optimized["integralGainRatio"] = optimized["integralGain"] / (abs(c["kp"]) / c["tiSeconds"])
    optimized_pid, performance = None, None
    if optimise:
        optimized_pid = _sampled_safe(lambda design: optimise_pid(gain, tau1, tau2, effective, plants, design, sampling_delay, ratio), limit, plants, sample)
        if optimized_pid is None:
            warnings.append("optimized_pid_unavailable_on_the_sampled_loop")
        if optimized_pid is not None and optimized is not None:
            optimized_pid["integralGainRatioToOptimalPi"] = optimized_pid["integralGain"] / optimized["integralGain"]
            optimized_pid["pidNotBetterThanPi"] = optimized_pid["integralGain"] <= optimized["integralGain"]
        performance = {}
        for name, controller in (("recommended", chosen["controller"]), ("optimizedPi", optimized and optimized["controller"]),
                                 ("optimizedPid", optimized_pid and optimized_pid["controller"])):
            if controller is not None:
                try:
                    performance[name] = closed_loop_performance(gain, tau1, tau2, effective, controller)
                    performance[name]["noiseToControlGain"] = noise_to_control_gain(gain, tau1, tau2, effective, controller, sample)
                except ValueError:
                    warnings.append("performance_simulation_failed_" + name)
        warnings.append("performance_is_nominal_without_actuator_limits")
    return _plain(dict(algorithmVersion=VERSION, decision="recommended", objective=objective, maximumPeakSensitivity=limit,
                family=family, structure=chosen["controller"]["structure"], recommendation=chosen,
                uncertaintyCoverageSigma=COVERAGE if errors is not None else None, uncertaintyQuantified=quantified,
                processVariationPercent=variation, effectiveDelaySeconds=effective, samplePeriodSeconds=sample,
                optimized=optimized, optimizedPid=optimized_pid, performance=performance, derivativeFilterRatio=ratio if chosen["controller"]["tdSeconds"] > 0 else None,
                alternatives=_alternatives(evaluated, chosen), warnings=warnings, qualification="model_based_unqualified",
                references=["Skogestad 2003, doi:10.1016/S0959-1524(02)00062-8", "Astrom & Hagglund 2006, Advanced PID Control",
                            "Morari & Zafiriou 1989, Robust Process Control"]))


def _alternatives(evaluated, chosen):
    """The chosen tuning and its neighbours on the speed / robustness trade-off, for the user to compare."""
    index = evaluated.index(chosen)
    picks = [evaluated[i] for i in range(max(0, index - 2), min(len(evaluated), index + 4))]
    return [dict(responseSeconds=e["responseSeconds"], controller=e["controller"], worstPeakSensitivity=e["worstPeakSensitivity"],
                 stableOnAllCorners=e["stableOnAllCorners"]) for e in picks]


def _refusal(family, objective, limit, reasons, actions, notes, best=None, evaluated=()):
    return dict(algorithmVersion=VERSION, decision="refused", objective=objective, maximumPeakSensitivity=limit, family=family,
                reasons=reasons, actions=actions, closestTuning=best, warnings=notes, qualification="none",
                alternatives=[], recommendation=None, optimized=None)


def _valid_structure(structure):
    keys = {"basis", "gain", "tauSeconds", "delaySeconds", "gainStandardError", "tauIntervalSeconds", "delayIntervalSeconds"}
    if not isinstance(structure, dict) or structure.keys() != keys:
        return False
    scalars = all(_number(structure[k]) for k in ("gain", "tauSeconds", "delaySeconds", "gainStandardError"))
    intervals = all(isinstance(structure[k], list) and len(structure[k]) == 2 and all(_number(x) for x in structure[k]) and structure[k][0] <= structure[k][1]
                    for k in ("tauIntervalSeconds", "delayIntervalSeconds"))
    return bool(scalars and intervals and structure["gain"] != 0 and structure["gainStandardError"] >= 0 and structure["tauSeconds"] > 0 and structure["tauIntervalSeconds"][0] > 0 and
                structure["delayIntervalSeconds"][0] >= 0 and isinstance(structure["basis"], str))


def _structure_plants(structure, variation):
    """Sommets de l'ensemble de modèles (étude F20, D1, addendum 1) : nominal + 8 sommets (gain, tau, retard) de la région de profil IPDT à 99 %, élargie de la variation estimée v.
    None si le gain n'est pas établi (demi-largeur relative >= 1)."""
    v = 0.0 if variation is None else variation / 100.0
    k, tau_hat, theta_hat = structure["gain"], structure["tauSeconds"], structure["delaySeconds"]
    half = max(COVERAGE * structure["gainStandardError"] / abs(k), v)
    if not half or half >= 1:
        return None
    tau_low, tau_high = structure["tauIntervalSeconds"][0] * (1 - v), structure["tauIntervalSeconds"][1] * (1 + v)
    theta_low, theta_high = max(structure["delayIntervalSeconds"][0] - v * theta_hat, 0.0), structure["delayIntervalSeconds"][1] + v * theta_hat
    return [("model_set_nominal", k, tau_hat, theta_hat, None)] + [(f"model_set_gain{'+' if g > 0 else '-'},tau{'+' if t > 0 else '-'},delay{'+' if d > 0 else '-'}", k * (1 + g * half),
                                                                    tau_high if t > 0 else tau_low, theta_high if d > 0 else theta_low, None)
                                                                   for g in (-1, 1) for t in (-1, 1) for d in (-1, 1)]


def _integrator(slope, delay, sample, errors, objective, limit, variation=None, optimise=False, filter_ratio=DEFAULT_FILTER_RATIO, structure=None):
    """SIMC for an integrating process with dead time; corners on the slope and the delay (the only two parameters).
    `structure` (F20, D1) : région de profil de l'IPDT ; le réglage est alors jugé AUSSI sur ses sommets (stabilité exacte échantillonnée et Ms échantillonné, comme `recommend_ipdt`) :
    l'intégrateur pur n'est pas distinguable d'un intégrateur avec constante de temps sur un essai court, et la boîte de paramètres ne mesure pas cette erreur de structure."""
    sampling_delay = sample / 2
    effective = delay + sampling_delay
    notes = ["integrating_process_simc"]
    plants = [("nominal", slope, delay)]
    model_set = None
    if structure is not None:
        model_set = _structure_plants(structure, variation)
        if model_set is None:
            return _refusal("Integrateur", objective, limit, ["parameter_uncertainty_excludes_the_model"],
                            ["Refaire l'identification avec un essai plus ample ou plus long pour établir la pente."], notes + ["robustness_judged_on_model_set"])
        notes.append("robustness_judged_on_model_set")
        if optimise:
            optimise = False
            notes.append("optimisation_not_available_with_structure_uncertainty")
    else:
        notes.append("integrator_structure_not_assessed")
    quantified = errors is not None or variation is not None
    if quantified:
        fraction = 0.0 if variation is None else variation / 100.0
        hs = max(COVERAGE * (errors["gain"] if errors is not None else 0.0), fraction * abs(slope))
        hd = max(COVERAGE * (errors["delaySeconds"] if errors is not None else 0.0), fraction * delay)
        if abs(slope) - hs <= 0:
            return _refusal("Integrateur", objective, limit, ["parameter_uncertainty_excludes_the_model"],
                            ["Refaire l'identification avec un essai plus ample ou plus long pour réduire l'incertitude de la pente."], notes)
        for g, d in itertools.product((-1, 1), repeat=2):
            plants.append((f"slope{'+' if g > 0 else '-'},delay{'+' if d > 0 else '-'}", slope + g * hs, max(delay + d * hd, 0.0)))
    else:
        notes.append("uncertainty_not_quantified")

    def evaluate(tauc, stop=None, points=4000):
        kp, ti = 1 / (slope * (tauc + effective)), 4 * (tauc + effective)
        worst, stable = ("nominal", 0.0), True
        for name, k, d in plants:
            gain_margin, phase_margin, peak = loop_margins(k, d + sampling_delay, kp, ti)
            stable = stable and phase_margin is not None and phase_margin > 0 and (gain_margin is None or gain_margin > 1)
            if peak > worst[1]:
                worst = (name, peak)
            if stop is not None and peak > stop:
                break
        if model_set is not None and (stop is None or (stable and worst[1] <= stop)):
            from recommend_ipdt import _judge          # import tardif : recommend_ipdt importe ce module
            set_stable, set_worst = _judge(dict(structure="PI", kp=kp, tiSeconds=ti, tdSeconds=0.0, filterSeconds=0.0), model_set, sample, points)
            stable = stable and set_stable
            if set_worst[0] > worst[1]:
                worst = (set_worst[1], set_worst[0])
        return kp, ti, worst, stable

    chosen_index = None
    for index, multiple in enumerate(MULTIPLES):
        # tauc is measured from the effective delay: effective delay + tauc = (1 + multiple) * effective ... keep the SIMC definition
        _, _, worst, stable = evaluate(multiple * effective, stop=limit, points=1200)
        if stable and worst[1] <= limit:
            if model_set is not None:                # grille de fréquences complète avant de retenir (comme `recommend_ipdt` et le banc F20)
                _, _, worst, stable = evaluate(multiple * effective, points=4000)
                if not (stable and worst[1] <= limit):
                    continue
            chosen_index = index
            break
    window = range(len(MULTIPLES) - 3, len(MULTIPLES)) if chosen_index is None else range(max(0, chosen_index - 2), min(len(MULTIPLES), chosen_index + 4))
    entries = []
    for index in window:
        tauc = MULTIPLES[index] * effective
        kp, ti, worst, stable = evaluate(tauc)
        entries.append(dict(responseSeconds=tauc, multipleOfEffectiveDelay=MULTIPLES[index],
                            controller=dict(structure="PI", kp=kp, tiSeconds=ti, tdSeconds=0.0, filterSeconds=0.0), stableOnAllCorners=stable,
                            worstPeakSensitivity=worst[1], worstCase=worst[0]))
    if chosen_index is None:
        best = min(entries, key=lambda e: e["worstPeakSensitivity"])
        return _refusal("Integrateur", objective, limit, ["no_tuning_meets_the_objective_on_the_uncertainty_set"],
                        ["Réduire l'incertitude (essai plus long, deuxième échelon).", "Ou choisir un objectif moins exigeant en connaissance du compromis."],
                        notes, best, entries)
    chosen = next(e for e in entries if e["multipleOfEffectiveDelay"] == MULTIPLES[chosen_index])
    optimized = None
    if optimise:
        optimized = optimise_pi("Integrateur", slope, 1.0, effective, [(n, k, 1.0, d, None) for n, k, d in plants], limit, sampling_delay)
        if optimized is not None:
            optimized["integralGainRatio"] = optimized["integralGain"] / (abs(chosen["controller"]["kp"]) / chosen["controller"]["tiSeconds"])
    optimized_pid, performance = None, None
    if optimise:
        optimized_pid = optimise_pid(slope, 1.0, None, effective, [(n, k, 1.0, d, None) for n, k, d in plants], limit, sampling_delay, filter_ratio, integrating=True)
        if optimized_pid is not None and optimized is not None:
            optimized_pid["integralGainRatioToOptimalPi"] = optimized_pid["integralGain"] / optimized["integralGain"]
            optimized_pid["pidNotBetterThanPi"] = optimized_pid["integralGain"] <= optimized["integralGain"]
        performance = {}
        for name, controller in (("recommended", chosen["controller"]), ("optimizedPi", optimized and optimized["controller"]),
                                 ("optimizedPid", optimized_pid and optimized_pid["controller"])):
            if controller is not None:
                try:
                    performance[name] = closed_loop_performance(slope, 1.0, None, effective, controller, integrating=True)
                    performance[name]["noiseToControlGain"] = noise_to_control_gain(slope, 1.0, None, effective, controller, sample, integrating=True)
                except ValueError:
                    notes.append("performance_simulation_failed_" + name)
        notes.append("performance_is_nominal_without_actuator_limits")
    return _plain(dict(algorithmVersion=VERSION, decision="recommended", objective=objective, maximumPeakSensitivity=limit, family="Integrateur",
                structure="PI", recommendation=chosen, uncertaintyCoverageSigma=COVERAGE if errors is not None else None, uncertaintyQuantified=quantified,
                processVariationPercent=variation, optimized=optimized, optimizedPid=optimized_pid, performance=performance, modelSetJudged=model_set is not None,
                effectiveDelaySeconds=effective, samplePeriodSeconds=sample, alternatives=_alternatives(entries, chosen), warnings=notes,
                qualification="model_based_unqualified",
                references=["Skogestad 2003, doi:10.1016/S0959-1524(02)00062-8", "Astrom & Hagglund 2006, Advanced PID Control"]))


# ---------------------------------------------------------------------------------------------------------------------------------
# Constrained optimisation of the PI integral gain (Astrom, Panagopoulos and Hagglund, "Design of PI controllers based on non-convex
# optimization", Automatica 34 (1998) 585-601): maximise Ki = Kp / Ti, which sets the integrated error of a load disturbance
# (IAE ~ 1/Ki for a well damped loop), under the maximum sensitivity constraint on EVERY corner of the uncertainty box.
# ---------------------------------------------------------------------------------------------------------------------------------
import numpy as np

_W = np.logspace(-4, 2, 2500)           # coarse grid used inside the search; the result is verified with the full-resolution margins


def _loop(w, kp, ti, plants, integrating):
    s = 1j * w[None, :]
    gains = np.array([p[1] for p in plants], dtype=float)[:, None]
    delays = np.array([p[3] for p in plants], dtype=float)[:, None]
    process = gains / s if integrating else gains / (np.array([p[2] for p in plants], dtype=float)[:, None] * s + 1)
    return kp * (1 + 1 / (ti * s)) * process * np.exp(-s * delays)


def _feasible(kp, ti, plants, limit, integrating, w):
    """Stable on every plant and peak sensitivity <= limit (coarse grid)."""
    loop = _loop(w, kp, ti, plants, integrating)
    sensitivity = 1 / np.abs(1 + loop)
    if float(sensitivity.max()) > limit:
        return False
    # exact continuous phase (no unwrapping ambiguity at low frequency): PI -atan(1/(Ti w)), process, dead time
    w2 = w[None, :]
    delays = np.array([p[3] for p in plants], dtype=float)[:, None]
    lag = -math.pi / 2 if integrating else -np.arctan(np.array([p[2] for p in plants], dtype=float)[:, None] * w2)
    phase = -np.arctan2(1.0, ti * w2) + lag - w2 * delays
    for row in range(loop.shape[0]):
        if phase[row, 0] <= -math.pi and abs(loop[row, 0]) >= 1:
            return False                    # already beyond -180 degrees where the loop gain is above one: unstable (Ti too short)
        crossing = np.flatnonzero((phase[row, :-1] > -math.pi) & (phase[row, 1:] <= -math.pi))
        if len(crossing) and abs(loop[row, crossing[0]]) >= 1:
            return False
    return True




def _max_kp(ti, plants, limit, integrating, w, x_grid):
    """Largest Kp for which the loop is stable with Ms <= limit on every plant (scan, then bisection against the next infeasible point)."""
    scale = 1.0 / max(abs(plants[0][1]), 1e-300)
    feasible = [bool(_feasible(x * scale, ti, plants, limit, integrating, w)) for x in x_grid]
    indices = [i for i, ok in enumerate(feasible) if ok]
    if not indices or indices[-1] == len(x_grid) - 1:
        return 0.0                  # nothing feasible, or still feasible at the end of the physical range: do not trust an open end
    low, high = x_grid[indices[-1]] * scale, x_grid[indices[-1] + 1] * scale
    for _ in range(30):
        mid = (low + high) / 2
        low, high = (mid, high) if _feasible(mid, ti, plants, limit, integrating, w) else (low, mid)
    return float(low)


def _nominal_overshoot(gain, tau, delay, kp, ti, integrating):
    """Overshoot (percent of the unit set-point step) of the nominal loop: explicit Euler simulation, delay buffer."""
    scale = max(ti, delay, tau if not integrating else 0.0, 1e-9)
    dt = max(min(scale, delay if delay > 0 else scale) / 40, scale / 4000)
    steps = int(min(60 * scale, 5e5 * dt) / dt)
    lag = int(round(delay / dt))
    buffer, state, integral, output, peak = [0.0] * (lag + 1), 0.0, 0.0, 0.0, 0.0
    for _ in range(steps):
        error = 1.0 - output
        integral += error * dt
        buffer.append(kp * (error + integral / ti))
        delayed = buffer.pop(0)
        if integrating:
            state += dt * gain * delayed
        else:
            state += dt * (gain * delayed - state) / tau
        output = state
        peak = max(peak, output)
    return max(0.0, (peak - 1.0) * 100.0)


def optimise_pi(family, gain, tau1, theta_total, plants, limit, sampling_delay):
    """Best PI (largest Ki) for the corner set, or None. `plants` use positive gains; delays include the sampling delay."""
    integrating = family == "Integrateur"
    scaled = [(n, abs(k), t1, d + sampling_delay, t2) for n, k, t1, d, t2 in plants]
    scale = max(theta_total, 1e-9)
    # frequency grid and gain range cover every crossover a stable loop can have (below about 20 / theta_total)
    w = np.logspace(math.log10(1e-3 / max(tau1 if not integrating else 20 * scale, scale)), math.log10(100 / scale), 3000)
    x_grid = np.geomspace(1e-3 / scale, 20 / scale, 160) if integrating else np.geomspace(1e-3, 20 * max(1.0, tau1 / scale), 160)
    ti_grid = np.geomspace(0.05 * tau1, 3 * tau1, 18) if not integrating else np.geomspace(0.5 * scale, 400 * scale, 22)
    best = None
    for ti in ti_grid:
        kp = _max_kp(ti, scaled, limit, integrating, w, x_grid)
        if kp > 0 and (best is None or kp / ti > best[0]):
            best = (kp / ti, kp, ti)
    if best is None:
        return None
    # local refinement of Ti around the best grid point
    for factor in np.geomspace(0.8, 1.25, 9):
        ti = best[2] * factor
        kp = _max_kp(ti, scaled, limit, integrating, w, x_grid)
        if kp > 0 and kp / ti > best[0]:
            best = (kp / ti, kp, ti)
    _, kp, ti = best
    # full-resolution verification (the module's own margin search); back off on the coarse-grid error
    for _ in range(40):
        try:
            peaks = []
            for _, k, t1, d, t2 in scaled:
                if integrating:
                    _, pm, peak = loop_margins(k, d, kp, ti)
                    ok = pm is not None and pm > 0
                else:
                    m = analyze(k, [t1], d, kp, ti, 0.0, 0.0)
                    peak, ok = m["peakSensitivity"], "nominal_unstable" not in m["warnings"] and m["phaseMarginDegrees"] is not None and m["phaseMarginDegrees"] > 0
                if not ok:
                    peak = math.inf
                peaks.append(peak)
        except ValueError:
            return None
        if max(peaks) <= limit:
            nominal = scaled[0]
            return dict(controller=dict(structure="PI", kp=math.copysign(kp, gain), tiSeconds=ti, tdSeconds=0.0, filterSeconds=0.0),
                        integralGain=kp / ti, worstPeakSensitivity=max(peaks),
                        nominalOvershootPercent=_nominal_overshoot(nominal[1], nominal[2] if not integrating else 0.0, nominal[3], kp, ti, integrating))
        kp *= 0.995
    return None


# ---------------------------------------------------------------------------------------------------------------------------------
# Constrained PID optimisation and closed-loop performance criteria.
# Same principle as optimise_pi (maximise Ki = Kp / Ti under Ms <= limit on EVERY corner), with the derivative term Td = r * Ti
# (search grid r in PID_TD_RATIOS: the usual range of Ti / Td for PID loops, Astrom & Hagglund 2006) filtered by Tf = Td / N.
# The grid is a SEARCH choice, not a claim: every candidate is judged by its measured sensitivity peak on the corners, and the result
# is compared with the optimal PI so that a PID is never presumed better. The constraint check uses an exact continuous phase
# (the controller real part is positive, so its phase is atan(Im/Re) without unwrapping) and requires |L| < 1 at each -pi crossing
# (sufficient for a stable open loop; conservative), then the winner is re-verified with the module's full-resolution margins.
# ---------------------------------------------------------------------------------------------------------------------------------
PID_TD_RATIOS = (0.05, 0.1, 0.15, 0.2, 0.25)
PID_SEARCH_POINTS = dict(frequencies=1000, gains=48, integral_times=10, bisections=16)


class _Process:
    """Frequency response of every plant on a fixed grid, computed once: only the controller changes during the search."""

    def __init__(self, w, plants, integrating=False):
        self.w = w
        self.magnitude = np.empty((len(plants), len(w)))
        self.phase = np.empty((len(plants), len(w)))
        for row, (_, gain, tau1, delay, tau2) in enumerate(plants):
            magnitude = np.full(len(w), abs(gain))
            phase = -w * delay
            if integrating:                              # K e^{-theta s} / s: no lag, a pure integrator (slope K)
                magnitude = magnitude / w
                phase = phase - math.pi / 2
            for tau in ([] if integrating else [tau1] if tau2 is None else [tau1, tau2]):
                magnitude = magnitude / np.sqrt(1 + (tau * w) ** 2)
                phase = phase - np.arctan(tau * w)
            self.magnitude[row], self.phase[row] = magnitude, phase


def _pid_feasible(kp, ti, td, tf, process, limit):
    """Stable (|L| < 1 at every -pi phase crossing, exact continuous phase) with peak sensitivity <= limit on every plant."""
    w = process.w
    re = 1 + (td * tf * w ** 2) / (1 + (tf * w) ** 2)
    im = -1 / (ti * w) + td * w / (1 + (tf * w) ** 2)          # the controller real part is positive: its phase needs no unwrapping
    magnitude = kp * np.hypot(re, im)[None, :] * process.magnitude
    phase = np.arctan2(im, re)[None, :] + process.phase
    loop = magnitude * np.exp(1j * phase)
    if float((1 / np.abs(1 + loop)).max()) > limit:
        return False
    for row in range(loop.shape[0]):
        if phase[row, 0] <= -math.pi and magnitude[row, 0] >= 1:
            return False
        crossing = np.flatnonzero((phase[row, :-1] > -math.pi) != (phase[row, 1:] > -math.pi))
        if len(crossing) and float(magnitude[row, crossing].max()) >= 1:
            return False
    return True


def _max_kp_pid(ti, td, tf, process, scale, limit, x_grid):
    feasible = [bool(_pid_feasible(x * scale, ti, td, tf, process, limit)) for x in x_grid]
    indices = [i for i, ok in enumerate(feasible) if ok]
    if not indices or indices[-1] == len(x_grid) - 1:
        return 0.0
    low, high = x_grid[indices[-1]] * scale, x_grid[indices[-1] + 1] * scale
    for _ in range(PID_SEARCH_POINTS["bisections"]):
        mid = (low + high) / 2
        low, high = (mid, high) if _pid_feasible(mid, ti, td, tf, process, limit) else (low, mid)
    return float(low)


def optimise_pid(gain, tau1, tau2, theta_total, plants, limit, sampling_delay, filter_ratio, integrating=False):
    """Best PID (largest Ki) over the Td/Ti search grid and Ti, or None. Plants use positive gains; delays include the sampling delay."""
    scaled = [(n, abs(k), t1, d + sampling_delay, t2) for n, k, t1, d, t2 in plants]
    scale = max(theta_total, 1e-9)
    w = np.logspace(math.log10(1e-3 / max(20 * scale if integrating else tau1, scale)), math.log10(300 / scale), PID_SEARCH_POINTS["frequencies"])
    process = _Process(w, scaled, integrating)
    gain_scale = 1.0 / max(scaled[0][1], 1e-300)
    x_grid = (np.geomspace(1e-3 / scale, 20 / scale, PID_SEARCH_POINTS["gains"]) if integrating
              else np.geomspace(1e-3, 20 * max(1.0, tau1 / scale), PID_SEARCH_POINTS["gains"]))
    ti_grid = (np.geomspace(0.5 * scale, 400 * scale, PID_SEARCH_POINTS["integral_times"]) if integrating
               else np.geomspace(0.1 * tau1, 3 * tau1, PID_SEARCH_POINTS["integral_times"]))
    best = None
    for ratio in PID_TD_RATIOS:
        for ti in ti_grid:
            td = ratio * ti
            kp = _max_kp_pid(ti, td, td / filter_ratio, process, gain_scale, limit, x_grid)
            if kp > 0 and (best is None or kp / ti > best[0]):
                best = (kp / ti, kp, ti, ratio)
    if best is None:
        return None
    for factor in np.geomspace(0.8, 1.25, 7):
        ti = best[2] * factor
        td = best[3] * ti
        kp = _max_kp_pid(ti, td, td / filter_ratio, process, gain_scale, limit, x_grid)
        if kp > 0 and kp / ti > best[0]:
            best = (kp / ti, kp, ti, best[3])
    _, kp, ti, ratio = best
    td, tf = ratio * ti, ratio * ti / filter_ratio
    fine = _Process(np.logspace(math.log10(1e-4 / max(20 * scale if integrating else tau1, scale)), math.log10(3000 / scale), 40000), scaled, integrating)   # 40 x finer than the search
    for _ in range(60):                       # verification on the fine grid; back off on the coarse-grid error
        if _pid_feasible(kp, ti, td, tf, fine, limit):
            peak = _pid_peak(kp, ti, td, tf, fine)
            return dict(controller=dict(structure="PID", kp=math.copysign(kp, gain), tiSeconds=ti, tdSeconds=td, filterSeconds=tf),
                        integralGain=kp / ti, worstPeakSensitivity=peak, derivativeToIntegralTimeRatio=ratio)
        kp *= 0.995
    return None


def _pid_peak(kp, ti, td, tf, process):
    w = process.w
    re = 1 + (td * tf * w ** 2) / (1 + (tf * w) ** 2)
    im = -1 / (ti * w) + td * w / (1 + (tf * w) ** 2)
    loop = kp * np.hypot(re, im)[None, :] * process.magnitude * np.exp(1j * (np.arctan2(im, re)[None, :] + process.phase))
    return float((1 / np.abs(1 + loop)).max())


def noise_to_control_gain(gain, tau1, tau2, delay, controller, sample, integrating=False, inertia=None):
    """RMS gain from white measurement noise to the controller output, C S = C / (1 + C P) (Astrom and Hagglund 2006, noise sensitivity),
    over the band 0 .. pi / Ts of the sampled loop: for a measurement noise of standard deviation sigma the output standard deviation is
    about sigma times this gain (aliasing and the sample-and-hold are ignored). `delay` is the total (effective) dead time."""
    kp, ti, td, tf = controller["kp"], controller["tiSeconds"], controller["tdSeconds"], controller["filterSeconds"]
    w = np.linspace(math.pi / sample / 20000, math.pi / sample, 20000)
    s = 1j * w
    c = kp * (1 + 1 / (ti * s) + (td * s / (tf * s + 1) if td > 0 else 0))
    p = (gain / (s * (inertia * s + 1)) if inertia else gain / s) if integrating else gain / (tau1 * s + 1)
    if tau2 and not integrating:
        p = p / (tau2 * s + 1)
    p = p * np.exp(-s * delay)
    return float(np.sqrt(np.mean(np.abs(c / (1 + c * p)) ** 2)))


def closed_loop_performance(gain, tau1, tau2, delay, controller, horizon_multiple=40.0, resolution=400.0, integrating=False, inertia=None):
    """Nominal closed-loop criteria from an explicit time simulation (Euler, delay buffer, no actuator limit):
    set-point step (unit, P and I on the error, D on the measurement) and load-disturbance step at the plant input (unit, set-point 0).
    Returns IAE, ISE, ITAE, overshoot (percent of the step), 2 % settling time, and the high-frequency controller gain Kp (1 + Td / Tf)."""
    kp, ti, td, tf = controller["kp"], controller["tiSeconds"], controller["tdSeconds"], controller["filterSeconds"]
    lags = [inertia] if integrating and inertia else ([] if integrating else [tau1] + ([tau2] if tau2 else []))      # `inertia` : intégrateur avec constante de temps K/(s(τs+1))
    scale = max(ti, delay, 0.0 if integrating and not inertia else (inertia if integrating else tau1))
    dt = min(scale / resolution, (min(lags) / 10.0) if lags else scale, (delay / 20.0) if delay > 0 else scale, (tf / 5.0) if tf > 0 else scale)
    horizon = horizon_multiple * scale
    steps = int(min(horizon / dt, 1.5e6))
    dt = horizon / steps if steps == int(horizon / dt) else dt

    def run(setpoint, load):
        n_delay = int(round(delay / dt))
        buffer = [0.0] * (n_delay + 1)
        head = 0
        states = [0.0] * (2 if integrating and inertia else max(len(lags), 1))
        integral = yf = 0.0
        iae = ise = itae = peak = peak_mv = 0.0
        last_outside = 0.0
        trace_t, trace_y, trace_u = [], [], []
        stride = max(1, steps // 4000)
        y = 0.0
        for i in range(steps):
            t = i * dt
            error = setpoint - y
            integral += kp / ti * error * dt
            derivative = -kp * td * (y - yf) / tf if tf > 0 and td > 0 else 0.0
            u = kp * error + integral + derivative
            peak_mv = max(peak_mv, abs(u))
            if i % stride == 0:
                trace_t.append(t); trace_y.append(y); trace_u.append(u)
            if tf > 0:
                yf += dt * (y - yf) / tf
            buffer[head] = u + load
            head = (head + 1) % len(buffer)
            delayed = buffer[head]                        # sample written n_delay steps ago (ring of length n_delay + 1)
            if integrating and inertia:
                states[0] += dt * (gain * delayed - states[0]) / inertia          # vitesse filtrée par l'inertie
                states[1] += dt * states[0]                                        # puis intégrée
            elif integrating:
                states[0] += dt * gain * delayed
            else:
                states[0] += dt * (gain * delayed - states[0]) / lags[0]
                for j in range(1, len(lags)):
                    states[j] += dt * (states[j - 1] - states[j]) / lags[j]
            y = states[-1]
            e = abs(setpoint - y)
            iae += e * dt
            ise += e * e * dt
            itae += t * e * dt
            peak = max(peak, y if setpoint else -y * (1 if gain > 0 else 1))
            if setpoint and e > 0.02 * abs(setpoint):
                last_outside = t
            if not math.isfinite(y) or abs(y) > 1e6:
                raise ValueError("recommend_simulation_diverged")
        return iae, ise, itae, peak, last_outside, peak_mv, (trace_t, trace_y, trace_u)

    iae, ise, itae, peak, settle, peak_mv, trace = run(1.0, 0.0)
    l_iae, l_ise, l_itae, _, _, load_peak_mv, load_trace = run(0.0, 1.0)

    def curve(raw, until):
        """Display window [0, until] resampled to at most 240 points (plain floats: the bridge carries nothing else)."""
        t, y, u = raw
        keep = [k for k, value in enumerate(t) if value <= until] or [0]
        step = max(1, len(keep) // 240)
        picked = keep[::step]
        return dict(seconds=[float(t[k]) for k in picked], pv=[float(y[k]) for k in picked], mv=[float(u[k]) for k in picked])

    window = min(horizon, max(8.0 * scale, 1.6 * settle))
    return dict(setpointStep=dict(iae=iae, ise=ise, itae=itae, overshootPercent=max(0.0, (peak - 1.0) * 100.0), settlingSeconds=settle,
                                  peakMv=peak_mv, initialMvStep=abs(kp)),
                loadDisturbanceStep=dict(iae=l_iae, ise=l_ise, itae=l_itae, peakMv=load_peak_mv),
                highFrequencyGain=abs(kp) * (1 + (td / tf if tf > 0 else 0.0)), horizonSeconds=horizon, stepSeconds=dt,
                curves=dict(setpoint=curve(trace, window), load=curve(load_trace, window)))
