"""Tolérance de mesure proposée (Grubbs) : exactitude de la valeur critique, taux de refus d'une ligne de base gaussienne, signaux d'avertissement, aucune règle du moteur modifiée."""
import base64
import json
import math
import unittest
from datetime import datetime, timedelta, timezone

import numpy as np

import fopdt
import mkr_engine


def trial(gain=2.0, tau=10.0, delay=2.0, step=5.0, noise=0.05, seed=1, day=1, ts=0.5, n=300, base_rows=20, drift=0.0):
    rng = np.random.default_rng(seed)
    t = np.arange(n) * ts
    u = np.zeros(n); u[base_rows:] = step
    x = np.maximum(t - base_rows * ts - delay, 0)
    pv = 50 + gain * step * (1 - np.exp(-x / tau)) * (t >= base_rows * ts + delay) + noise * rng.standard_normal(n) + drift * np.arange(n) / n
    start = datetime(2026, 4, day, tzinfo=timezone.utc)
    lines = ["timestamp,mv,pv"] + [f"{(start + timedelta(seconds=float(s))).isoformat(timespec='microseconds')},{float(a)!r},{float(b)!r}" for s, a, b in zip(t, u, pv)]
    return dict(raw=base64.b64encode("\n".join(lines).encode()).decode(), delimiter=",", timeColumn="timestamp", mvColumn="mv", pvColumn="pv")


class GrubbsTests(unittest.TestCase):
    def test_critical_values_match_published_tables(self):
        # Grubbs (1969) / NIST e-Handbook 1.3.5.17 : valeurs critiques bilatérales (alpha = 0,01) pour n = 10, 20, 30
        for n, expected in ((10, 2.482), (20, 3.001), (30, 3.236)):
            self.assertAlmostEqual(fopdt.grubbs_critical(n, 0.01), expected, delta=0.01, msg=n)

    def test_p_value_is_alpha_at_the_critical_value_and_decreases(self):
        for n in (10, 20, 50):
            self.assertAlmostEqual(fopdt.grubbs_p_value(fopdt.grubbs_critical(n, 0.01), n), 0.01, delta=0.0006)
        self.assertGreater(fopdt.grubbs_p_value(2.0, 20), fopdt.grubbs_p_value(3.0, 20))
        self.assertEqual(fopdt.grubbs_p_value(10.0, 20), 0.0)

    def test_refusal_rate_of_a_gaussian_baseline_is_alpha(self):
        rng = np.random.default_rng(7)
        n, alpha = 20, 0.01
        x = rng.standard_normal((200000, n))
        stat = np.max(np.abs(x - x.mean(axis=1, keepdims=True)), axis=1) / x.std(axis=1, ddof=1)
        rate = float(np.mean(stat > fopdt.grubbs_critical(n, alpha)))
        self.assertAlmostEqual(rate, alpha, delta=0.0015)


class SuggestionTests(unittest.TestCase):
    def test_suggested_tolerance_makes_a_clean_noisy_trial_identifiable(self):
        payload = dict(training=trial(seed=3, day=1), validation=trial(step=-6.0, seed=4, day=2), mvTolerance=5e-3)
        out = fopdt.suggest_tolerances(payload)
        self.assertTrue(out["responseSufficient"])
        self.assertGreater(out["pvTolerance"], 0)
        identified = fopdt.identify(dict(payload, pvTolerance=out["pvTolerance"]))          # aucune exception : la tolérance proposée passe les règles inchangées
        self.assertAlmostEqual(identified["gain"], 2.0, delta=0.05)

    def test_a_drifting_baseline_is_still_refused(self):
        payload = dict(training=trial(seed=3, day=1, drift=1.0, base_rows=60, n=400), validation=trial(step=-6.0, seed=4, day=2), mvTolerance=5e-3)
        out = fopdt.suggest_tolerances(payload)
        with self.assertRaises(ValueError) as caught:
            fopdt.identify(dict(payload, pvTolerance=out["pvTolerance"] / 10))               # une tolérance bien plus serrée refuse le bruit : la règle du moteur est inchangée
        self.assertEqual(str(caught.exception), "fit_baseline")

    def test_insufficient_response_is_explained_with_the_amplitude_needed(self):
        payload = dict(training=trial(step=0.5, noise=0.1, seed=3, day=1), validation=trial(step=-0.6, noise=0.1, seed=4, day=2), mvTolerance=5e-3)
        out = fopdt.suggest_tolerances(payload)
        self.assertFalse(out["responseSufficient"])
        self.assertGreater(out["stepAmplitudeFactorNeeded"], 1.0)
        with self.assertRaises(ValueError) as caught:
            fopdt.identify(dict(payload, pvTolerance=out["pvTolerance"]))
        self.assertEqual(str(caught.exception), "fit_response")
        bigger = dict(training=trial(step=0.5 * math.ceil(out["stepAmplitudeFactorNeeded"] * 1.1), noise=0.1, seed=3, day=1),
                      validation=trial(step=-0.6 * math.ceil(out["stepAmplitudeFactorNeeded"] * 1.1), noise=0.1, seed=4, day=2), mvTolerance=5e-3)
        again = fopdt.suggest_tolerances(bigger)
        self.assertTrue(again["responseSufficient"])

    def test_constant_baseline_gets_a_round_off_floor_not_zero(self):
        payload = dict(training=trial(noise=0.0, seed=3, day=1), validation=trial(step=-6.0, noise=0.0, seed=4, day=2), mvTolerance=5e-3)
        out = fopdt.suggest_tolerances(payload)
        self.assertGreater(out["pvTolerance"], 0)
        fopdt.identify(dict(payload, pvTolerance=out["pvTolerance"]))

    def test_inputs_are_validated_and_the_operation_is_served(self):
        with self.assertRaises(ValueError):
            fopdt.suggest_tolerances(dict(training=trial(), validation=trial(day=2)))
        request = dict(version=1, requestId="t", operation="suggest_tolerances",
                       payload=dict(training=trial(seed=3, day=1), validation=trial(step=-6.0, seed=4, day=2), mvTolerance=5e-3))
        response = mkr_engine.respond(json.dumps(request).encode("utf-8"))
        self.assertEqual(response["result"]["basis"], "grubbs_baseline_99")


if __name__ == "__main__":
    unittest.main()
