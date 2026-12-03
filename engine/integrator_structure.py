"""Incertitude de STRUCTURE d'un intégrateur identifié (étude F20, protocole `docs/science/lot4/protocole-integrateurs-structure-F20.md` + addendum 1, D1 retenu).

Un intégrateur pur identifié sur un essai court n'est pas distinguable d'un intégrateur avec constante de temps (IPDT) dont la rampe asymptotique n'est pas encore atteinte :
l'incertitude de PARAMÈTRES (profil de l'intégrateur) ne mesure pas cette erreur de structure (F17-F19 : 1,2 % de réglages inaptes). Principe de robustesse retenu : juger le réglage sur
l'ENSEMBLE des modèles compatibles avec les données (Skogestad & Postlethwaite 2005, §7 ; Morari & Zafiriou 1989). L'ensemble publié ici est la région de profil à 99 % de l'IPDT
(`ipdt.profile_region`, rapport de vraisemblance sur (τ, θ)), avec le meilleur ajustement IPDT ; `recommend` en forme les sommets."""
import numpy as np

import fopdt
import ipdt

BASIS = "ipdt_profile_region_99"


def structure(payload):
    """Dictionnaire publié (voir ci-dessous) ou None si l'ajustement IPDT ou sa région de profil est impossible (jamais d'exception : champ auxiliaire)."""
    try:
        report = ipdt.identify(payload)
        training = fopdt.read_trials(payload)[0]
        lag = report["training"]["residualLagOne"]
        region = ipdt.profile_region(training, 0.99, fopdt.autocorrelation_inflation(lag)) if lag is not None else None
    except (ValueError, ArithmeticError, np.linalg.LinAlgError, IndexError, KeyError, TypeError):
        return None
    if region is None:
        return None
    values = (report["gain"], report["tauSeconds"], report["delayIntervalSeconds"][1], region["gainStandardError"], *region["tauIntervalSeconds"], *region["delayIntervalSeconds"])
    if not all(np.isfinite(v) for v in values) or report["gain"] == 0:
        return None
    return dict(basis=BASIS, gain=float(report["gain"]), tauSeconds=float(report["tauSeconds"]), delaySeconds=float(report["delayIntervalSeconds"][1]),
                gainStandardError=float(region["gainStandardError"]), tauIntervalSeconds=[float(v) for v in region["tauIntervalSeconds"]],
                delayIntervalSeconds=[float(v) for v in region["delayIntervalSeconds"]])
