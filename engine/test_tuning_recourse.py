"""Tests du wrapper d'échelle de recours (tuning_recourse.py) : exactitude de la stabilité échantillonnée, déterminisme, entrées, règle de décision, signes du gain."""
import math
import unittest
from unittest import mock

import numpy as np

import sampled_loop
import tuning_recourse as tr


def make_report(gain=2.0, tau=10.0, delay=2.0, sigma=0.01, ts=0.2, seed=1, step=5.0, rows=300, errors=True):
    rng = np.random.default_rng(seed)
    seconds = np.arange(rows) * ts

    def trial(sign):
        x = np.maximum(seconds - delay, 0.0)
        clean = 50.0 + gain * sign * step * (1.0 - np.exp(-x / tau)) * (seconds >= delay)
        observed = clean + sigma * rng.standard_normal(rows)
        return dict(points=[dict(seconds=float(s), observed=float(o), predicted=float(c)) for s, o, c in zip(seconds, observed, clean)], baseline=50.0, inputStep=sign * step)

    report = dict(gain=gain, tauSeconds=tau, delaySeconds=delay, delayIntervalSeconds=[delay, delay + ts], training=trial(1.0), validation=trial(-1.2))
    if errors:
        report["standardErrors"] = dict(gain=abs(gain) * 0.01, tauSeconds=tau * 0.02, delaySeconds=ts * 0.5)
    return report


def payload(report, objective="balanced", admissible=2.0, ts=0.2):
    return dict(report=report, sampleSeconds=ts, objective=objective, admissibleMs=admissible)


class SampledStabilityTests(unittest.TestCase):
    def test_rational_pulse_transfer_matches_the_engine_formula(self):
        for tau, delay, h in ((10.0, 2.0, 0.2), (10.0, 2.07, 0.2), (3.0, 0.05, 0.2), (50.0, 49.9, 1.0)):
            gain = 1.7
            m = int(math.floor(delay / h + 1e-12)); f = max(delay - m * h, 0.0)
            a = math.exp(-h / tau); c = math.exp(f / tau)
            z = np.exp(1j * np.linspace(0.05, math.pi, 50))
            rational = gain * z ** (-(m + 1)) * ((1 - c * a) + a * (c - 1) / z) / (1 - a / z)
            np.testing.assert_allclose(rational, sampled_loop.plant_pulse_response(gain, [tau], delay, h, z), rtol=1e-9, atol=1e-12)

    def simulate(self, gain, tau, delay, h, kp, ti, scheme, steps=4000):
        """Simulation temporelle INDÉPENDANTE : procédé continu intégré finement (Euler, h/40) avec maintien d'ordre zéro, PI discret."""
        fine = 40
        dt = h / fine
        queue = [0.0] * int(round(delay / dt))
        y = integral = 0.0
        u = 0.0
        for _ in range(steps):
            error = 1.0 - y
            if scheme == "forward_euler_integral":
                u = kp * error + integral
                integral += kp * h / ti * error
            else:
                integral += kp * h / ti * error
                u = kp * error + integral
            if not math.isfinite(u) or abs(u) > 1e9:
                return False
            for _ in range(fine):
                queue.append(u)
                delayed = queue.pop(0)
                y += dt * (gain * delayed - y) / tau
        return abs(y - 1.0) < 0.05

    def test_agrees_with_an_independent_time_simulation(self):
        h = 0.5
        for gain, kp in ((2.0, 0.3), (2.0, 4.0), (-2.0, -0.3), (-2.0, -4.0), (1.0, 1.5)):
            for scheme in sampled_loop.DISCRETISATIONS:
                stable = tr.sampled_pi_stable(gain, 10.0, 2.0, h, kp, 10.0, scheme)
                self.assertEqual(stable, self.simulate(gain, 10.0, 2.0, h, kp, 10.0, scheme), (gain, kp, scheme))

    def test_wrong_sign_of_the_controller_is_unstable(self):
        self.assertFalse(tr.sampled_pi_stable(2.0, 10.0, 2.0, 0.2, -0.5, 10.0, "backward_euler_integral"))
        self.assertTrue(tr.sampled_pi_stable(-2.0, 10.0, 2.0, 0.2, -0.5, 10.0, "backward_euler_integral"))


class WrapperTests(unittest.TestCase):
    def test_deterministic(self):
        report = make_report()
        self.assertEqual(tr.calculate(payload(report)), tr.calculate(payload(report)))

    def test_requested_tuning_is_kept_when_admissible(self):
        out = tr.calculate(payload(make_report(), admissible=5.0))
        self.assertEqual((out["decision"], out["step"]), ("recommended", "requested"))
        self.assertEqual(out["explanation"], "requested_tuning_kept")
        self.assertTrue(out["evidence"]["candidates"][0]["internallyStable"])

    def test_abstains_when_no_candidate_is_admissible_and_says_what_to_do(self):
        out = tr.calculate(payload(make_report(), admissible=1.05))
        self.assertEqual((out["decision"], out["step"], out["recommendation"]), ("abstained", "abstained", None))
        self.assertTrue(out["actions"] and out["reasons"])

    def test_more_robust_tuning_is_used_when_the_requested_one_is_not_admissible(self):
        report = make_report()
        base = tr.calculate(payload(report, admissible=10.0))
        a_ms = base["evidence"]["candidates"][0]["worstPeakSensitivity"]
        b_ms = base["evidence"]["candidates"][1]["worstPeakSensitivity"]
        self.assertLess(b_ms, a_ms)
        out = tr.calculate(payload(report, admissible=(a_ms + b_ms) / 2))
        self.assertEqual((out["decision"], out["step"]), ("recommended", "more_robust"))
        self.assertEqual(out["objectiveUsed"], "robust")

    def test_an_internally_unstable_candidate_is_dropped_without_its_ms_and_never_emitted(self):
        report = make_report()
        with mock.patch.object(tr, "sampled_pi_stable", return_value=False):
            out = tr.calculate(payload(report, admissible=10.0))
        self.assertEqual(out["decision"], "abstained")
        for candidate in out["evidence"]["candidates"]:
            if candidate["available"]:
                self.assertFalse(candidate["internallyStable"])
                self.assertIsNone(candidate["worstPeakSensitivity"])

    def test_mirrored_process_gives_the_same_evidence(self):
        positive = tr.calculate(payload(make_report(gain=2.0, seed=4), admissible=10.0))
        negative = tr.calculate(payload(make_report(gain=-2.0, seed=4), admissible=10.0))
        for a, b in zip(positive["evidence"]["candidates"], negative["evidence"]["candidates"]):
            self.assertAlmostEqual(a["worstPeakSensitivity"], b["worstPeakSensitivity"], places=6)
        self.assertAlmostEqual(positive["recommendation"]["controller"]["kp"], -negative["recommendation"]["controller"]["kp"], places=9)

    def test_robust_request_has_a_single_candidate(self):
        out = tr.calculate(payload(make_report(), objective="robust", admissible=5.0))
        self.assertEqual([c["objective"] for c in out["evidence"]["candidates"]], ["robust"])

    def test_actuator_limits_are_reported_but_not_used(self):
        out = tr.calculate(payload(make_report(), admissible=5.0) | dict(actuatorLimits=dict(low=-1.0, high=1.0)))
        self.assertIn("actuator_limits_declared_but_not_used_in_the_decision", out["warnings"])

    def test_inputs_are_validated(self):
        report = make_report()
        for bad in (dict(), payload(report, objective="x"), payload(report, admissible=0.5), payload({"gain": 1}), payload(report, ts=-1.0),
                    payload(report) | dict(actuatorLimits=dict(low=1.0, high=0.0)), payload(report) | dict(extra=1)):
            with self.assertRaises(ValueError):
                tr.calculate(bad)

    def test_the_wrapper_never_reads_anything_but_the_report(self):
        report = make_report()
        a = tr.calculate(payload(report))
        report2 = dict(report, truth="ignored")                      # un champ inconnu du rapport ne change rien
        self.assertEqual(a, tr.calculate(payload(report2)))


if __name__ == "__main__":
    unittest.main()
