"""Integrating process with dead time, fitted to an open-loop step."""
import math

import numpy as np

import fopdt
from fopdt import delay_interval, delay_warnings, diagnostics, read_trials, residual_lag_bound


class TailRefusal(ValueError):
    """Refus de la règle de queue : `state` distingue l'incompatibilité démontrée (`incompatible`) de l'absence de preuve (`insufficient_data`)."""

    def __init__(self, state):
        # `fit_integrator_tail` : absence de preuve d'une pente finale (données insuffisantes) ; `fit_integrator_tail_incompatible` : ralentissement ou inversion DÉMONTRÉS (incompatibilité)
        super().__init__("fit_integrator_tail_incompatible" if state == "incompatible" else "fit_integrator_tail")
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
    if not fopdt.blocking_warnings(warnings) and train_fit["residualLagOne"] is not None:
        from model_drift import numerical_errors
        errors = numerical_errors(training, ("gain", "delaySeconds"), dict(gain=gain, delaySeconds=delay),
                                  lambda v: np.maximum(training.times - v[1], 0))
        errors = fopdt.inflate_errors(errors, train_fit["residualLagOne"])
    # Incertitude par profil de vraisemblance à 99 % (étude W8 v2, adoptée) : c'est elle, et non les erreurs-types locales (souvent non publiées), qui alimente la boîte d'incertitude du réglage.
    try:
        profile = profile_interval(training, 0.99, fopdt.autocorrelation_inflation(train_fit["residualLagOne"]))
    except (ValueError, ArithmeticError, np.linalg.LinAlgError, IndexError):             # champ auxiliaire : son échec ne doit jamais faire échouer l'identification
        profile = None
        warnings.append("uncertainty_profile_unavailable")
    uncertainty = None
    if profile is not None:
        low, high, _, gain_error = profile
        uncertainty = dict(basis="profile_likelihood_99", delayIntervalSeconds=[low, high], gainStandardError=gain_error,
                           equivalentStandardErrors=dict(gain=gain_error, tauSeconds=0.0, delaySeconds=max((high - low) / 2 / 2.0, 1e-12)))
    # Incertitude de structure (étude F20, D1 adopté) : région de profil de l'IPDT, sur laquelle `recommend` juge aussi le réglage (l'intégrateur pur n'est pas distinguable d'un intégrateur avec inertie).
    from integrator_structure import structure as model_set
    structure = model_set(payload)
    if structure is None:
        warnings.append("structure_unavailable")
    return dict(algorithmVersion="1.4.0", gain=gain, delaySeconds=delay, delayIntervalSeconds=delay_interval(delay, training),
                standardErrors=errors, uncertainty=uncertainty, structure=structure, delayUpperSeconds=horizon / 2, warnings=warnings,
                training=train_fit, validation=diagnostics(validation, gain, np.maximum(validation.times - delay, 0)))


def profile_interval(step, level=0.95, inflation=1.0):
    """Intervalle de confiance de PROFIL (rapport de vraisemblance, résidus blancs) du retard d'un intégrateur pur, protocole `protocole-incertitude-integrateur.md`.
    Modèle y = b + g A (t - θ)+ avec b, g ajustés par moindres carrés conditionnellement à θ ; la ligne de base b est estimée avec les échantillons d'avant l'échelon (observation
    pondérée par leur nombre : l'incertitude de b déplace le début de la rampe). Retards admis : SSE(θ) <= SSE_min (1 + t²/ddl), t quantile de Student bilatéral, ddl = n + n_base - 3.
    Calcul en forme fermée (sommes cumulées, équations normales 2 x 2) : O(n + grille). Retourne (borne basse, borne haute, retard estimé, erreur-type de la pente au retard le plus
    défavorable de l'intervalle) ; None si le calcul est impossible."""
    from scipy import stats
    n_base = int(step.baseline_samples)
    n = len(step.times)
    if n < 10 or n_base < 3:
        return None
    t, y = np.asarray(step.times, float), np.asarray(step.observations, float)
    cadence = float(np.median(np.diff(t)))
    half = float(t[-1]) / 2
    grid = np.arange(0.0, half, max(cadence / 10, half / 4000))
    # sommes suffixes sur t > θ (t est croissant)
    start = np.searchsorted(t, grid, side="right")
    def suffix(values):
        return np.concatenate((np.cumsum(values[::-1])[::-1], [0.0]))
    count, s_t, s_y, s_ty = (n - start).astype(float), suffix(t)[start], suffix(y)[start], suffix(t * y)[start]
    s_tt = suffix(t * t)[start]
    sx = s_t - count * grid                                      # sum x
    sxx = s_tt - 2 * grid * s_t + count * grid ** 2              # sum x^2
    sxy = s_ty - grid * s_y                                      # sum x y
    sy_all, syy_all = float(np.sum(y)), float(np.dot(y, y))
    w = float(n_base)                                            # pseudo-observation (x = 0, y = baseline, poids n_base)
    # équations normales du problème augmenté : [[w + n, sx], [sx, sxx]] [b, g] = [w y0 + sum y, sxy]
    a11, a12, a22 = w + n, sx, sxx
    r1, r2 = w * step.baseline + sy_all, sxy
    det = a11 * a22 - a12 ** 2
    with np.errstate(divide="ignore", invalid="ignore"):
        b = (r1 * a22 - a12 * r2) / det
        g = (a11 * r2 - a12 * r1) / det
        sse = w * step.baseline ** 2 + syy_all - (b * r1 + g * r2) + (n_base - 1) * step.baseline_noise ** 2
    sse = np.where(np.isfinite(sse) & (det > 0), np.maximum(sse, 0.0), np.inf)       # arrondis : jamais négatif (données sans bruit)
    if not np.any(np.isfinite(sse)):
        return None
    df = n + n_base - 3
    best = int(np.argmin(sse))
    critical = sse[best] * (1 + inflation * stats.t.ppf(0.5 + level / 2, df) ** 2 / df)       # inflation = n / n_eff (autocorrélation des résidus, protocole W9b)
    inside = np.flatnonzero((sse <= critical) | (np.arange(len(sse)) == best))              # le minimum appartient toujours à l'intervalle
    low, high = float(grid[inside[0]]), float(grid[inside[-1]])
    sigma2 = sse[best] / df
    errors = [math.sqrt(inflation * sigma2 * a11 / det[i]) / abs(step.amplitude) for i in (best, int(inside[-1]))]       # (A^-1)[g, g] = a11 / det
    return low, high, float(grid[best]), max(errors)
