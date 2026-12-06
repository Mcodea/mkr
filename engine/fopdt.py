"""Candidate FOPDT identification from two disjoint, documented open-loop steps."""
from dataclasses import dataclass
from datetime import datetime
import math

import numpy as np
from scipy.optimize import least_squares

from csv_format import DEFAULT as DEFAULT_FORMAT, from_payload
from csv_quality import read_table

VERSION = "1.5.0"


@dataclass
class Step:
    times: np.ndarray
    observations: np.ndarray
    baseline: float
    amplitude: float
    onset_interval: float
    first_time: datetime
    last_time: datetime
    # Sample standard deviation of PV on the pre-step plateau: measured noise, independent of any fit.
    baseline_noise: float = 0.0
    # Number of pre-step samples that produced `baseline` (its mean has standard error baseline_noise / sqrt(baseline_samples)).
    baseline_samples: int = 0
    # Sommes du palier d'avant l'échelon pour la corrélation de rang un du bruit : sum (x_k - m)(x_k+1 - m) et sum (x_k - m)^2 (protocole W9).
    baseline_lag_sum: float = 0.0
    baseline_square_sum: float = 0.0


MANUAL_COLUMN = "MANUAL"     # écrite par l'acquisition automate de MKR : 1 quand le mode lu est la valeur déclarée « manuel »


def require_manual(headers, rows, fmt, code):
    """Refuse une fenêtre d'identification en boucle ouverte qui contient une ligne hors mode manuel (audit P0-6, protection côté moteur).

    Sans colonne MANUAL, rien n'est supposé sur le mode (comportement inchangé : la limite P0-6 subsiste pour ces données) ; avec la colonne,
    une valeur absente, illisible ou différente de 1 n'est PAS « manuel » (même convention que step_finder). Renvoie True si le mode a été vérifié."""
    if MANUAL_COLUMN not in headers:
        return False
    index = headers.index(MANUAL_COLUMN)
    for row in rows:
        try:
            manual = number(row[index], fmt) == 1.0
        except (ValueError, IndexError):
            manual = False
        if not manual:
            raise ValueError(code)
    return True


def number(cell, fmt=None):
    value = (fmt or DEFAULT_FORMAT).number(cell)
    if not math.isfinite(value) or abs(value) > 1e100:
        raise ValueError("fit_data")
    return value


def _locate_step(source, input_tolerance, strict=True):
    """Lit un essai et repère l'échelon : (dates, times, inputs, outputs, i, delta). Extrait de read_step SANS changement de comportement (mêmes refus, mêmes codes)."""
    required = {"raw", "delimiter", "timeColumn", "mvColumn", "pvColumn"}
    optional = source.keys() - {"format"} if isinstance(source, dict) else None
    if not isinstance(source, dict) or (optional != required and optional != required | {"rowStart", "rowEnd"}):
        raise ValueError("fit_mapping")
    try:
        fmt = from_payload(source, source["delimiter"])
    except ValueError as error:
        raise ValueError("fit_mapping") from error
    headers, rows = read_table(source)
    if "rowStart" in source:
        first, last = source["rowStart"], source["rowEnd"]
        if (type(first) is not int or type(last) is not int
                or not 0 <= first < last < len(rows)):
            raise ValueError("fit_window")
        # Inclusive indices refer to original CSV data rows, excluding header.
        # The source is retained intact; only the fitting view is sliced.
        rows = rows[first:last + 1]
    columns = [source[field] for field in ("timeColumn", "mvColumn", "pvColumn")]
    if any(not isinstance(column, str) or column not in headers for column in columns) or len(set(columns)) != 3:
        raise ValueError("fit_mapping")
    if strict:                       # l'orientation (trial_orientation) lit elle-même le mode déclaré et accepte une commande qui varie : strict=False
        require_manual(headers, rows, fmt, "fit_not_manual")
    ti, ui, yi = [headers.index(column) for column in columns]
    dates = []
    for row in rows:
        try:
            dates.append(fmt.timestamp(row[ti]))
        except (OverflowError, ValueError) as error:
            raise ValueError("fit_time") from error
    times = np.array([(date - dates[0]).total_seconds() for date in dates])
    if np.any(np.diff(times) <= 0):
        raise ValueError("fit_time")
    inputs = np.array([number(row[ui], fmt) for row in rows])
    outputs = np.array([number(row[yi], fmt) for row in rows])
    candidates = np.flatnonzero(np.abs(inputs - inputs[0]) > 2 * input_tolerance)
    if not len(candidates):
        raise ValueError("fit_step")
    i = int(candidates[0])
    if i < 4 or len(rows) - i < 12:
        raise ValueError("fit_step")
    low, high = float(np.mean(inputs[:i])), float(np.mean(inputs[i:]))
    delta = high - low
    if strict and (abs(delta) <= max(10 * input_tolerance, 1e-14 * max(abs(low), abs(high)))
                   or np.max(np.abs(inputs[:i] - low)) > input_tolerance
                   or np.max(np.abs(inputs[i:] - high)) > input_tolerance):
        raise ValueError("fit_step")
    return dates, times, inputs, outputs, i, delta


def read_step(source, input_tolerance, output_tolerance):
    dates, times, inputs, outputs, i, delta = _locate_step(source, input_tolerance)
    baseline = float(np.mean(outputs[:i]))
    if np.max(np.abs(outputs[:i] - baseline)) > output_tolerance:
        raise ValueError("fit_baseline")
    if np.max(np.abs(outputs[i:] - baseline)) <= max(4 * output_tolerance, 1e-14 * abs(baseline), 1e-100):
        raise ValueError("fit_response")
    onset = float(times[i])
    # Calculate relative time directly from timestamps to retain sub-second resolution.
    relative = np.array([(date - dates[i]).total_seconds() for date in dates[i:]])
    if np.any(np.diff(relative) <= 0):
        raise ValueError("fit_time")
    return Step(relative, outputs[i:], baseline, delta, onset - float(times[i - 1]), dates[0], dates[-1],
                float(np.std(outputs[:i], ddof=1)), i,
                float(np.dot(outputs[:i - 1] - baseline, outputs[1:i] - baseline)) if i > 1 else 0.0, float(np.dot(outputs[:i] - baseline, outputs[:i] - baseline)))


# A residual RMSE below this fraction of the PV magnitude is floating-point round-off of an exact fit,
# eight orders of magnitude below any sensor resolution: its autocorrelation carries no information.
ROUND_OFF_RELATIVE = 1e-9

# Whiteness bound of the residual autocorrelation (Ljung, System Identification, 2nd ed., 1999, residual analysis): under a
# structurally adequate model with independent noise, the lag-one sample autocorrelation of N residuals lies within
# +/- 2.576 / sqrt(N) with 99 % probability. It replaces the former fixed 0.3 and 0.5 thresholds, which ignored N.
LJUNG_Z_99 = 2.576


def residual_lag_bound(samples):
    """Largest lag-one residual autocorrelation compatible with white residuals of `samples` points (99 % level)."""
    return min(1.0, LJUNG_Z_99 / math.sqrt(max(samples, 1)))


def is_round_off(rmse, scale):
    return rmse <= ROUND_OFF_RELATIVE * scale


# Above this ratio of onset uncertainty to delay, the delay is reported as an interval (audit NC-03).
ONSET_UNCERTAINTY_RATIO = 0.1


def delay_warnings(delay, step):
    """The MV step happened in (t[i-1], t[i]]: the true delay lies in [delay, delay + onset interval]."""
    if delay <= step.onset_interval:
        return ["delay_resolution"]
    if step.onset_interval > ONSET_UNCERTAINTY_RATIO * delay:
        return ["delay_onset_uncertainty"]
    return []


def delay_interval(delay, step):
    return [delay, delay + step.onset_interval]


def basis(times, tau, delay):
    return -np.expm1(-np.maximum(times - delay, 0) / tau)


def estimate(step):
    horizon = float(step.times[-1])
    cadence = float(np.median(np.diff(step.times)))
    tau_low, tau_high = cadence / 4, horizon
    delay_high = horizon / 2
    y = step.observations - step.baseline
    scale = float(np.max(np.abs(y)))
    normalized = y / scale
    bounds = ([math.log(tau_low), 0], [math.log(tau_high), 0.5])

    def profile(parameters):
        log_tau, delay_fraction = parameters
        shape = basis(step.times, math.exp(log_tau), delay_fraction * horizon)
        amplitude = np.dot(shape, normalized) / np.dot(shape, shape)
        return amplitude * shape - normalized, float(amplitude)

    candidates = []
    for fraction in (0.05, 0.2, 0.6):
        for delay in (0, 0.08, 0.24, 0.45):
            tau = np.clip(horizon * fraction, tau_low, tau_high)
            result = least_squares(lambda p: profile(p)[0], [math.log(tau), delay],
                                   bounds=bounds, max_nfev=150, ftol=1e-10, xtol=1e-10, gtol=1e-10)
            if result.success:
                candidates.append(result)
    if not candidates:
        raise ValueError("fit_solver")
    best = min(candidates, key=lambda result: result.cost)
    tau, delay = math.exp(best.x[0]), float(best.x[1] * horizon)
    if delay < max(1e-9 * horizon, 1e-12):
        delay = 0.0
    gain = profile([best.x[0], delay / horizon])[1] * scale / step.amplitude
    if not math.isfinite(gain) or gain == 0:
        raise ValueError("fit_response")
    return gain, tau, delay, tau_low, tau_high, delay_high


def diagnostics(step, gain, response):
    predicted = step.baseline + gain * step.amplitude * response
    residual = step.observations - predicted
    centered = residual - np.mean(residual)
    variance = float(np.dot(centered, centered))
    total = float(np.sum((step.observations - np.mean(step.observations)) ** 2))
    sse = float(np.dot(residual, residual))
    observed_range = float(np.ptp(step.observations))
    rmse = math.sqrt(sse / len(predicted))
    ratio = sse / total if total else math.inf
    # Residuals at floating-point round-off carry no information about model structure:
    # their correlation is reported as undetermined instead of raising a false warning (audit NC-10).
    round_off = is_round_off(rmse, float(np.max(np.abs(step.observations))))
    indices = np.unique(np.linspace(0, len(predicted) - 1, min(500, len(predicted)), dtype=int))
    return dict(
        samples=len(predicted), inputStep=step.amplitude, baseline=step.baseline, baselineNoise=step.baseline_noise,
        onsetIntervalSeconds=step.onset_interval, horizonSeconds=float(step.times[-1]),
        rmse=rmse, rangeNormalizedRmse=rmse / observed_range if observed_range > 0 else None,
        mae=float(np.mean(np.abs(residual))),
        rSquared=1 - ratio if math.isfinite(ratio) else None,
        residualLagOne=float(np.dot(centered[1:], centered[:-1]) / variance) if variance and not round_off else None,
        points=[dict(seconds=float(step.times[i]), observed=float(step.observations[i]),
                     predicted=float(predicted[i])) for i in indices],
    )


# Politique de bruit coloré (protocole W9b, ADOPTÉE) : "white" = historique (erreurs-types retenues dès que les résidus sont corrélés) ; "effective_dof" = erreurs-types publiées malgré des
# résidus corrélés, multipliées par racine(n / n_eff), n_eff = n (1 - rho) / (1 + rho) (degrés de liberté effectifs d'un AR(1), Bretherton et al. 1999).
COLORED_NOISE_POLICY = "effective_dof"        # W9b adopté (défaut) ; "white" = comportement historique pour reproduire les études antérieures
MAX_RHO = 0.95


def autocorrelation_inflation(lag):
    """n / n_eff pour une corrélation de rang un `lag` (1 si négative, indéterminée ou politique « white »)."""
    if COLORED_NOISE_POLICY != "effective_dof" or lag is None or lag <= 0:
        return 1.0
    rho = min(lag, MAX_RHO)
    return (1 + rho) / (1 - rho)


def blocking_warnings(warnings):
    """Avertissements qui interdisent de publier des erreurs-types."""
    ignored = {"delay_onset_uncertainty"} | ({"correlated_residuals"} if COLORED_NOISE_POLICY == "effective_dof" else set())
    return set(warnings) - ignored


def inflate_errors(errors, lag):
    if errors is None:
        return None
    factor = math.sqrt(autocorrelation_inflation(lag))
    return {k: v * factor for k, v in errors.items()}


def conditional_errors(step, gain, tau, delay, diagnostics, warnings):
    """Local iid residual error plus the propagated uncertainty of the measured baseline (the step instant stays conditional)."""
    correlation = diagnostics["residualLagOne"]
    if correlation is not None and abs(correlation) > residual_lag_bound(len(step.times)):
        warnings.append("correlated_residuals")
    # The onset interval is an exogenous uncertainty published as delayIntervalSeconds; it does not
    # invalidate the local residual errors, which stay conditional on the measured step instant.
    if blocking_warnings(warnings) or correlation is None:
        return None

    amplitude = gain * step.amplitude
    scale = float(np.max(np.abs(step.observations - step.baseline)))
    if diagnostics["rmse"] <= scale * 1e-12:
        return None
    # A sample at the estimated delay makes the delay derivative non-unique.
    if np.min(np.abs(step.times - delay)) <= 1e-8 * tau:
        warnings.append("delay_derivative")
        return None

    active = step.times > delay
    v = np.maximum(step.times - delay, 0) / tau
    exp = np.exp(-v)
    scaled_amplitude = amplitude / scale
    jacobian = np.column_stack((basis(step.times, tau, delay),
                               -scaled_amplitude * v * exp,
                               -scaled_amplitude * exp * active))
    _, singular, right = np.linalg.svd(jacobian, full_matrices=False)
    if singular[-1] <= 1e-6 * singular[0]:
        warnings.append("ill_conditioned")
        return None
    degrees = len(step.times) - jacobian.shape[1]
    sigma = diagnostics["rmse"] / scale * math.sqrt(len(step.times) / degrees)
    gram_inverse = (right.T / singular ** 2) @ right                    # (J'J)^-1
    covariance = sigma ** 2 * gram_inverse
    if step.baseline_samples > 1:
        # The baseline is itself the mean of a few noisy pre-step samples: its error moves every observation by the same offset and
        # shifts the estimates by (J'J)^-1 J' 1 delta (the gain, mostly set by the plateau level, most of all). Leaving this term out
        # understates the gain error by a factor of about two (LOT 0b, P0-1; same propagation as SOPDT and the integrator, model_drift.py).
        shift = gram_inverse @ (jacobian.T @ np.ones(len(step.times)))
        covariance = covariance + ((step.baseline_noise / scale) ** 2 / step.baseline_samples) * np.outer(shift, shift)
    standard = np.sqrt(np.diag(covariance))
    return inflate_errors(dict(gain=float(standard[0]) * abs(scale / step.amplitude),
                               tauSeconds=float(standard[1]) * tau, delaySeconds=float(standard[2]) * tau), correlation)


GRUBBS_ALPHA = 0.01                    # refus bilatéral de 1 % par essai d'une ligne de base gaussienne indépendante (même convention de 99 % que Ljung, LJUNG_Z_99)
TOLERANCE_ROUND_OFF = 1e-12            # plancher relatif : une ligne de base constante n'a pas de tolérance nulle (arrondi flottant)
RESPONSE_TOLERANCES = 4.0              # règle du moteur (read_step) : la réponse doit dépasser 4 fois la tolérance


def grubbs_critical(n, alpha=GRUBBS_ALPHA):
    """Valeur critique bilatérale du test de Grubbs (F. E. Grubbs, Technometrics 11 (1969) 1-21) : max |x - moyenne| / s sous bruit gaussien indépendant, n échantillons."""
    from scipy import stats
    t = float(stats.t.ppf(1.0 - alpha / (2.0 * n), n - 2))
    return (n - 1) / math.sqrt(n) * math.sqrt(t * t / (n - 2 + t * t))


def grubbs_p_value(statistic, n):
    """Probabilité (bilatérale, forme de Bonferroni du test de Grubbs) qu'un bruit gaussien indépendant de n échantillons produise une excursion maximale >= `statistic` écarts types."""
    from scipy import stats
    if statistic >= (n - 1) / math.sqrt(n):                     # valeur maximale atteignable : un seul point écarté de tous les autres
        return 0.0
    t = math.sqrt(n * (n - 2) * statistic ** 2 / ((n - 1) ** 2 - n * statistic ** 2))
    return float(min(1.0, 2.0 * n * stats.t.sf(t, n - 2)))


def suggest_pv_tolerance(source, input_tolerance):
    """Tolérance de mesure PROPOSÉE pour un essai : G(n, alpha) x s de la ligne de base (aucun seuil saisi). Ne modifie aucune règle du moteur : la valeur peut être remplacée.
    Retourne aussi la réponse observée et le minimum exigé par le moteur (4 x tolérance) pour expliquer un éventuel refus `fit_response`."""
    dates, times, inputs, outputs, i, delta = _locate_step(source, input_tolerance)
    base = outputs[:i]
    n = len(base)
    spread = float(np.std(base, ddof=1))
    mean = float(np.mean(base))
    tolerance = max(grubbs_critical(n) * spread, TOLERANCE_ROUND_OFF * max(1.0, abs(mean)))
    response = float(np.max(np.abs(outputs[i:] - mean)))
    excursion = float(np.max(np.abs(base - mean)))
    return dict(tolerance=tolerance, baselineSamples=n, baselineStd=spread, criticalValue=grubbs_critical(n), alpha=GRUBBS_ALPHA,
                baselineExcursionOverStd=excursion / spread if spread > 0 else None, grubbsPValue=grubbs_p_value(excursion / spread, n) if spread > 0 else None,
                observedResponse=response, requiredResponse=RESPONSE_TOLERANCES * tolerance, responseSufficient=response > RESPONSE_TOLERANCES * tolerance,
                stepAmplitudeFactorNeeded=max(1.0, RESPONSE_TOLERANCES * tolerance / response) if response > 0 else None,
                baselineExcursion=float(np.max(np.abs(base - mean))))


def suggest_tolerances(payload):
    """Opération IPC `suggest_tolerances` : tolérance de mesure proposée pour la paire d'essais (la plus grande des deux : aucun des deux essais ne doit être refusé à tort)."""
    if not isinstance(payload, dict) or payload.keys() != {"training", "validation", "mvTolerance"}:
        raise ValueError("fit_mapping")
    mv = payload["mvTolerance"]
    if type(mv) not in (float, int) or not 1e-100 <= mv <= 1e100:
        raise ValueError("fit_tolerance")
    trials = [suggest_pv_tolerance(payload[key], mv) for key in ("training", "validation")]
    tolerance = max(t["tolerance"] for t in trials)
    required = RESPONSE_TOLERANCES * tolerance
    factors = [max(1.0, required / t["observedResponse"]) if t["observedResponse"] > 0 else None for t in trials]
    return dict(algorithmVersion="1.0.0", pvTolerance=tolerance, basis="grubbs_baseline_99", trials=trials, requiredResponse=required,
                stepAmplitudeFactorNeeded=None if any(f is None for f in factors) else max(factors),
                responseSufficient=all(t["observedResponse"] > required for t in trials))


def read_trials(payload):
    if payload.keys() != {"training", "validation", "mvTolerance", "pvTolerance"}:
        raise ValueError("fit_mapping")
    tolerances = [payload["mvTolerance"], payload["pvTolerance"]]
    if any(type(value) not in (float, int) or not 1e-100 <= value <= 1e100 for value in tolerances):
        raise ValueError("fit_tolerance")
    training = read_step(payload["training"], *tolerances)
    validation = read_step(payload["validation"], *tolerances)
    if not (training.last_time < validation.first_time or validation.last_time < training.first_time):
        raise ValueError("fit_independence")
    if not 0.5 <= abs(validation.amplitude / training.amplitude) <= 2:
        raise ValueError("fit_amplitude")
    return training, validation


def identify(payload):
    training, validation = read_trials(payload)
    gain, tau, delay, tau_low, tau_high, delay_high = estimate(training)
    warnings = []
    if tau <= 1.02 * tau_low or tau >= 0.98 * tau_high or delay >= 0.98 * delay_high:
        warnings.append("parameter_bound")
    warnings.extend(delay_warnings(delay, training))
    if min(training.times[-1], validation.times[-1]) - delay < 4 * tau:
        warnings.append("short_horizon")
    training_diagnostics = diagnostics(training, gain, basis(training.times, tau, delay))
    errors = conditional_errors(training, gain, tau, delay, training_diagnostics, warnings)
    import delay_profile                                                    # F36b/F36c : incertitude du retard par vraisemblance de profil (import tardif : delay_profile importe fopdt et sopdt)
    interval = delay_interval(delay, training)
    try:
        profile = delay_profile.interval("FOPDT", training, gain, tau, None, delay)
    except (ValueError, FloatingPointError, np.linalg.LinAlgError):
        profile = None
    return dict(algorithmVersion=VERSION, gain=gain, tauSeconds=tau, delaySeconds=delay,
                delayIntervalSeconds=interval, delayProfileIntervalSeconds=None if profile is None else [profile["low"], profile["high"]],
                delayUncertaintyHalfWidthSeconds=delay_profile.half_width(profile, interval),
                tauLowerSeconds=tau_low, tauUpperSeconds=tau_high, delayUpperSeconds=delay_high,
                warnings=warnings, standardErrors=errors, training=training_diagnostics,
                validation=diagnostics(validation, gain, basis(validation.times, tau, delay)))
