"""Incertitude du retard estimée par la vraisemblance de profil (étude F36b/F36c : candidat K-B, protocoles `protocole-correction-incertitude-F36b.md` et `protocole-confirmation-F36b2-F36c.md`).

Le retard publié `delayIntervalSeconds = [retard, retard + instant de début]` n'est que l'incertitude de l'instant de début détecté ; il ne représente pas l'incertitude du retard ajusté (couverture du vrai retard
de 28 à 46 % pour le SOPDT, F36b-1/F36c). L'intervalle de profil [bas, haut] est l'ensemble des retards dont la somme des carrés des résidus, les autres paramètres étant ré-ajustés (gain par moindres carrés
linéaires, constantes de temps), reste sous SSEmin (1 + F(0,95; 1, n-p) · c / (n-p)), c = (1+rho)/(1-rho) (degrés de liberté effectifs d'un AR(1), rho = autocorrélation de rang 1 des résidus corrigée par
`validation_gate.corrected_autocorrelation`, bornée à [0 ; 0,95]) : Raue et al., Bioinformatics 25(15), 2009 ; Bretherton et al., J. Climate 12, 1999. Le seuil F à 95 % est la convention usuelle, pas un paramètre.
La demi-largeur publiée est celle qu'il faut autour du retard de réglage (borne haute de `delayIntervalSeconds`) pour contenir [bas, haut + instant de début]."""
import math

import numpy as np
from scipy.optimize import least_squares
from scipy.stats import f as fisher

import fopdt
import sopdt
import validation_gate

VERSION = "1.0.0"
GRID = 64
CONFIDENCE = 0.95


def _inflation(residual):
    centered = residual - np.mean(residual)
    variance = float(np.dot(centered, centered))
    if not variance:
        return 1.0
    raw = float(np.dot(centered[1:], centered[:-1]) / variance)
    rho = min(max(validation_gate.corrected_autocorrelation(raw, len(residual)), 0.0), 0.95)
    return (1 + rho) / (1 - rho)


def interval(family, step, gain, tau, second, delay):
    """Intervalle de retard [bas, haut] du profil de vraisemblance, ou None lorsqu'il ne peut pas être calculé."""
    if family not in ("FOPDT", "SOPDT"):
        return None
    horizon = float(step.times[-1])
    cadence = float(np.median(np.diff(step.times)))
    y = step.observations - step.baseline
    scale = float(np.max(np.abs(y)))
    if not scale > 0:
        return None
    normalized = y / scale
    upper_grid = min(horizon / 2, 3 * delay + 20 * cadence)
    delays = np.unique(np.concatenate([np.linspace(0.0, upper_grid, GRID), [delay]]))
    p = 3 if family == "FOPDT" else 4
    n = len(normalized)
    if n <= p:
        return None
    low_tau = cadence / 4

    def sse_at(fixed):
        best = math.inf
        starts = [tau, 0.5 * tau, 2 * tau] if family == "FOPDT" else [(tau, second), (tau, 0.5 * second), (2 * tau, 0.5 * second)]
        for start in starts:
            if family == "FOPDT":
                def residual(q):
                    curve = fopdt.basis(step.times, math.exp(q[0]), fixed)
                    return (np.dot(curve, normalized) / max(np.dot(curve, curve), 1e-300)) * curve - normalized
                x0, lo, hi = [math.log(max(start, low_tau))], [math.log(low_tau)], [math.log(horizon)]
            else:
                def residual(q):
                    slow = min(horizon, max(low_tau, math.exp(q[0])))
                    fast = low_tau + (slow - low_tau) * q[1]
                    curve = sopdt.basis(step.times, slow, fast, fixed)
                    return (np.dot(curve, normalized) / max(np.dot(curve, curve), 1e-300)) * curve - normalized
                slow0 = min(horizon, max(low_tau, start[0]))
                x0 = [math.log(slow0), min(max((start[1] - low_tau) / max(slow0 - low_tau, 1e-12), 0.0), 1.0)]
                lo, hi = [math.log(low_tau), 0.0], [math.log(horizon), 1.0]
            try:
                result = least_squares(residual, x0, bounds=(lo, hi), max_nfev=100, ftol=1e-9, xtol=1e-9, gtol=1e-9)
                best = min(best, float(np.dot(result.fun, result.fun)))
            except (ValueError, FloatingPointError):
                continue
        return best

    sses = np.array([sse_at(d) for d in delays])
    if not np.all(np.isfinite(sses)):
        return None
    minimum = float(np.min(sses))
    curve_hat = fopdt.basis(step.times, tau, delay) if family == "FOPDT" else sopdt.basis(step.times, tau, second, delay)
    amplitude = float(np.dot(curve_hat, normalized) / max(np.dot(curve_hat, curve_hat), 1e-300))
    inflation = _inflation(amplitude * curve_hat - normalized)
    threshold = minimum * (1 + fisher.ppf(CONFIDENCE, 1, n - p) * inflation / (n - p))
    inside = sses <= threshold
    centre = int(np.argmin(np.abs(delays - delay)))
    inside[centre] = True
    low_i = high_i = centre
    while low_i > 0 and inside[low_i - 1]:
        low_i -= 1
    while high_i < len(delays) - 1 and inside[high_i + 1]:
        high_i += 1
    if low_i == 0:
        low = float(delays[0])
    elif sses[low_i - 1] != sses[low_i]:
        low = float(np.interp(threshold, [sses[low_i], sses[low_i - 1]], [delays[low_i], delays[low_i - 1]]))
    else:
        low = float(delays[low_i])
    if high_i == len(delays) - 1:
        high = float(delays[-1])
    elif sses[high_i] != sses[high_i + 1]:
        high = float(np.interp(threshold, [sses[high_i], sses[high_i + 1]], [delays[high_i], delays[high_i + 1]]))
    else:
        high = float(delays[high_i])
    return dict(low=low, high=high, reachesGridEnd=bool(high_i == len(delays) - 1))


def half_width(profile, interval_seconds):
    """Demi-largeur de boîte, autour du retard de réglage (borne haute de `delayIntervalSeconds`), qui contient [bas, haut + instant de début] ; None si le profil est indisponible."""
    if profile is None:
        return None
    nominal = float(interval_seconds[1])
    onset = nominal - float(interval_seconds[0])
    return max(nominal - profile["low"], profile["high"] + onset - nominal, 0.0)
