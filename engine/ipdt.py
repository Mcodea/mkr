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


def profile_region(step, level=0.99, inflation=1.0):
    """Région de confiance de PROFIL (rapport de vraisemblance, deux paramètres non linéaires) de (tau, delay), protocole `protocole-profil-IPDT.md`.
    y = b + s c(t ; tau, theta) : b (ligne de base, avec les échantillons d'avant l'échelon) et s = K A sont ajustés conditionnellement. Retourne un dict :
    best (tau, delay), tauInterval, delayInterval, gainStandardError (max sur la région), equivalentStandardErrors ; None si le calcul est impossible."""
    from scipy import stats
    n_base = int(step.baseline_samples)
    n = len(step.times)
    if n < 12 or n_base < 3:
        return None
    t, y = np.asarray(step.times, float), np.asarray(step.observations, float)
    cadence = float(np.median(np.diff(t)))
    horizon = float(t[-1])
    taus = np.geomspace(cadence / 4, horizon, 50)
    theta_step = max(cadence / 4, horizon / 1000)
    thetas = np.arange(0.0, horizon / 2, theta_step)
    w = float(n_base)
    sy_all, syy_all = float(np.sum(y)), float(np.dot(y, y))
    fixed = (n_base - 1) * step.baseline_noise ** 2
    a11 = w + n
    r1 = w * step.baseline + sy_all
    sse = np.full((len(taus), len(thetas)), np.inf)
    gain_variance = np.full((len(taus), len(thetas)), np.inf)
    shifted = np.maximum(t[:, None] - thetas[None, :], 0.0)                      # (n, n_theta)
    for i, tau in enumerate(taus):
        curve = shifted + tau * np.expm1(-shifted / tau)
        sx, sxx, sxy = curve.sum(axis=0), (curve * curve).sum(axis=0), curve.T @ y
        det = a11 * sxx - sx ** 2
        with np.errstate(divide="ignore", invalid="ignore"):
            b = (r1 * sxx - sx * sxy) / det
            s = (a11 * sxy - sx * r1) / det
            value = w * step.baseline ** 2 + syy_all - (b * r1 + s * sxy) + fixed
            ok = np.isfinite(value) & (det > 0)
            sse[i] = np.where(ok, np.maximum(value, 0.0), np.inf)
            gain_variance[i] = np.where(ok, a11 / det, np.inf)                   # (A^-1)[s, s] / sigma^2
    if not np.any(np.isfinite(sse)):
        return None
    df = n + n_base - 4
    best = np.unravel_index(np.argmin(sse), sse.shape)
    critical = sse[best] * (1 + inflation * 2 * stats.f.ppf(level, 2, df) / df)
    inside = sse <= critical
    inside[best] = True
    tau_cells, theta_cells = taus[np.any(inside, axis=1)], thetas[np.any(inside, axis=0)]
    tau_hat, theta_hat = float(taus[best[0]]), float(thetas[best[1]])
    sigma2 = sse[best] / df
    gain_se = float(math.sqrt(inflation * sigma2 * np.max(gain_variance[inside]))) / (abs(step.amplitude) * 1.0)
    # la région est discrète : chaque borne est élargie d'une maille de grille (conservateur ; sans cela une donnée sans bruit donne une région d'une seule cellule qui peut manquer la vérité)
    tau_step_up = float(taus[min(np.flatnonzero(taus == tau_cells.max())[0] + 1, len(taus) - 1)])
    tau_step_down = float(taus[max(np.flatnonzero(taus == tau_cells.min())[0] - 1, 0)])
    tau_interval = [tau_step_down, tau_step_up]
    delay_interval_ = [max(float(theta_cells.min()) - theta_step, 0.0), float(theta_cells.max()) + theta_step]
    return dict(basis="profile_region_99", best=dict(tauSeconds=tau_hat, delaySeconds=theta_hat), tauIntervalSeconds=tau_interval, delayIntervalSeconds=delay_interval_,
                gainStandardError=gain_se,
                equivalentStandardErrors=dict(gain=gain_se, tauSeconds=max(tau_hat - tau_interval[0], tau_interval[1] - tau_hat, 1e-12) / 2,
                                              delaySeconds=max(theta_hat - delay_interval_[0], delay_interval_[1] - theta_hat, 1e-12) / 2))
