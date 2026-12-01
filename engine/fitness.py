"""Aptitude à la régulation ESTIMÉE automatiquement, distincte de la qualité d'identification (protocole `docs/science/lot4/protocole-aptitude-estimee-F9.md`, figé avant ce code).

Qualité d'identification : l'erreur de prédiction relative sur l'essai de validation indépendant, comparée au bruit (porte historique). Aptitude à la régulation : un réglage robuste
existe-t-il quand la variation du procédé est celle que l'erreur MESURÉE implique ? La variation n'est ni saisie ni fixée : elle est estimée par ε = RMSE de validation / amplitude de la
réponse ; la limite haute émerge de la faisabilité d'un réglage robuste (stabilité exacte et Ms échantillonné ≤ limite sur tous les coins de la boîte)."""
import recommend
from validation_gate import significantly_better

VERSION = "1.0.0"
MODEL_ERROR_REASONS = {"validation_rmse", "validation_residuals"}
MAXIMUM_VARIATION = 0.5          # domaine du réglage guidé (`recommend`: 0 < variation <= 50 %)
MINIMUM_VARIATION = 0.001        # plancher numérique (le réglage exige une variation > 0)
ORDER = ("Integrateur", "FOPDT", "IntegrateurInertie", "SOPDT")


def relative_error(report):
    """ε = RMSE de validation / max |observé - ligne de base| ; None si l'amplitude est nulle."""
    validation = report["validation"]
    response = max(abs(point["observed"] - validation["baseline"]) for point in validation["points"])
    return None if not response > 0 else float(validation["rmse"]) / response


def guided_payload(family, report, sample, variation, objective="balanced"):
    """Entrée du réglage guidé telle que l'application la construit (incertitude de profil pour l'intégrateur, erreurs-types de l'estimation sinon)."""
    errors = report.get("standardErrors")
    if family == "Integrateur" and report.get("uncertainty"):
        errors = report["uncertainty"]["equivalentStandardErrors"]
    floats = {k: float(errors[k]) for k in ("gain", "tauSeconds", "delaySeconds")} if errors else None        # les trois erreurs-types attendues par le réglage (celle du second pôle, publiée par SOPDT, est ignorée comme dans l'application)
    if family == "Integrateur" and floats is not None:
        floats = dict(gain=floats.get("gain", 0.0), tauSeconds=0, delaySeconds=floats.get("delaySeconds", 0.0))
    return dict(family=family, gain=float(report["gain"]), tauSeconds=None if family == "Integrateur" else float(report["tauSeconds"]),
                delaySeconds=float(report["delayIntervalSeconds"][1]), secondTauSeconds=float(report["secondTauSeconds"]) if family == "SOPDT" else None,
                sampleSeconds=sample, standardErrors=floats, objective=objective, derivativeFilterRatio=None,
                processVariationPercent=None if variation is None else 100.0 * variation, optimise=False)


def assess(family, report, rejection, sample, objective="balanced"):
    """État d'une famille : `compatible` (aucun motif de rejet), `insufficient_data` (avertissement d'estimation bloquant : pas d'erreur de modèle, un manque de données),
    `fit_for_control` (erreur de modèle mesurée, mais un réglage robuste existe pour la variation estimée), `unfit` (erreur trop grande ou aucun réglage robuste)."""
    if not rejection:
        return dict(state="compatible", relativeError=relative_error(report), estimatedVariation=None, reason=None)
    if not set(rejection) <= MODEL_ERROR_REASONS:
        return dict(state="insufficient_data", relativeError=relative_error(report), estimatedVariation=None, reason="blocking_estimation_warning:" + ",".join(sorted(set(rejection) - MODEL_ERROR_REASONS)))
    epsilon = relative_error(report)
    if epsilon is None:
        return dict(state="insufficient_data", relativeError=None, estimatedVariation=None, reason="no_validation_response")
    if epsilon > MAXIMUM_VARIATION:
        return dict(state="unfit", relativeError=epsilon, estimatedVariation=epsilon, reason="model_error_too_large")
    variation = max(epsilon, MINIMUM_VARIATION)
    try:
        plan = recommend.calculate(guided_payload(family, report, sample, variation, objective))
    except (ValueError, KeyError, TypeError):
        return dict(state="unfit", relativeError=epsilon, estimatedVariation=variation, reason="tuning_unavailable")
    if plan.get("decision") == "recommended":
        return dict(state="fit_for_control", relativeError=epsilon, estimatedVariation=variation, reason=None)
    return dict(state="unfit", relativeError=epsilon, estimatedVariation=variation, reason="no_robust_tuning:" + ",".join(plan.get("reasons") or []))


def select(families, reports, assessments):
    """Famille retenue parmi les `compatible` ou `fit_for_control` : la plus simple, sauf amélioration significative d'un ordre supérieur (test F inchangé). None si aucune."""
    usable = [f for f in ORDER if f in families and assessments.get(f, {}).get("state") in ("compatible", "fit_for_control")]
    if not usable:
        return None
    selected = usable[0]
    for challenger in usable[1:]:
        if significantly_better(reports[selected], reports[challenger])[0]:
            selected = challenger
    return selected
