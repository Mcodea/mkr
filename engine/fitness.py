"""Aptitude à la régulation ESTIMÉE automatiquement, distincte de la qualité d'identification (protocole `docs/science/lot4/protocole-aptitude-estimee-F9.md`, figé avant ce code).

Qualité d'identification : l'erreur de prédiction relative sur l'essai de validation indépendant, comparée au bruit (porte historique). Aptitude à la régulation : un réglage robuste
existe-t-il quand la variation du procédé est celle que l'erreur MESURÉE implique ? La variation n'est ni saisie ni fixée : elle est estimée par ε = RMSE de validation / amplitude de la
réponse ; la limite haute émerge de la faisabilité d'un réglage robuste (stabilité exacte et Ms échantillonné ≤ limite sur tous les coins de la boîte)."""
import recommend
from validation_gate import significantly_better

VERSION = "1.3.0"          # 1.3.0 (F36b/F36c) : incertitude du retard par vraisemblance de profil transmise au réglage (FOPDT/SOPDT) ; refus `delay_uncertainty_unavailable` si elle n'a pu être calculée ; 1.2.1 (F19, erratum) : l'IPDT sans erreurs-types n'est jamais réglé avec la variation estimée ; 1.2.0 (F12 adoptée) : `estimate_compatible` (variation estimée aussi pour les familles compatibles) ;  1.1.0 (F9b) : variation entre essais indépendants ; 1.0.0 : variation = erreur de validation seule
MODEL_ERROR_REASONS = {"validation_rmse", "validation_residuals"}
MAXIMUM_VARIATION = 0.5          # domaine du réglage guidé (`recommend`: 0 < variation <= 50 %)
MINIMUM_VARIATION = 0.001        # plancher numérique (le réglage exige une variation > 0)
ORDER = ("Integrateur", "FOPDT", "IntegrateurInertie", "SOPDT")


def relative_error(report):
    """ε = RMSE de validation / max |observé - ligne de base| ; None si l'amplitude est nulle."""
    validation = report["validation"]
    response = max(abs(point["observed"] - validation["baseline"]) for point in validation["points"])
    return None if not response > 0 else float(validation["rmse"]) / response


def sign_inconsistent(report, swapped):
    """Vrai si le gain ajusté change de signe entre les deux essais indépendants (le modèle n'est alors pas cohérent entre points de fonctionnement : aucune variation relative ne le décrit)."""
    a, b = report.get("gain"), swapped.get("gain")
    if a is None or b is None:
        return False
    return float(a) * float(b) < 0


def inter_trial_variation(report, swapped):
    """Variation relative ENTRE les deux essais indépendants (protocole F9b) : paramètres ajustés sur l'essai d'identification (`report`) et séparément sur celui de validation (`swapped`,
    essais échangés) ; max des écarts relatifs symétriques du gain et de la constante de temps (lorsque la famille en a une). Le retard n'entre pas (écart relatif instable à retard faible)."""
    values = []
    if sign_inconsistent(report, swapped):
        return None
    for key in ("gain", "tauSeconds"):
        if key in report and key in swapped and report[key] is not None and swapped[key] is not None:
            a, b = abs(float(report[key])), abs(float(swapped[key]))
            if a + b > 0:
                values.append(abs(a - b) / ((a + b) / 2))
    return max(values) if values else None


def guided_payload(family, report, sample, variation, objective="balanced", propagate_second=False):
    """Entrée du réglage guidé telle que l'application la construit (incertitude de profil pour l'intégrateur, erreurs-types de l'estimation sinon)."""
    errors = report.get("standardErrors")
    if family == "Integrateur" and report.get("uncertainty"):
        errors = report["uncertainty"]["equivalentStandardErrors"]
    floats = ({k: float(errors.get(k, 0.0)) for k in ("gain", "delaySeconds")} | dict(tauSeconds=0.0) if family == "Integrateur" else {k: float(errors[k]) for k in ("gain", "tauSeconds", "delaySeconds")}) if errors else None        # les trois erreurs-types attendues par le réglage (celle du second pôle, publiée par SOPDT, est ignorée comme dans l'application)
    if family == "SOPDT" and floats is not None and propagate_second and errors.get("secondTauSeconds") is not None:
        floats["secondTauSeconds"] = float(errors["secondTauSeconds"])                                    # F13 : incertitude du second pôle propagée (bras D1)
    if family == "Integrateur" and floats is not None:
        floats = dict(gain=floats.get("gain", 0.0), tauSeconds=0, delaySeconds=floats.get("delaySeconds", 0.0))
    payload = dict(family=family, gain=float(report["gain"]), tauSeconds=None if family == "Integrateur" else float(report["tauSeconds"]),
                   delaySeconds=float(report["delayIntervalSeconds"][1]), secondTauSeconds=float(report["secondTauSeconds"]) if family == "SOPDT" else None,
                   sampleSeconds=sample, standardErrors=floats, objective=objective, derivativeFilterRatio=None,
                   processVariationPercent=None if variation is None else 100.0 * variation, optimise=False)
    if family in ("FOPDT", "SOPDT") and report.get("delayUncertaintyHalfWidthSeconds") is not None:
        payload["delayUncertaintyHalfWidthSeconds"] = float(report["delayUncertaintyHalfWidthSeconds"])         # F36b/F36c : l'intervalle publié [retard, retard + début] ne couvre pas l'incertitude du retard ajusté
    if family == "Integrateur" and report.get("structure"):
        payload["structure"] = report["structure"]                          # F20 (D1) : jugement sur l'ensemble de modèles de l'intégrateur
    return payload


def assess(family, report, rejection, sample, objective="balanced", swapped=None, estimate_compatible=False):
    """État d'une famille : `compatible` (aucun motif de rejet), `insufficient_data` (avertissement d'estimation bloquant : pas d'erreur de modèle, un manque de données),
    `fit_for_control` (erreur de modèle mesurée, mais un réglage robuste existe pour la variation estimée), `unfit` (erreur trop grande ou aucun réglage robuste)."""
    if family in ("FOPDT", "SOPDT") and "delayUncertaintyHalfWidthSeconds" in report and report["delayUncertaintyHalfWidthSeconds"] is None:
        # F36b/F36c : l'incertitude du retard (vraisemblance de profil) n'a pu être calculée : absence de preuve, jamais un réglage présenté comme robuste. (Les études enregistrées avant F36 n'ont pas la clé : comportement antérieur.)
        return dict(state="insufficient_data", relativeError=relative_error(report), estimatedVariation=None, reason="delay_uncertainty_unavailable")
    if family == "IntegrateurInertie" and not report.get("standardErrors"):
        # F19 (erratum) : la politique W8-IPDT (adoptée, 0/409 inaptes) refuse tout réglage de l'IPDT SANS incertitude quantifiée des paramètres ; la variation estimée (E3/F9b) mesure l'erreur de
        # validation, pas l'incertitude d'un retard et d'une constante mal identifiés : substituée aux erreurs-types absentes, elle a produit 21/21 réglages inaptes (F19). Jamais substituée ici.
        if not rejection:
            return dict(state="compatible", relativeError=relative_error(report), estimatedVariation=None, reason=None)
        return dict(state="insufficient_data", relativeError=relative_error(report), estimatedVariation=None, reason="ipdt_requires_parameter_uncertainty")
    if not rejection and not estimate_compatible:
        return dict(state="compatible", relativeError=relative_error(report), estimatedVariation=None, reason=None)
    if not rejection:                                        # F12 : la variation estimée s'applique aussi à une famille compatible ; `compatible` est conservé si un réglage robuste existe
        epsilon = relative_error(report)
        if epsilon is None or not swapped:
            return dict(state="compatible", relativeError=epsilon, estimatedVariation=None, reason=None, estimationFailure="no_validation_response" if epsilon is None else "no_swapped_fit")   # variation non estimable : jamais présentée comme robuste (estimationFailure explicite)
        if sign_inconsistent(report, swapped):
            return dict(state="unfit", relativeError=epsilon, estimatedVariation=None, reason="gain_sign_inconsistent_between_trials")
        between = inter_trial_variation(report, swapped)
        variation = max(epsilon if between is None else max(epsilon, between), MINIMUM_VARIATION)
        if variation > MAXIMUM_VARIATION:
            return dict(state="unfit", relativeError=epsilon, estimatedVariation=variation, reason="model_error_too_large")
        try:
            plan = recommend.calculate(guided_payload(family, report, sample, variation, objective))
        except (ValueError, KeyError, TypeError):
            return dict(state="unfit", relativeError=epsilon, estimatedVariation=variation, reason="tuning_unavailable")
        if plan.get("decision") == "recommended":
            return dict(state="compatible", relativeError=epsilon, estimatedVariation=variation, reason=None)
        return dict(state="unfit", relativeError=epsilon, estimatedVariation=variation, reason="no_robust_tuning:" + ",".join(plan.get("reasons") or []))
    if not set(rejection) <= MODEL_ERROR_REASONS:
        return dict(state="insufficient_data", relativeError=relative_error(report), estimatedVariation=None, reason="blocking_estimation_warning:" + ",".join(sorted(set(rejection) - MODEL_ERROR_REASONS)))
    epsilon = relative_error(report)
    if epsilon is None:
        return dict(state="insufficient_data", relativeError=None, estimatedVariation=None, reason="no_validation_response")
    if swapped and sign_inconsistent(report, swapped):
        return dict(state="unfit", relativeError=epsilon, estimatedVariation=None, reason="gain_sign_inconsistent_between_trials")
    if swapped is not None:                                 # F9b : le gain et la constante de temps ajustés séparément sur chaque essai bornent la variation entre points de fonctionnement
        between = inter_trial_variation(report, swapped) if swapped else None
        if between is None:
            return dict(state="insufficient_data", relativeError=epsilon, estimatedVariation=None, reason="inter_trial_variation_unavailable")
        epsilon_total = max(epsilon, between)
    else:
        epsilon_total = epsilon
    if epsilon_total > MAXIMUM_VARIATION:
        return dict(state="unfit", relativeError=epsilon, estimatedVariation=epsilon_total, reason="model_error_too_large")
    variation = max(epsilon_total, MINIMUM_VARIATION)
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
