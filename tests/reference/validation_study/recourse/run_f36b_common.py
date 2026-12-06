"""F36b-1 (protocole-correction-incertitude-F36b.md, figé avant ce code) : banc des candidats de correction de l'incertitude de réglage.

Aucune modification du moteur : les candidats sont des *boîtes d'incertitude élargies* passées à `recommend.calculate` (même réglage nominal SIMC, mêmes limites d'objectif).
Chaque composante ne produit que des demi-largeurs de boîte ; la boîte d'un bras est le maximum, paramètre par paramètre, de la boîte de la chaîne actuelle (BASE) et de ses composantes,
donc **jamais moins prudente que BASE** (le réglage nominal est celui de BASE).
  A : enveloppe des boîtes de M (essai d'identification) et de M' (modèle ajusté sur l'essai échangé, déjà calculé par `fitness`) ; gain, constante de temps, retard, second pôle.
  B : intervalle de retard par vraisemblance de profil (seuil F à 95 %, inflation d'autocorrélation (1+rho)/(1-rho) avec rho corrigé par K1) + incertitude d'instant de début.
  C : enveloppe (boîte circonscrite) de l'ellipsoïde de confiance à 95 % (chi2) des paramètres, covariance par Jacobien numérique inflatée de l'autocorrélation (même méthode que `model_drift.numerical_errors`).
Bras : BASE, A, B, C, AB, AC. Pour chaque bras et chaque objectif : issue + évaluation sur le procédé vrai (`run_factorial.evaluate`). Les doublons de charge utile sont calculés une seule fois."""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from scipy.optimize import least_squares  # noqa: E402
from scipy.stats import chi2, f as fisher  # noqa: E402

import run_f19 as f  # noqa: E402
import fitness  # noqa: E402
import fopdt  # noqa: E402
import recommend  # noqa: E402
import sopdt  # noqa: E402
import validation_gate  # noqa: E402
import run_factorial as rf  # noqa: E402
import run_orientation as ro  # noqa: E402

ARMS = {"BASE": "", "A": "A", "B": "B", "C": "C", "AB": "AB", "AC": "AC"}
OBJECTIVES = tuple(recommend.OBJECTIVES)
LAST = {}
VERSION = "1.0.0"


def _capture_build(noise):
    original = f.bench.build

    def build(family, length, snr, _noise, index):
        out = original(family, length, snr, noise, index)
        LAST["info"] = out[1]
        LAST["trials"] = dict(training=out[4], validation=out[5], mvTolerance=ro.MV_TOL, pvTolerance=3 * out[3])
        return out
    f.bench.build = build


def _model(selected):
    return (fopdt.basis, ("gain", "tauSeconds", "delaySeconds")) if selected == "FOPDT" else (sopdt.basis, ("gain", "tauSeconds", "secondTauSeconds", "delaySeconds"))


def _curve(selected, times, v):
    return fopdt.basis(times, v[1], v[2]) if selected == "FOPDT" else sopdt.basis(times, v[1], v[2], v[3])


def _values(selected, report):
    names = _model(selected)[1]
    return np.array([float(report["delaySeconds"] if n == "delaySeconds" else report[n]) for n in names])


def _inflation(step, residual):
    """(1+rho)/(1-rho) avec rho = autocorrélation de rang 1 des résidus corrigée par K1 (borne 0..0,95) : degrés de liberté effectifs d'un AR(1)."""
    centered = residual - np.mean(residual)
    variance = float(np.dot(centered, centered))
    if not variance:
        return 1.0
    raw = float(np.dot(centered[1:], centered[:-1]) / variance)
    rho = min(max(validation_gate.corrected_autocorrelation(raw, len(residual)), 0.0), 0.95)
    return (1 + rho) / (1 - rho)


def covariance(selected, step, report):
    """Covariance (gain, tau, [tau2], delay) du moteur de moindres carrés, inflatée ; None si mal conditionnée (aucun nombre sans signification)."""
    values = _values(selected, report)
    cadence = float(np.median(np.diff(step.times)))
    predicted = lambda v: step.baseline + v[0] * step.amplitude * _curve(selected, step.times, v)   # noqa: E731
    residual = step.observations - predicted(values)
    n, p = len(residual), len(values)
    if n <= p:
        return None
    columns = []
    for i, name in enumerate(_model(selected)[1]):
        h = 0.05 * cadence if name == "delaySeconds" else 1e-4 * max(abs(values[i]), 1e-12)
        up, down = values.copy(), values.copy()
        up[i] += h
        down[i] = max(down[i] - h, 0.0) if name == "delaySeconds" else down[i] - h
        columns.append((predicted(up) - predicted(down)) / (up[i] - down[i]))
    jacobian = np.column_stack(columns)
    if not np.all(np.isfinite(jacobian)):
        return None
    scales = np.linalg.norm(jacobian, axis=0)
    if np.any(scales == 0):
        return None
    _, singular, right = np.linalg.svd(jacobian / scales, full_matrices=False)
    if singular[-1] <= 1e-6 * singular[0]:
        return None
    sigma2 = float(np.dot(residual, residual)) / (n - p)
    gram_inverse = (right.T / singular ** 2) @ right
    cov = sigma2 * gram_inverse
    if step.baseline_samples > 1:
        shift = gram_inverse @ ((jacobian / scales).T @ np.ones(n))
        cov = cov + (step.baseline_noise ** 2 / step.baseline_samples) * np.outer(shift, shift)
    cov = cov * _inflation(step, residual)
    return cov / np.outer(scales, scales)


def profile_delay(selected, step, report, grid=64):
    """Intervalle de retard [bas, haut] par vraisemblance de profil (F à 95 %), ou None (profil non borné : le retard n'est pas identifiable sur la grille)."""
    horizon = float(step.times[-1])
    cadence = float(np.median(np.diff(step.times)))
    y = step.observations - step.baseline
    scale = float(np.max(np.abs(y)))
    normalized = y / scale
    delay_hat = float(report["delaySeconds"])
    upper_grid = min(horizon / 2, 3 * delay_hat + 20 * cadence)
    delays = np.unique(np.concatenate([np.linspace(0.0, upper_grid, grid), [delay_hat]]))
    p = 3 if selected == "FOPDT" else 4
    n = len(normalized)
    tau_hat, second_hat = float(report["tauSeconds"]), report.get("secondTauSeconds")

    def sse_at(delay):
        best = math.inf
        starts = ([tau_hat, 0.5 * tau_hat, 2 * tau_hat] if selected == "FOPDT" else [(tau_hat, second_hat), (tau_hat, 0.5 * second_hat), (2 * tau_hat, 0.5 * second_hat)])
        for start in starts:
            if selected == "FOPDT":
                def resid(q):
                    curve = fopdt.basis(step.times, math.exp(q[0]), delay)
                    return (np.dot(curve, normalized) / max(np.dot(curve, curve), 1e-300)) * curve - normalized
                x0, lo, hi = [math.log(max(start, cadence / 4))], [math.log(cadence / 4)], [math.log(horizon)]
            else:
                low = cadence / 4

                def resid(q):
                    slow = min(horizon, max(low, math.exp(q[0])))
                    fast = low + (slow - low) * q[1]
                    curve = sopdt.basis(step.times, slow, fast, delay)
                    return (np.dot(curve, normalized) / max(np.dot(curve, curve), 1e-300)) * curve - normalized
                slow0 = min(horizon, max(low, start[0]))
                x0 = [math.log(slow0), min(max((start[1] - low) / max(slow0 - low, 1e-12), 0.0), 1.0)]
                lo, hi = [math.log(low), 0.0], [math.log(horizon), 1.0]
            try:
                r = least_squares(resid, x0, bounds=(lo, hi), max_nfev=100, ftol=1e-9, xtol=1e-9, gtol=1e-9)
                best = min(best, float(np.dot(r.fun, r.fun)))
            except (ValueError, FloatingPointError):
                continue
        return best

    sses = np.array([sse_at(d) for d in delays])
    minimum = float(np.min(sses))
    infl = 1.0
    try:
        slow = report["tauSeconds"]
        residual = step.observations - (step.baseline + float(report["gain"]) * step.amplitude * _curve(selected, step.times, _values(selected, report)))
        infl = _inflation(step, residual)
    except Exception:                                                    # noqa: BLE001
        pass
    threshold = minimum * (1 + fisher.ppf(0.95, 1, n - p) * infl / (n - p))
    inside = sses <= threshold
    i0 = int(np.argmin(np.abs(delays - delay_hat)))
    if not inside[i0]:
        inside[i0] = True
    lo_i = i0
    while lo_i > 0 and inside[lo_i - 1]:
        lo_i -= 1
    hi_i = i0
    while hi_i < len(delays) - 1 and inside[hi_i + 1]:
        hi_i += 1
    bounded_low, bounded_high = lo_i == 0 and delays[0] > 0, hi_i == len(delays) - 1
    low_edge = delays[lo_i] if lo_i == 0 else float(np.interp(threshold, [sses[lo_i - 1], sses[lo_i]][::-1], [delays[lo_i - 1], delays[lo_i]][::-1])) if sses[lo_i - 1] != sses[lo_i] else delays[lo_i]
    high_edge = delays[hi_i] if hi_i == len(delays) - 1 else float(np.interp(threshold, [sses[hi_i], sses[hi_i + 1]], [delays[hi_i], delays[hi_i + 1]])) if sses[hi_i] != sses[hi_i + 1] else delays[hi_i]
    return dict(low=float(low_edge), high=float(high_edge), unboundedHigh=bool(hi_i == len(delays) - 1), unboundedLow=bool(bounded_low))


def _widths(payload):
    """Demi-largeurs de la boîte de la charge utile : (gain, tau, retard, second pôle ou None) telles que `recommend` les calcule."""
    errors, variation = payload["standardErrors"], payload["processVariationPercent"]
    second = payload["secondTauSeconds"]
    w = recommend._half_widths(payload["gain"], payload["tauSeconds"], payload["delaySeconds"], errors, variation, second)
    fraction = 0.0 if variation is None else variation / 100.0
    h2 = w[3] if len(w) == 4 else (fraction * second if second is not None else None)
    return list(w[:3]) + [h2]


def _enlarged(base, extra):
    """Charge utile BASE avec demi-largeurs max(BASE, extra) ; `extra` = (gain, tau, retard, second pôle) de demi-largeurs ou None (composante muette).
    Le second pôle n'entre dans la boîte (comme dans BASE : jamais) que si une composante en fournit une demi-largeur."""
    payload = json.loads(json.dumps(base))
    w = _widths(base)
    h = [max(w[i], extra[i] or 0.0) for i in range(3)]
    errors = dict(gain=h[0] / recommend.COVERAGE, tauSeconds=h[1] / recommend.COVERAGE, delaySeconds=h[2] / recommend.COVERAGE)
    if base["secondTauSeconds"] is not None and extra[3] is not None:
        errors["secondTauSeconds"] = max(w[3], extra[3]) / recommend.COVERAGE
    payload["standardErrors"] = errors
    return payload


def envelope_extra(base_m, base_s):
    """Composante A : demi-largeurs minimales, autour du nominal de M, qui contiennent la boîte de M et celle de M'."""
    wm, ws = _widths(base_m), _widths(base_s)
    centres_m = (base_m["gain"], base_m["tauSeconds"], base_m["delaySeconds"], base_m["secondTauSeconds"])
    centres_s = (base_s["gain"], base_s["tauSeconds"], base_s["delaySeconds"], base_s["secondTauSeconds"])
    out = []
    for c, w, cs, wsi in zip(centres_m, wm, centres_s, ws):
        if c is None or w is None or cs is None or wsi is None:
            out.append(None)
            continue
        out.append(max(w, abs(cs - c) + wsi))
    return out


def run_arm(payload, plant, ts, horizon, cache):
    key = json.dumps(payload, sort_keys=True, default=float)
    if key in cache:
        return cache[key]
    try:
        plan = recommend.calculate(payload)
    except (ValueError, KeyError, TypeError) as error:
        entry = dict(outcome="tuning_refused", reason=f"exception:{type(error).__name__}:{error}")
    else:
        if plan.get("decision") != "recommended":
            entry = dict(outcome="tuning_refused", reason=",".join(plan.get("reasons") or []))
        else:
            chosen = plan["recommendation"]
            entry = dict(outcome="recommended", responseSeconds=chosen["responseSeconds"], **rf.evaluate(plant, ts, chosen["controller"], horizon))
    cache[key] = entry
    return entry


def p1_f36b(selected, report, swapped, ts, plant, horizon, trials=None):
    cache = {}
    by_arm = {arm: {} for arm in ARMS}
    diag = dict(info={k: v for k, v in (LAST.get("info") or {}).items() if isinstance(v, (int, float, str))}, warnings=list(report.get("warnings") or []),
                standardErrorsPublished=report.get("standardErrors") is not None, delayInterval=list(report["delayIntervalSeconds"]),
                gain=report["gain"], tau=report["tauSeconds"], tau2=report.get("secondTauSeconds"), delay=report["delaySeconds"],
                swapped=None if not swapped else {k: swapped.get(k) for k in ("gain", "tauSeconds", "secondTauSeconds", "delaySeconds")})
    if selected == "SOPDT":
        diag["boundaryTau2"] = bool(abs(report["tauSeconds"] - report["secondTauSeconds"]) <= 0.01 * report["tauSeconds"])
    steps = None
    try:
        steps = fopdt.read_trials(trials)
    except Exception as error:                                           # noqa: BLE001
        diag["readTrialsError"] = f"{type(error).__name__}"
    prof, cov, covariance_failure = None, None, None
    if steps is not None and selected in ("FOPDT", "SOPDT"):
        training = steps[0]
        try:
            prof = profile_delay(selected, training, report)
        except Exception as error:                                       # noqa: BLE001
            diag["profileError"] = f"{type(error).__name__}: {error}"
        try:
            cov = covariance(selected, training, report)
        except Exception as error:                                       # noqa: BLE001
            covariance_failure = f"{type(error).__name__}: {error}"
        diag["profile"] = prof
        diag["covarianceAvailable"] = cov is not None
        if covariance_failure:
            diag["covarianceError"] = covariance_failure
    for objective in OBJECTIVES:
        assessment = fitness.assess(selected, report, [], ts, objective=objective, swapped=swapped, estimate_compatible=True)
        head = dict(selected=selected, state=assessment["state"], estimatedVariation=assessment.get("estimatedVariation"), reason=assessment.get("reason"),
                    estimationFailure=assessment.get("estimationFailure"))
        if assessment["state"] != "compatible":
            for arm in ARMS:
                by_arm[arm][objective] = dict(head, outcome="refused")
            continue
        variation = assessment.get("estimatedVariation")
        base = fitness.guided_payload(selected, report, ts, variation, objective)
        extras = {}
        if swapped and swapped.get("gain") is not None and swapped.get("delayIntervalSeconds") is not None:
            try:
                extras["A"] = envelope_extra(base, fitness.guided_payload(selected, swapped, ts, variation, objective))
            except (KeyError, TypeError, ValueError):
                extras["A"] = None
        else:
            extras["A"] = None
        d_nominal = base["delaySeconds"]
        if prof is not None:
            onset = float(report["delayIntervalSeconds"][1]) - float(report["delayIntervalSeconds"][0])
            extras["B"] = [None, None, max(d_nominal - prof["low"], prof["high"] + onset - d_nominal, 0.0), None]
        else:
            extras["B"] = None
        if cov is not None:
            q = chi2.ppf(0.95, cov.shape[0])
            half = [math.sqrt(q * cov[i, i]) for i in range(cov.shape[0])]
            extras["C"] = [half[0], half[1], half[-1], half[2] if cov.shape[0] == 4 else None]
        else:
            extras["C"] = None
        for arm, components in ARMS.items():
            if arm == "BASE":
                by_arm[arm][objective] = dict(head, **run_arm(base, plant, ts, horizon, cache))
                continue
            parts = [extras[c] for c in components]
            if any(p is None for p in parts):
                reason = {"A": "inconsistency_unavailable", "B": "delay_profile_unavailable", "C": "uncertainty_not_estimable"}[next(c for c in components if extras[c] is None)]
                by_arm[arm][objective] = dict(head, outcome="abstained", reason=reason)
                continue
            merged = [max([x for x in column if x is not None] or [0.0]) or None for column in zip(*parts)]
            by_arm[arm][objective] = dict(head, **run_arm(_enlarged(base, merged), plant, ts, horizon, cache))
    return dict(selected=selected, outcome=by_arm["BASE"]["balanced"]["outcome"], byObjective=by_arm["BASE"], arms=by_arm, diag=diag, version=VERSION)


def install(noise, start, count):
    f.START, f.COUNT = start, count
    f.FAMILIES, f.SNRS, f.LENGTHS = ("P2", "P3", "P6"), (20, 50, 200), (3, 5, 8)
    _capture_build(noise)
    f.p1 = lambda selected, report, swapped, ts, plant, horizon: p1_f36b(selected, report, swapped, ts, plant, horizon, trials=LAST.get("trials"))
