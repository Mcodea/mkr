"""IPDT : procédé intégrateur avec constante de temps et temps mort, G(s) = K exp(-theta s) / (s (tau s + 1)), identifié sur un échelon en boucle ouverte.

Réponse indicielle (Skogestad 2003, J. Process Control 13:291-309, § procédés intégrateurs ; Åström & Hägglund 2006) : y(t) = baseline + K A [t' - tau (1 - exp(-t'/tau))], t' = max(t - theta, 0).
Le gain K (pente asymptotique en unités de mesure par seconde et par unité de commande) est linéaire : il est profilé analytiquement ; (tau, theta) par moindres carrés multi-départs, comme SOPDT.
Mêmes diagnostics, mêmes avertissements et mêmes incertitudes locales (Jacobien numérique, publiées seulement pour un ajustement bien conditionné à résidus blancs) que les autres familles.
Aucune règle de « queue » n'est imposée ici : la preuve de la rampe est le rôle de l'orientation (trial_orientation) et de la porte de validation sur l'essai indépendant."""
import math

import numpy as np
from scipy.optimize import least_squares

import fopdt
from fopdt import delay_interval, delay_warnings, diagnostics, read_trials, residual_lag_bound

VERSION = "1.0.0"


def basis(times, tau, delay):
    t = np.maximum(times - delay, 0.0)
    return t + tau * np.expm1(-t / tau)


def estimate(step):
    """Ajuste un essai : (gain, tau, delay, borne basse de tau, horizon)."""
    horizon = float(step.times[-1])
    cadence = float(np.median(np.diff(step.times)))
    low = cadence / 4
    y = step.observations - step.baseline
    scale = float(np.max(np.abs(y)))
    normalized = y / scale

    def parameters(p):
        return min(horizon, max(low, math.exp(p[0]))), p[1] * horizon

    def profile(p):
        curve = basis(step.times, *parameters(p)) / horizon
        amplitude = float(np.dot(curve, normalized) / np.dot(curve, curve))
        return amplitude * curve - normalized, amplitude

    bounds = ([math.log(low), 0.0], [math.log(horizon), 0.5])
    candidates = []
    for tau in (0.01, 0.05, 0.2, 0.6):
        for delay in (0.0, 0.1, 0.3):
            x = [math.log(min(horizon, max(low, tau * horizon))), delay]
            try:
                result = least_squares(lambda p: profile(p)[0], x, bounds=bounds, max_nfev=200, ftol=1e-10, xtol=1e-10, gtol=1e-10)
            except (ValueError, FloatingPointError):
                continue
            if result.success and np.all(np.isfinite(result.fun)):
                candidates.append(result)
    if not candidates:
        raise ValueError("fit_solver")
    best = min(candidates, key=lambda result: result.cost)
    tau, delay = parameters(best.x)
    gain = profile(best.x)[1] * scale / horizon / step.amplitude
    if not math.isfinite(gain) or gain == 0:
        raise ValueError("fit_response")
    return gain, tau, delay, low, horizon


def identify(payload):
    training, validation = read_trials(payload)
    gain, tau, delay, low, horizon = estimate(training)
    cadence = float(np.median(np.diff(training.times)))
    warnings = []
    if tau <= 1.02 * low or tau >= 0.98 * horizon or delay >= 0.49 * horizon:
        warnings.append("parameter_bound")
    warnings.extend(delay_warnings(delay, training))
    if min(training.times[-1], validation.times[-1]) - delay < 3 * tau:
        warnings.append("short_horizon")             # la rampe asymptotique n'est pas observée : tau et K sont corrélés
    if tau < cadence:
        warnings.append("lag_resolution")
    train_fit = diagnostics(training, gain, basis(training.times, tau, delay))
    if train_fit["residualLagOne"] is not None and abs(train_fit["residualLagOne"]) > residual_lag_bound(len(training.times)):
        warnings.append("correlated_residuals")
    errors = None
    if not fopdt.blocking_warnings(warnings) and train_fit["residualLagOne"] is not None:
        from model_drift import numerical_errors
        errors = numerical_errors(training, ("gain", "tauSeconds", "delaySeconds"), dict(gain=gain, tauSeconds=tau, delaySeconds=delay),
                                  lambda v: basis(training.times, v[1], v[2]))
        errors = fopdt.inflate_errors(errors, train_fit["residualLagOne"])
    return dict(algorithmVersion=VERSION, gain=gain, tauSeconds=tau, standardErrors=errors, delaySeconds=delay, delayIntervalSeconds=delay_interval(delay, training),
                tauLowerSeconds=low, tauUpperSeconds=horizon, delayUpperSeconds=horizon / 2, warnings=warnings, training=train_fit,
                validation=diagnostics(validation, gain, basis(validation.times, tau, delay)))
