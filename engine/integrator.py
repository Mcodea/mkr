"""Integrating process with dead time, fitted to an open-loop step."""
import math

import numpy as np

from fopdt import delay_interval, delay_warnings, diagnostics, read_trials, residual_lag_bound


class TailRefusal(ValueError):
    """Refus de la règle de queue : `state` distingue l'incompatibilité démontrée (`incompatible`) de l'absence de preuve (`insufficient_data`)."""

    def __init__(self, state):
        super().__init__("fit_integrator_tail")
        self.state = state


def profile_delay(times, observed):
    """Maximize explained sum of squares over every active-sample interval."""
    def suffix(values):
        return np.cumsum(values[::-1])[::-1]

    # The final time is 1, so at least one sample is active on the whole search domain.
    edges = np.concatenate(([0.0], times[(times > 0) & (times < 0.5)], [0.5]))
    starts = np.searchsorted(times, edges[:-1], side="right")
    a, b = suffix(times * observed)[starts], suffix(observed)[starts]
    c, d = suffix(times * times)[starts], suffix(times)[starts]
    n = len(times) - starts
    divisor = b * d - a * n
    critical = np.divide(b * c - a * d, divisor, out=edges[:-1].copy(), where=divisor != 0)
    critical = np.clip(critical, edges[:-1], edges[1:])
    candidates = np.column_stack((edges[:-1], edges[1:], critical))
    numerators = a[:, None] - b[:, None] * candidates
    denominators = c[:, None] - 2 * d[:, None] * candidates + n[:, None] * candidates**2
    i, j = np.unravel_index(np.argmax(numerators**2 / denominators), candidates.shape)
    return float(candidates[i, j]), float(numerators[i, j] / denominators[i, j])


def estimate(step):
    """Fit one trial: (gain, delay, delay fraction of the horizon)."""
    horizon = float(step.times[-1])
    y = step.observations - step.baseline
    scale = float(np.max(np.abs(y)))
    fraction, normalized_gain = profile_delay(step.times / horizon, y / scale)
    delay = fraction * horizon
    gain = normalized_gain * scale / horizon / step.amplitude
    if not math.isfinite(gain) or gain == 0:
        raise ValueError("fit_response")
    return gain, delay, fraction


def identify(payload):
    training, validation = read_trials(payload)
    horizon = float(training.times[-1])
    gain, delay, fraction = estimate(training)

    def tail_change(step):
        n = len(step.observations)
        window = max(2, n // 8)
        first = float(np.mean(step.observations[-2 * window:-window]))
        last = float(np.mean(step.observations[-window:]))
        return last - first

    from tail_test import integrating_evidence
    expected_sign = math.copysign(1, gain * training.amplitude)
    # Règle de queue (W3, protocole v2 adopté) : preuve statistique d'une pente finale encore non nulle sans ralentissement démontré (erreur-type robuste à
    # l'autocorrélation). L'ancienne règle (variation de queue > 4 x tolérance saisie) n'est conservée que comme avertissement.
    evidence = integrating_evidence(training.times, training.observations, delay, expected_sign, rule="no_slowdown")
    if evidence["state"] != "admissible":
        raise TailRefusal(evidence["state"])
    warnings = []
    if expected_sign * tail_change(training) <= 4 * payload["pvTolerance"]:
        warnings.append("integrator_tail_below_tolerance")
    if fraction >= 0.49:
        warnings.append("parameter_bound")
    warnings.extend(delay_warnings(delay, training))
    if integrating_evidence(validation.times, validation.observations, delay, math.copysign(1, gain * validation.amplitude), rule="no_slowdown")["state"] != "admissible":
        warnings.append("integrator_validation_tail")
    train_fit = diagnostics(training, gain, np.maximum(training.times - delay, 0))
    if train_fit["residualLagOne"] is not None and abs(train_fit["residualLagOne"]) > residual_lag_bound(len(training.times)):
        warnings.append("correlated_residuals")
    errors = None
    if set(warnings) - {"delay_onset_uncertainty"} == set() and train_fit["residualLagOne"] is not None:
        from model_drift import numerical_errors
        errors = numerical_errors(training, ("gain", "delaySeconds"), dict(gain=gain, delaySeconds=delay),
                                  lambda v: np.maximum(training.times - v[1], 0))
    return dict(algorithmVersion="1.2.0", gain=gain, delaySeconds=delay, delayIntervalSeconds=delay_interval(delay, training),
                standardErrors=errors, delayUpperSeconds=horizon / 2, warnings=warnings,
                training=train_fit, validation=diagnostics(validation, gain, np.maximum(validation.times - delay, 0)))


def profile_interval(step, level=0.95):
    """Intervalle de confiance de PROFIL (rapport de vraisemblance, résidus blancs) du retard d'un intégrateur pur, protocole `protocole-incertitude-integrateur.md`.
    Modèle y = b + g A (t - θ)+ avec b, g ajustés par moindres carrés conditionnellement à θ ; la ligne de base b est estimée avec les échantillons d'avant l'échelon (observation
    pondérée par leur nombre : l'incertitude de b déplace le début de la rampe). Retards admis : SSE(θ) <= SSE_min (1 + t²/ddl), t quantile de Student bilatéral, ddl = n + n_base - 3.
    Retourne (borne basse, borne haute, retard estimé, erreur-type de la pente au retard le plus défavorable de l'intervalle) ; None si le calcul est impossible."""
    from scipy import stats
    n_base = int(step.baseline_samples)
    n = len(step.times)
    if n < 10 or n_base < 3:
        return None
    t, y = step.times, step.observations
    cadence = float(np.median(np.diff(t)))
    grid = np.arange(0.0, float(t[-1]) / 2, cadence / 10)
    fixed = (n_base - 1) * step.baseline_noise ** 2                # dispersion des échantillons d'avant l'échelon, indépendante de θ
    sse = np.empty(len(grid)); cond = []
    for i, theta in enumerate(grid):
        x = np.maximum(t - theta, 0.0)
        design = np.column_stack((np.ones(n), x))
        weights = np.concatenate(([float(n_base)], np.ones(n)))                           # pseudo-observation de la ligne de base (x = 0)
        augmented = np.vstack((np.array([[1.0, 0.0]]), design))
        target = np.concatenate(([step.baseline], y))
        w = np.sqrt(weights)
        beta, *_ = np.linalg.lstsq(augmented * w[:, None], target * w, rcond=None)
        residual = (target - augmented @ beta) * w
        sse[i] = float(np.dot(residual, residual)) + fixed
        cond.append((beta, augmented * w[:, None]))
    df = n + n_base - 3
    best = int(np.argmin(sse))
    critical = sse[best] * (1 + stats.t.ppf(0.5 + level / 2, df) ** 2 / df)
    inside = np.flatnonzero(sse <= critical)
    low, high = float(grid[inside[0]]), float(grid[inside[-1]])
    sigma2 = sse[best] / df
    errors = []
    for index in (best, int(inside[-1])):
        covariance = sigma2 * np.linalg.inv(cond[index][1].T @ cond[index][1])
        errors.append(math.sqrt(covariance[1, 1]) / abs(step.amplitude))
    return low, high, float(grid[best]), max(errors)
