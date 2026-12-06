"""SOPDT step estimator with ordered, positive, real time constants."""
import math

import numpy as np
from scipy.optimize import least_squares

import fopdt
from fopdt import delay_interval, delay_warnings, diagnostics, read_trials, residual_lag_bound


def basis(times, tau_slow, tau_fast, delay):
    z = np.maximum(times - delay, 0) / tau_slow
    w = z * ((tau_slow - tau_fast) / tau_fast)
    phi = np.divide(-np.expm1(-w), w, out=np.ones_like(w), where=w != 0)
    return np.maximum(0, -np.expm1(-z) - np.exp(-z) * z * phi)


def estimate(step):
    """Fit one trial: (gain, slow time constant, fast time constant, delay, lowest time constant bound, horizon)."""
    horizon = float(step.times[-1])
    cadence = float(np.median(np.diff(step.times)))
    low = cadence / 4
    y = step.observations - step.baseline
    scale = float(np.max(np.abs(y)))
    normalized = y / scale

    def parameters(p):
        slow = min(horizon, max(low, math.exp(p[0])))
        return slow, low + (slow - low) * p[1], p[2] * horizon

    def profile(p):
        curve = basis(step.times, *parameters(p))
        amplitude = float(np.dot(curve, normalized) / np.dot(curve, curve))
        return amplitude * curve - normalized, amplitude

    bounds = ([math.log(low), 0, 0], [math.log(horizon), 1, 0.5])
    candidates = []
    for slow in (0.08, 0.25, 0.65):
        for pole_ratio in (0.2, 0.55, 0.9):
            for delay in (0, 0.15, 0.4):
                x = [math.log(min(horizon, max(low, slow * horizon))), pole_ratio, delay]
                result = least_squares(lambda p: profile(p)[0], x, bounds=bounds,
                                       max_nfev=200, ftol=1e-10, xtol=1e-10, gtol=1e-10)
                if result.success:
                    candidates.append(result)
    if not candidates:
        raise ValueError("fit_solver")
    best = min(candidates, key=lambda result: result.cost)
    slow, fast, delay = parameters(best.x)
    gain = profile(best.x)[1] * scale / step.amplitude
    if not math.isfinite(gain) or gain == 0:
        raise ValueError("fit_response")
    return gain, slow, fast, delay, low, horizon


def identify(payload):
    training, validation = read_trials(payload)
    gain, slow, fast, delay, low, horizon = estimate(training)
    cadence = float(np.median(np.diff(training.times)))
    warnings = []
    if fast <= 1.02 * low or slow >= 0.98 * horizon or delay >= 0.49 * horizon:
        warnings.append("parameter_bound")
    warnings.extend(delay_warnings(delay, training))
    if min(training.times[-1], validation.times[-1]) - delay < 5 * slow:
        warnings.append("short_horizon")
    if fast < cadence:
        warnings.append("fast_pole_resolution")
    if fast / slow >= 0.95:
        warnings.append("close_poles")
    train_fit = diagnostics(training, gain, basis(training.times, slow, fast, delay))
    if train_fit["residualLagOne"] is not None and abs(train_fit["residualLagOne"]) > residual_lag_bound(len(training.times)):
        warnings.append("correlated_residuals")
    errors = None
    if not fopdt.blocking_warnings(warnings) and train_fit["residualLagOne"] is not None:
        # Local standard errors from the numerical Jacobian, conditional on the measured baseline and input (same method as the
        # drift check); published only for a well-conditioned fit with white residuals, otherwise None: no meaningless number.
        from model_drift import numerical_errors
        fitted = dict(gain=gain, tauSeconds=slow, secondTauSeconds=fast, delaySeconds=delay)
        errors = numerical_errors(training, ("gain", "tauSeconds", "secondTauSeconds", "delaySeconds"), fitted,
                                  lambda v: basis(training.times, v[1], v[2], v[3]))
        errors = fopdt.inflate_errors(errors, train_fit["residualLagOne"])
    import delay_profile                                                    # F36b/F36c : incertitude du retard par vraisemblance de profil
    interval = delay_interval(delay, training)
    try:
        profile = delay_profile.interval("SOPDT", training, gain, slow, fast, delay)
    except (ValueError, FloatingPointError, np.linalg.LinAlgError):
        profile = None
    return dict(algorithmVersion="1.2.0", gain=gain, tauSeconds=slow, secondTauSeconds=fast, standardErrors=errors,
                delayProfileIntervalSeconds=None if profile is None else [profile["low"], profile["high"]],
                delayUncertaintyHalfWidthSeconds=delay_profile.half_width(profile, interval),
                delaySeconds=delay, delayIntervalSeconds=interval, tauLowerSeconds=low, tauUpperSeconds=horizon,
                delayUpperSeconds=horizon / 2, warnings=warnings, training=train_fit,
                validation=diagnostics(validation, gain, basis(validation.times, slow, fast, delay)))
