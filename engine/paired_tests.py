"""Tests de comparaison de deux modèles prédisant la MÊME série (protocole docs/science/lot4/protocole-test-comparaison-modeles.md, figé avant ce code).
Unilatéraux : H1 = le modèle B (étendu) prédit mieux que A. Variance de longue période de Newey-West (Bartlett, fenêtre ⌊4 (n/100)^(2/9)⌋)."""
import math

import numpy as np
from scipy import stats

VERSION = "1.0.0"


def long_run_variance(series):
    x = np.asarray(series, float) - np.mean(series)
    n = len(x)
    m = max(1, int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0))))
    value = float(np.dot(x, x)) / n
    for lag in range(1, m + 1):
        value += 2 * (1 - lag / (m + 1.0)) * float(np.dot(x[lag:], x[:-lag])) / n
    return max(value, 0.0)


def _decision(statistic, quantile):
    return bool(statistic > quantile), dict(statistic=float(statistic), critical=float(quantile))


def diebold_mariano_hln(error_a, error_b, level=0.99):
    d = np.asarray(error_a, float) ** 2 - np.asarray(error_b, float) ** 2
    n = len(d)
    variance = long_run_variance(d)
    if variance <= 0:
        return False, None
    statistic = math.sqrt((n - 1.0) / n) * float(np.mean(d)) / math.sqrt(variance / n)             # correction de Harvey, Leybourne & Newbold (1997), horizon 1
    return _decision(statistic, stats.t.ppf(level, n - 1))


def clark_west(error_a, error_b, prediction_a, prediction_b, level=0.99):
    ea, eb = np.asarray(error_a, float), np.asarray(error_b, float)
    f = ea ** 2 - (eb ** 2 - (np.asarray(prediction_a, float) - np.asarray(prediction_b, float)) ** 2)
    n = len(f)
    variance = long_run_variance(f)
    if variance <= 0:
        return False, None
    return _decision(float(np.mean(f)) / math.sqrt(variance / n), stats.norm.ppf(level))
