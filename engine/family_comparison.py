"""Comparaison automatique de familles de modèles PLAUSIBLES sur le même essai de validation indépendant (protocole docs/science/lot4/protocole-comparaison-familles.md, figé avant ce code).

Généralise la règle de `model_comparison.compare` (« ordre le plus bas acceptable, sauf amélioration significative sur l'essai de validation ») à Intégrateur / FOPDT / SOPDT, sans
aucun seuil nouveau : porte de validation inchangée, test F de `validation_gate.significantly_better` inchangé. Aucune famille n'est imposée : la liste vient de l'orientation."""
import fitness
from validation_gate import automatic_noise, read_criteria, reasons, significantly_better

VERSION = "1.2.0"          # 1.2.0 : aptitude à la régulation estimée automatiquement (`fitness` 1.1.0, étude F9b adoptée) publiée À CÔTÉ de la sélection historique, qui reste inchangée ;
# 1.1.0 : état de preuve par famille et conclusion à trois états (compatible, incompatibilité démontrée, données insuffisantes) ; sélection inchangée
# Causes qui signifient « les données ne permettent pas de conclure » (et non « le modèle est mauvais ») : aucune n'est un seuil nouveau, elles reprennent les avertissements bloquants de la porte de validation.
INSUFFICIENT_CAUSES = {"parameter_bound", "short_horizon", "fast_pole_resolution", "ill_conditioned"}
ORDER = ("Integrateur", "FOPDT", "IntegrateurInertie", "SOPDT")           # nombre de paramètres croissant : 2, 3, 3, 4 (à nombre égal, FOPDT d'abord : on ne monte que sur amélioration significative)


def _fit(family):
    if family == "Integrateur":
        from integrator import identify
    elif family == "IntegrateurInertie":
        from ipdt import identify
    elif family == "FOPDT":
        from fopdt import identify
    else:
        from sopdt import identify
    return identify


def evidence(report, rejection, error_state=None):
    """État de preuve d'une famille : `adequate` (aucun motif de rejet), `incompatible` (inadéquation MESURÉE sur l'essai de validation indépendant), `insufficient_data`
    (rejet dû à l'absence de moyen de conclure : paramètre en borne, essai court, mauvaise résolution, corrélation résiduelle indéterminée, famille non applicable)."""
    if error_state is not None:
        return dict(state=error_state, causes=list(rejection))
    if not rejection:
        return dict(state="adequate", causes=[])
    lag = report["validation"]["residualLagOne"] if report else None
    measured = [c for c in rejection if c in ("validation_rmse", "integrator_validation_tail") or (c == "validation_residuals" and lag is not None)]
    return dict(state="incompatible" if measured else "insufficient_data", causes=list(rejection))


def compare(payload):
    limits = ("maximumRmse", "maximumResidualLagOne")
    if not isinstance(payload, dict) or not {"trials", "families", *limits} <= payload.keys() <= {"trials", "families", "noise", "variation", *limits}:
        raise ValueError("fit_comparison_mapping")
    # profil du bruit de palier (W9b adopté) : absent = calculé automatiquement sur les paliers des deux essais ; None = critère historique ; sinon {lagOne, samples}
    noise = payload["noise"] if "noise" in payload else automatic_noise(payload["trials"]) if isinstance(payload["trials"], dict) else None
    if noise is not None and not (isinstance(noise, dict) and noise.keys() == {"lagOne", "samples"}):
        raise ValueError("fit_comparison_mapping")
    variation = payload.get("variation")      # variation attendue du procédé (fraction, protocole F5) : tolérance d'adéquation dérivée de cette seule préférence ; absent = aucune
    if variation is not None and (type(variation) not in (float, int) or not 0 < variation <= 0.5):
        raise ValueError("fit_comparison_mapping")
    families = payload["families"]
    if (not isinstance(payload["trials"], dict) or not isinstance(families, list) or not 2 <= len(families) <= len(ORDER) or len(set(families)) != len(families) or
            any(f not in ORDER for f in families)):
        raise ValueError("fit_mapping")
    criteria = read_criteria(payload)
    families = [f for f in ORDER if f in families]
    candidates, reports = {}, {}
    for name in families:
        try:
            report = reports[name] = _fit(name)(payload["trials"])
        except ValueError as error:
            code = str(error)
            if not code.startswith(("fit_", "csv_")) or code in ("fit_mapping", "fit_time", "fit_data", "fit_tolerance", "fit_window", "fit_independence", "fit_amplitude", "fit_step", "fit_baseline", "fit_response"):
                raise                                # un défaut de DONNÉES est commun à toutes les familles : on ne le masque pas en « famille non applicable »
            candidates[name] = dict(validationRmse=None, validationResidualLagOne=None, samples=None, warnings=[], rejectionReasons=["not_applicable:" + code], fitVersion=None)
            candidates[name]["evidence"] = evidence(None, candidates[name]["rejectionReasons"], getattr(error, "state", "insufficient_data"))
            continue
        validation = report["validation"]
        candidates[name] = dict(validationRmse=validation["rmse"], validationResidualLagOne=validation["residualLagOne"], samples=validation["samples"],
                                warnings=report["warnings"], rejectionReasons=reasons(report, criteria, noise, variation), fitVersion=report["algorithmVersion"])
        candidates[name]["evidence"] = evidence(report, candidates[name]["rejectionReasons"])
    accepted = [name for name in families if not candidates[name]["rejectionReasons"]]
    tests = {}
    if not accepted:
        selected, decision = None, "insufficient_evidence"
    elif len(accepted) == 1:
        selected, decision = accepted[0], "single_acceptable"
    else:
        selected, decision = accepted[0], "lowest_parameter_count"
        for challenger in accepted[1:]:                                # on ne monte d'un cran que sur une amélioration SIGNIFICATIVE de l'essai de validation
            better, test = significantly_better(reports[selected], reports[challenger])
            tests[f"{selected}->{challenger}"] = test
            if better:
                selected, decision = challenger, "significantly_better_higher_order"
    if selected is not None:
        conclusion = "supported"
    elif any(c["evidence"]["state"] == "insufficient_data" for c in candidates.values()):
        conclusion = "insufficient_data"                      # au moins une famille n'a pas pu être jugée : on n'affirme pas qu'aucune ne convient
    else:
        conclusion = "all_incompatible"                       # toutes ont été jugées et sont démontrées inadéquates sur l'essai de validation
    fit = _fitness(payload["trials"], families, reports, candidates)
    chosen = fitness.select([f for f in families if f in reports], reports, fit) if fit else None
    fit_conclusion = "supported" if chosen else ("insufficient_data" if any(a["state"] == "insufficient_data" for a in fit.values()) or conclusion == "insufficient_data" else "no_fit_family")
    return dict(algorithmVersion=VERSION, conclusion=conclusion, selected=selected, decision=decision, families=families, candidates=candidates, criteria=criteria, holdoutTests=tests,
                report=reports.get(selected) if selected else None, fitness=fit, fitSelected=chosen, fitConclusion=fit_conclusion)


def _fitness(trials, families, reports, candidates):
    """Aptitude à la régulation par famille (qualité d'identification ≠ aptitude) : variation estimée = max(erreur de validation relative, variation entre les deux essais, ajustés séparément). Sans pas d'échantillonnage lisible : {}."""
    out = {}
    for name in families:
        report = reports.get(name)
        if report is None:
            continue
        times = [p["seconds"] for p in report["validation"]["points"][:3]]
        sample = times[1] - times[0] if len(times) > 1 and times[1] > times[0] else None
        if sample is None:
            return {}
        try:
            swapped = _fit(name)(dict(trials, training=trials["validation"], validation=trials["training"]))
        except ValueError:
            swapped = {}
        out[name] = fitness.assess(name, report, candidates[name]["rejectionReasons"], sample, swapped=swapped, estimate_compatible=True)
    return out
