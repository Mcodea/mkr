"""Cohérence des signes (F-REC-1, 2026-11-29) : un procédé de gain -K avec un régulateur de signe opposé est le MIROIR exact du procédé de gain +K.
Toutes les grandeurs de robustesse doivent être identiques ; les commandes et sorties sont opposées. Référence INDÉPENDANTE du Ms échantillonné : formulation directe
(maintien d'ordre zéro d'un premier ordre à retard multiple de la période, PI discret) sans `sampled_loop`."""
import math
import unittest

import numpy as np

import recommend

FOPDT = dict(family="FOPDT", gain=2.0, tauSeconds=10.0, delaySeconds=2.0, secondTauSeconds=None, sampleSeconds=0.5,
             standardErrors=dict(gain=0.02, tauSeconds=0.3, delaySeconds=0.1), objective="balanced", derivativeFilterRatio=None, processVariationPercent=None, optimise=False)
SOPDT = dict(FOPDT, family="SOPDT", secondTauSeconds=3.0)


def mirrored(payload):
    return dict(payload, gain=-payload["gain"])


def reference_sampled_ms(gain, tau, delay, h, kp, ti, scheme):
    """Ms du PI discret sur (maintien d'ordre zéro + FOPDT) : G(z) = gain (1 - a) z^-(m+1) / (1 - a z^-1), a = exp(-h/tau), retard = m h EXACT (formule classique d'un premier ordre sans retard
    fractionnaire, Åström & Wittenmark, Computer-Controlled Systems)."""
    m = int(round(delay / h))
    assert abs(m * h - delay) < 1e-9
    a = math.exp(-h / tau)
    w = np.linspace(math.pi / h / 6000, math.pi / h, 6000)
    z = np.exp(1j * w * h)
    g = gain * (1 - a) * z ** (-(m + 1)) / (1 - a / z)
    integral = (h / ti) / (z - 1) if scheme == "forward" else (h / ti) * z / (z - 1)
    c = kp * (1 + integral)
    return float(np.max(1 / np.abs(1 + c * g)))


class RecommendSignTests(unittest.TestCase):
    def check_mirror(self, payload):
        positive, negative = recommend.calculate(payload), recommend.calculate(mirrored(payload))
        self.assertEqual(positive["decision"], negative["decision"])
        if positive["decision"] != "recommended":
            return
        rp, rn = positive["recommendation"], negative["recommendation"]
        self.assertAlmostEqual(rp["controller"]["kp"], -rn["controller"]["kp"], places=9)
        for key in ("tiSeconds", "tdSeconds", "filterSeconds"):
            self.assertAlmostEqual(rp["controller"][key], rn["controller"][key], places=9)
        for key in ("worstPeakSensitivity", "sampledWorstPeakSensitivity", "responseSeconds"):
            if key in rp:
                self.assertAlmostEqual(rp[key], rn[key], places=9, msg=key)
        if positive.get("optimized"):
            self.assertAlmostEqual(positive["optimized"]["controller"]["kp"], -negative["optimized"]["controller"]["kp"], places=9)
            self.assertAlmostEqual(positive["optimized"]["worstPeakSensitivity"], negative["optimized"]["worstPeakSensitivity"], places=9)

    def test_fopdt_mirror(self):
        for objective in ("robust", "balanced", "performance"):
            self.check_mirror(dict(FOPDT, objective=objective))

    def test_sopdt_mirror(self):
        self.check_mirror(SOPDT)

    def test_optimised_pi_and_pid_mirror(self):
        self.check_mirror(dict(FOPDT, optimise=True))
        self.check_mirror(dict(SOPDT, optimise=True, secondTauSeconds=4.0))

    def test_integrating_process_mirror(self):
        integrator = dict(FOPDT, family="Integrateur", gain=0.05, tauSeconds=None, secondTauSeconds=None, standardErrors=dict(gain=0.0005, tauSeconds=0, delaySeconds=0.1))
        for objective in ("robust", "balanced"):
            self.check_mirror(dict(integrator, objective=objective))
        self.check_mirror(dict(integrator, optimise=True))

    def test_without_uncertainty_mirror(self):
        self.check_mirror(dict(FOPDT, standardErrors=None))

    def test_sampled_ms_equals_an_independent_reference_for_both_signs(self):
        for gain in (2.0, -2.0):
            plan = recommend.calculate(dict(FOPDT, gain=gain, standardErrors=None, delaySeconds=2.0, sampleSeconds=0.5))
            rec = plan["recommendation"]
            c = rec["controller"]
            expected = max(reference_sampled_ms(gain, 10.0, 2.0, 0.5, c["kp"], c["tiSeconds"], scheme) for scheme in ("forward", "backward"))
            self.assertAlmostEqual(rec["sampledWorstPeakSensitivity"], expected, places=6, msg=f"gain {gain}")

    def test_the_regression_value_of_the_defect_is_gone(self):
        negative = recommend.calculate(mirrored(FOPDT))["recommendation"]
        self.assertGreater(negative["sampledWorstPeakSensitivity"], 1.5)        # avant correction : 1,135 (boucle à contre-réaction inversée)


if __name__ == "__main__":
    unittest.main()
