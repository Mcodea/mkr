"""Politiques historiques (avant l'adoption de W9b) pour reproduire les études antérieures : `use_historical()` à appeler au début d'un script d'étude."""
import fopdt
import validation_gate


def use_historical():
    fopdt.COLORED_NOISE_POLICY = "white"
    validation_gate.NOISE_AWARE_RESIDUALS = False
    validation_gate.RESIDUAL_VARIANCE = "fisher"
    validation_gate.NOISE_AUTOCORRELATION = "raw"


import contextlib


@contextlib.contextmanager
def historical():
    """Politiques historiques le temps d'un bloc, puis restauration (évite toute fuite d'état entre études ou tests exécutés dans un même processus)."""
    saved = (fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION)
    use_historical()
    try:
        yield
    finally:
        fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION = saved
