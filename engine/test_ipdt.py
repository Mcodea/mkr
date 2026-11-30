"""IPDT : réponse indicielle contre la forme analytique, retrouve les paramètres, refuse un plateau, signe du gain, incertitudes, cohérence avec la porte et la comparaison."""
import base64
import math
import unittest
from datetime import datetime, timedelta, timezone

import numpy as np
from scipy import signal

import ipdt
import validation_gate


def trial(gain, tau, delay, step, day, noise=0.02, seed=1, rows=500, ts=1.0, base_rows=20):
    rng = np.random.default_rng(seed)
    t = np.arange(rows) * ts
    u = np.zeros(rows); u[base_rows:] = step
    x = np.maximum(t - base_rows * ts - delay, 0.0)
    clean = gain * step * (x + tau * np.expm1(-x / tau))
    pv = 50 + clean + noise * rng.standard_normal(rows)
    start = datetime(2026, 4, day, tzinfo=timezone.utc)
    lines = ["timestamp,mv,pv"] + [f"{(start + timedelta(seconds=float(s))).isoformat(timespec='microseconds')},{float(a)!r},{float(b)!r}" for s, a, b in zip(t, u, pv)]
    return dict(raw=base64.b64encode("\n".join(lines).encode()).decode(), delimiter=",", timeColumn="timestamp", mvColumn="mv", pvColumn="pv")


def payload(gain=0.05, tau=25.0, delay=6.0, noise=0.02, seed=3, rows=500):
    return dict(training=trial(gain, tau, delay, 5.0, 1, noise, seed, rows), validation=trial(gain, tau, delay, -6.0, 2, noise, seed + 1, rows), mvTolerance=5e-3, pvTolerance=0.1)


class IpdtTests(unittest.TestCase):
    def test_basis_is_the_step_response_of_k_exp_s_over_s_tau_s_plus_1(self):
        tau, delay = 20.0, 4.0
        t = np.linspace(0, 200, 401)
        _, y = signal.step(signal.lti([1.0], [tau, 1.0, 0.0]), T=t)             # sans retard : K = 1
        np.testing.assert_allclose(ipdt.basis(t + delay, tau, delay), y, rtol=1e-6, atol=1e-6)

    def test_recovers_the_parameters_with_their_uncertainty(self):
        report = ipdt.identify(payload())
        self.assertAlmostEqual(report["gain"], 0.05, delta=0.002)
        self.assertAlmostEqual(report["tauSeconds"], 25.0, delta=4.0)
        self.assertAlmostEqual(report["delaySeconds"], 6.0, delta=1.0)
        self.assertTrue(set(report["warnings"]) <= {"delay_onset_uncertainty"})            # seul avertissement admis : la résolution de l'instant de l'échelon
        errors = report["standardErrors"]
        self.assertTrue(errors and all(v > 0 for v in errors.values()))
        for name, true in (("gain", 0.05), ("tauSeconds", 25.0), ("delaySeconds", 6.0)):
            self.assertLess(abs({"gain": report["gain"], "tauSeconds": report["tauSeconds"], "delaySeconds": report["delaySeconds"]}[name] - true), 6 * errors[name] + 1e-9)

    def test_negative_gain_is_the_mirror(self):
        a, b = ipdt.identify(payload(gain=0.05, seed=5)), ipdt.identify(payload(gain=-0.05, seed=5))
        self.assertAlmostEqual(a["gain"], -b["gain"], delta=1e-3)
        self.assertAlmostEqual(a["tauSeconds"], b["tauSeconds"], delta=2.0)

    def test_a_settled_first_order_plateau_is_not_a_good_ipdt(self):
        p = payload()
        for key, step, day in (("training", 5.0, 1), ("validation", -6.0, 2)):
            rng = np.random.default_rng(9)
            t = np.arange(500) * 1.0
            x = np.maximum(t - 20 - 6.0, 0.0)
            u = np.zeros(500); u[20:] = step
            pv = 50 + 2.0 * step * (1 - np.exp(-x / 15.0)) * (t >= 26) + 0.02 * rng.standard_normal(500)
            start = datetime(2026, 4, day, tzinfo=timezone.utc)
            lines = ["timestamp,mv,pv"] + [f"{(start + timedelta(seconds=float(s))).isoformat(timespec='microseconds')},{float(a)!r},{float(b)!r}" for s, a, b in zip(t, u, pv)]
            p[key] = dict(raw=base64.b64encode("\n".join(lines).encode()).decode(), delimiter=",", timeColumn="timestamp", mvColumn="mv", pvColumn="pv")
        report = ipdt.identify(p)
        criteria = dict(maximumRmse=0.2, maximumResidualLagOne=0.5)
        self.assertTrue(validation_gate.reasons(report, validation_gate.read_criteria(dict(criteria))))     # la porte refuse (RMSE ou résidus)

    def test_the_gate_accepts_a_good_ipdt_on_the_independent_trial(self):
        report = ipdt.identify(payload())
        self.assertEqual(validation_gate.reasons(report, validation_gate.read_criteria(dict(maximumRmse=0.2, maximumResidualLagOne=0.5))), [])


if __name__ == "__main__":
    unittest.main()
