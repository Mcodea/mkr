"""RÈGLE v1 RETIRÉE de l'application (2026-11-29, resultats-orientation-identification.md) : « autorégulant » = pente non significative déclarait à tort « autorégulant » dans 25 % des cas dangereux
(92 % au SNR 2). Remplacée par engine/trial_orientation.py (preuve positive d'établissement). Conservée uniquement pour la reproductibilité de l'étude.

Classification de la réponse indicielle : autorégulant / intégrateur / indéterminé (protocole docs/science/lot4/protocole-classification-reponse.md, figé avant ce code).

AIDE à la décision, pas une sélection : l'utilisateur garde le choix de la famille. Règle sans seuil nouveau (un seul niveau de confiance, 99 %) : sur la seconde moitié des échantillons
après l'échelon, pentes s1 (3e quart) et s2 (dernier quart) par moindres carrés ordinaires (Draper & Smith, Applied Regression Analysis, 3e éd., 1998) avec leur erreur type ;
  autorégulant : |s2| <= t SE2 (le dernier quart est plat) ;
  intégrateur  : s1 et s2 significatives, de même signe, et |s1 - s2| <= t sqrt(SE1^2 + SE2^2) (pente constante : un procédé autorégulant non établi a une pente qui décroît) ;
  indéterminé  : sinon (essai trop court, bruit trop fort, dynamique lente) — l'aide demande de prolonger l'essai."""
import math

import numpy as np
from scipy import stats

import fopdt

VERSION = "1.0.0"
CONFIDENCE = 0.99
MIN_SAMPLES_PER_QUARTER = 8


def _slope(t, y):
    """Pente OLS et son erreur type (bruit indépendant)."""
    n = len(t)
    tm, ym = float(np.mean(t)), float(np.mean(y))
    sxx = float(np.sum((t - tm) ** 2))
    slope = float(np.sum((t - tm) * (y - ym)) / sxx)
    residual = y - (ym + slope * (t - tm))
    se = math.sqrt(float(np.sum(residual ** 2)) / (n - 2) / sxx)
    return slope, se


def classify(payload):
    """Opération IPC `classify_response` : {trial: source (mêmes champs que identify_fopdt), mvTolerance}."""
    if not isinstance(payload, dict) or payload.keys() != {"trial", "mvTolerance"}:
        raise ValueError("fit_mapping")
    mv = payload["mvTolerance"]
    if type(mv) not in (float, int) or not 1e-100 <= mv <= 1e100:
        raise ValueError("fit_tolerance")
    dates, times, inputs, outputs, i, delta = fopdt._locate_step(payload["trial"], mv)
    t = np.array([(d - dates[i]).total_seconds() for d in dates[i:]])
    y = np.asarray(outputs[i:], dtype=float)
    n = len(y)
    half = n // 2
    quarter = (n - half) // 2
    if quarter < MIN_SAMPLES_PER_QUARTER:
        return dict(algorithmVersion=VERSION, category="undetermined", reason="too_few_samples", slopes=None, standardErrors=None, samplesPerQuarter=quarter, confidence=CONFIDENCE)
    q1 = slice(half, half + quarter)
    q2 = slice(n - quarter, n)
    s1, se1 = _slope(t[q1], y[q1])
    s2, se2 = _slope(t[q2], y[q2])
    crit = float(stats.t.ppf(1 - (1 - CONFIDENCE) / 2, quarter - 2))
    base = dict(algorithmVersion=VERSION, slopes=[s1, s2], standardErrors=[se1, se2], samplesPerQuarter=quarter, confidence=CONFIDENCE, criticalValue=crit)
    if abs(s2) <= crit * se2:
        return dict(base, category="self_regulating", reason="flat_tail")
    significant = abs(s1) > crit * se1 and abs(s2) > crit * se2 and s1 * s2 > 0
    if significant and abs(s1 - s2) <= crit * math.hypot(se1, se2):
        return dict(base, category="integrating", reason="constant_slope")
    return dict(base, category="undetermined", reason="slope_not_constant_or_not_settled")
