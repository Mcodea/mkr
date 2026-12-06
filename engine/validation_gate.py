"""Single acceptance rule for an identified model on its independent validation trial.

Used by the FOPDT/SOPDT comparison and by `assess_model` for every family, so that no
tuning can start from a model whose holdout prediction fails the declared criteria.
"""
import math

from scipy.stats import f as fisher

from fopdt import is_round_off, residual_lag_bound

VERSION = "1.3.0"   # 1.3.0 (F31/F32) : profil de bruit corrigé du biais de petit échantillon par défaut (NOISE_AUTOCORRELATION = "marriott_pope") ; 1.2.0 : variance de Bartlett par défaut (F28)
# Default acceptance criteria are derived from the measured pre-step noise only (never from a fit),
# so that thresholds are fixed before the model is seen.
NOISE_MULTIPLE = 2.0          # RMSE of a correct model on white noise is close to sigma.
SIGNIFICANCE = 0.99           # Holdout F-test level for preferring the second-order model.
# Estimation warnings that make the parameters unusable for tuning.
BLOCKING_WARNINGS = {
    "parameter_bound", "short_horizon", "fast_pole_resolution", "ill_conditioned",
    "integrator_validation_tail",
}


def read_criteria(payload):
    limits = ("maximumRmse", "maximumResidualLagOne")
    for key in limits:
        value = payload.get(key)
        if type(value) not in (float, int) or not 0 < value <= 1e100:
            raise ValueError("fit_comparison_limits")
    if payload["maximumResidualLagOne"] > 1:
        raise ValueError("fit_comparison_limits")
    return {key: payload[key] for key in limits}


def noise_profile(trials):
    """Corrélation de rang un du bruit mesuré sur les deux paliers d'avant l'échelon (protocole W9) : {lagOne, samples} ; None si le palier est trop court (< 40 points au total)."""
    from fopdt import read_trials
    training, validation = read_trials(trials)
    n = training.baseline_samples + validation.baseline_samples
    square = training.baseline_square_sum + validation.baseline_square_sum
    if n < NOISE_MINIMUM_SAMPLES or square <= 0:
        return None
    raw = float((training.baseline_lag_sum + validation.baseline_lag_sum) / square)
    return dict(lagOne=corrected_autocorrelation(raw, n), samples=int(n))


def corrected_autocorrelation(raw, samples):
    """F31/F32 (K1, protocoles `protocole-correction-biais-profil-bruit-F31.md` et `protocole-non-regression-profil-bruit-F32.md`, adopté en 1.3.0) : correction du biais de l'autocorrélation de rang 1 mesurée par palier (moyenne retranchée).
    Pour une série AR(1) de n points, E[r1] ~ rho - (1 + 3 rho)/n (Kendall 1954 ; Marriott & Pope 1954 ; Box, Jenkins, Reinsel §2.1.6) ; inversion : rho = (r1 + 1/n_p)/(1 - 3/n_p),
    n_p = points moyens par palier (deux paliers d'avant l'échelon : samples / 2). "raw" (historique, reproduction des études antérieures) renvoie l'estimateur inchangé ; "marriott_pope" est le défaut."""
    if NOISE_AUTOCORRELATION != "marriott_pope":
        return raw
    plateau = samples / 2.0
    if plateau <= 3.0:
        return raw
    return float(min(max((raw + 1.0 / plateau) / (1.0 - 3.0 / plateau), -0.999), 0.999))


NOISE_MINIMUM_SAMPLES = 40
# F31/F32 (adopté en 1.3.0) : "marriott_pope" = K1, estimateur corrigé du biais de petit échantillon ; "raw" = estimateur historique (legacy_policies).
NOISE_AUTOCORRELATION = "marriott_pope"
# W9b (protocole `protocole-bruit-colore-W9b.md`, G1 adopté) : la porte compare la corrélation des résidus à celle du bruit mesuré sur les paliers (>= 40 points). False = critère historique (reproduction des études antérieures).
NOISE_AWARE_RESIDUALS = True
Z_ONE_SIDED_99 = 2.3263478740408408
# F27/F28 (protocoles `protocole-porte-residus-bruit-colore-F27.md`, `protocole-integration-porte-bartlett-F28.md`) : variance de atanh(r1) du test de corrélation des résidus.
# "bartlett" (adopté) : sous un bruit AR(1) de coefficient rho, Var(r1) ~ (1 - rho^2)/n (Bartlett 1946 ; Box, Jenkins, Reinsel §2.1.6), donc Var(atanh r1) ~ 1/(n (1 - rho^2)) ; égale la variance de Fisher à rho = 0.
# "fisher" : variance 1/(n - 3), valable pour des observations indépendantes (version 1.1.0, reproduction des études antérieures).
RESIDUAL_VARIANCE = "bartlett"


def automatic_noise(trials):
    """Profil de bruit utilisé par défaut par la porte ; None si le critère historique est demandé ou si le palier est trop court."""
    if not NOISE_AWARE_RESIDUALS:
        return None
    try:
        return noise_profile(trials)
    except (ValueError, KeyError, TypeError):
        return None


def residuals_exceed_noise(lag, samples, noise):
    """True si la corrélation des résidus dépasse SIGNIFICATIVEMENT (unilatéral 99 %, transformation de Fisher) celle du bruit mesuré sur le palier."""
    rho = min(max(noise["lagOne"], -0.999), 0.999)
    r = min(max(lag, -0.999), 0.999)
    if samples <= 3 or noise["samples"] <= 3:
        return True
    variance = 1.0 / (samples - 3) + 1.0 / (noise["samples"] - 3)
    if RESIDUAL_VARIANCE == "bartlett":
        variance /= 1.0 - rho * rho
    return math.atanh(r) - math.atanh(rho) > Z_ONE_SIDED_99 * math.sqrt(variance)


def declared_tolerance(report, variation):
    """Erreur de prédiction compatible avec une variation déclarée du procédé (fraction) : variation x amplitude de la réponse de validation (protocole F5) ; None sans déclaration."""
    if variation is None:
        return None
    validation = report["validation"]
    return float(variation) * max(abs(point["observed"] - validation["baseline"]) for point in validation["points"])


def reasons(report, criteria, noise=None, variation=None):
    validation = report["validation"]
    rmse = validation["rmse"]
    lag = validation["residualLagOne"]
    found = []
    tolerance = declared_tolerance(report, variation)
    if not math.isfinite(rmse) or rmse > max(criteria["maximumRmse"], tolerance or 0.0):
        found.append("validation_rmse")
    # Residual correlation at floating-point precision is uninterpretable.
    scale = max(abs(point["observed"]) for point in validation["points"])
    declared_ok = tolerance is not None and math.isfinite(rmse) and rmse <= tolerance        # erreur de structure de l'ordre de la variation déclarée : couverte par les coins du réglage
    if not is_round_off(rmse, scale) and not declared_ok and (lag is None or abs(lag) > criteria["maximumResidualLagOne"]):
        # W9 (candidat G1, protocole `protocole-bruit-colore-W9.md`) : avec un palier d'au moins 40 points, seule une corrélation des résidus SUPÉRIEURE à celle du bruit mesuré est une erreur de structure
        if noise is None or lag is None or lag < -criteria["maximumResidualLagOne"] or residuals_exceed_noise(lag, validation["samples"], noise):
            found.append("validation_residuals")
    found.extend(w for w in report["warnings"] if w in BLOCKING_WARNINGS)
    return found


def assessment(report, criteria, noise=None):
    found = reasons(report, criteria, noise)
    return dict(algorithmVersion=VERSION, accepted=not found, reasons=found, criteria=criteria)


FAMILIES = ("FOPDT", "SOPDT", "Integrateur", "IntegrateurInertie", "BroidaFOPDT")


def assess(payload):
    if not isinstance(payload, dict) or payload.keys() != {"family", "trials", "maximumRmse", "maximumResidualLagOne"}:
        raise ValueError("fit_comparison_mapping")
    if payload["family"] not in FAMILIES or not isinstance(payload["trials"], dict):
        raise ValueError("fit_mapping")
    criteria = read_criteria(payload)
    if payload["family"] == "FOPDT":
        from fopdt import identify
    elif payload["family"] == "SOPDT":
        from sopdt import identify
    elif payload["family"] == "Integrateur":
        from integrator import identify
    elif payload["family"] == "IntegrateurInertie":
        from ipdt import identify
    else:
        from broida import identify
    report = identify(payload["trials"])
    return dict(report=report, assessment=assessment(report, criteria, automatic_noise(payload["trials"])))


def suggest(payload):
    """Proposes criteria from the noise measured on both pre-step plateaus and the declared PV tolerance."""
    from fopdt import read_trials
    training, validation = read_trials(payload)
    sigma = math.sqrt((training.baseline_noise ** 2 + validation.baseline_noise ** 2) / 2)
    tolerance = payload["pvTolerance"]
    maximum_rmse = max(NOISE_MULTIPLE * sigma, tolerance / 2)
    return dict(algorithmVersion=VERSION, baselineNoise=sigma, maximumRmse=maximum_rmse,
                maximumResidualLagOne=residual_lag_bound(len(validation.times)),
                lagBasis="ljung_white_residuals_99",
                basis="noise" if NOISE_MULTIPLE * sigma >= tolerance / 2 else "pv_tolerance",
                noiseMultiple=NOISE_MULTIPLE, trainingNoise=training.baseline_noise,
                validationNoise=validation.baseline_noise)


def significantly_better(first, second):
    """Holdout F-test: does the second model reduce the validation mean square error significantly?

    Both models predict the same validation samples. Under equal adequacy the MSE ratio follows
    approximately F(n, n). Round-off level errors are uninterpretable and never decide.
    """
    a, b = first["validation"], second["validation"]
    scale = max(abs(point["observed"]) for point in a["points"])
    if is_round_off(a["rmse"], scale) or b["rmse"] <= 0:
        return False, None
    ratio = (a["rmse"] / b["rmse"]) ** 2
    critical = float(fisher.ppf(SIGNIFICANCE, a["samples"], b["samples"]))
    return ratio > critical, dict(mseRatio=ratio, critical=critical, level=SIGNIFICANCE)
