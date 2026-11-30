"""Preuve statistique qu'une réponse d'échelon se comporte comme un intégrateur (pente finale encore non nulle et compatible avec la pente précédente).
Candidate R1 du protocole `docs/science/lot4/protocole-regle-queue-integrateur.md` (figé avant ce code) : deux moitiés du segment postérieur au retard, pentes MCO,
erreur-type robuste à l'hétéroscédasticité et à l'autocorrélation (Newey & West 1987, noyau de Bartlett, fenêtre ⌊4 (n/100)^(2/9)⌋ d'après Newey & West 1994),
quantile de Student bilatéral à 99 %. Sortie à trois états : admissible / incompatible (incompatibilité démontrée) / insufficient_data (absence de preuve)."""
import math

import numpy as np
from scipy import stats

VERSION = "1.0.0"
CONFIDENCE = 0.99
MINIMUM_SAMPLES = 40


def slope(times, values, robust=True):
    """Pente MCO et son erreur-type (HAC de Newey-West si `robust`, classique sinon)."""
    n = len(times)
    x = times - times.mean()
    sxx = float(np.sum(x * x))
    s = float(np.sum(x * (values - values.mean())) / sxx)
    residual = values - values.mean() - s * x
    if not robust:
        return s, math.sqrt(float(np.sum(residual ** 2)) / (n - 2) / sxx)
    score = x * residual                               # contributions de la pente : sum(score) = 0 aux moindres carrés
    m = max(1, int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0))))
    long_run = float(np.sum(score * score))
    for lag in range(1, m + 1):
        long_run += 2 * (1 - lag / (m + 1.0)) * float(np.sum(score[lag:] * score[:-lag]))
    return s, math.sqrt(max(long_run, 0.0)) / sxx


def integrating_evidence(times, observations, delay, expected_sign, robust=True, rule="equal_slopes"):
    """rule : `equal_slopes` (R1, protocole v1) ou `no_slowdown` (R3, protocole v2 : un intégrateur avec inertie accélère, seul un ralentissement démontré est incompatible).
    times : secondes depuis l'échelon ; delay : retard estimé ; expected_sign : signe de gain × amplitude."""
    keep = times > delay
    t, y = np.asarray(times)[keep], np.asarray(observations)[keep]
    if len(t) < MINIMUM_SAMPLES:
        return dict(algorithmVersion=VERSION, state="insufficient_data", reason="too_few_samples", samples=int(len(t)))
    half = len(t) // 2
    (s1, e1), (s2, e2) = slope(t[:half], y[:half], robust), slope(t[half:], y[half:], robust)
    q1, q2 = stats.t.ppf(0.5 + CONFIDENCE / 2, half - 2), stats.t.ppf(0.5 + CONFIDENCE / 2, len(t) - half - 2)
    s1, s2 = s1 * expected_sign, s2 * expected_sign       # pentes orientées dans le sens attendu de la réponse
    floor = 1e-9 * float(np.ptp(y)) / float(t[-1] - t[0])         # garde numérique (données sans bruit : SE = 0), sans effet statistique : 1e-9 de la pente moyenne
    moving = s2 >= q2 * e2 and s2 > floor
    same = abs(s1 - s2) <= math.sqrt((q1 * e1) ** 2 + (q2 * e2) ** 2)
    slowed = s1 - q1 * e1 > 0 and s2 + q2 * e2 < s1 - q1 * e1                 # première pente significative et intervalle de la seconde entièrement en dessous : ralentissement démontré
    opposite = s2 <= -q2 * e2
    if moving and (same if rule == "equal_slopes" else not slowed):
        state, reason = "admissible", "slope_still_significant_and_constant" if rule == "equal_slopes" else "slope_still_significant_without_slowdown"
    elif opposite or slowed:
        state, reason = "incompatible", "slope_reversed" if opposite else "slope_slows_down"
    else:
        state, reason = "insufficient_data", "final_slope_not_distinguishable"
    return dict(algorithmVersion=VERSION, rule=rule, state=state, reason=reason, samples=int(len(t)), slopeFirstHalf=s1 * expected_sign, slopeSecondHalf=s2 * expected_sign,
                standardErrorFirstHalf=e1, standardErrorSecondHalf=e2, robust=robust)
