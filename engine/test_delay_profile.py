"""F36b/F36c : incertitude du retard par vraisemblance de profil transmise au réglage (candidat K-B, protocoles F36b / F36b2-F36c)."""
import base64
from datetime import datetime, timedelta, timezone
import math
import unittest

import numpy as np

import delay_profile
import fitness
import recommend
from fopdt import identify as identify_fopdt, read_trials
from sopdt import identify as identify_sopdt


def source(day, gain, tau, delay, amplitude=2.0, noise=0.0, seed=1, second=None):
    rng = np.random.default_rng(seed)
    start = datetime(2026, 3, day, tzinfo=timezone.utc)
    rows = ["t;u;y"]
    for i in range(160):
        t = i * 0.5
        x = max(0.0, t - 5 - delay)
        if second is None:
            shape = 1 - math.exp(-x / tau)
        else:
            shape = 1 - (tau * math.exp(-x / tau) - second * math.exp(-x / second)) / (tau - second) if x > 0 else 0.0
        y = 10 + gain * amplitude * shape + (rng.normal(0, noise) if noise else 0.0)
        rows.append(f"{(start + timedelta(seconds=t)).isoformat()};{amplitude if t >= 5 else 0};{y}")
    return dict(raw=base64.b64encode("\n".join(rows).encode()).decode(), delimiter=";", timeColumn="t", mvColumn="u", pvColumn="y")


def trials(noise, seed, second=None):
    return dict(training=source(1, 1.5, 6.0, 2.0, noise=noise, seed=seed, second=second), validation=source(2, 1.5, 6.0, 2.0, -1.5, noise=noise, seed=seed + 1, second=second),
                mvTolerance=0.01, pvTolerance=max(5 * noise, 0.01))


class DelayProfileTests(unittest.TestCase):
    def test_noise_free_trial_leaves_only_the_published_onset_uncertainty(self):
        report = identify_fopdt(trials(0.0, 1))
        lower, upper = report["delayIntervalSeconds"]
        self.assertAlmostEqual(report["delayUncertaintyHalfWidthSeconds"], upper - lower, delta=0.02 * (upper - lower) + 1e-9)

    def test_noisy_trial_widens_the_delay_box_beyond_the_published_interval_and_brackets_the_true_delay(self):
        for family, call, second in (("FOPDT", identify_fopdt, None), ("SOPDT", identify_sopdt, 2.0)):
            report = call(trials(0.08, 3, second))
            low, high = report["delayProfileIntervalSeconds"]
            self.assertLessEqual(low, report["delaySeconds"] + 1e-9)
            self.assertGreaterEqual(high, report["delaySeconds"] - 1e-9)
            self.assertGreater(high - low, 0.05, family)
            published = report["delayIntervalSeconds"]
            self.assertGreater(report["delayUncertaintyHalfWidthSeconds"], published[1] - published[0])
            nominal = published[1]
            self.assertGreaterEqual(nominal - report["delayUncertaintyHalfWidthSeconds"], low - 1e-9)
            self.assertGreaterEqual(nominal + report["delayUncertaintyHalfWidthSeconds"], high + published[1] - published[0] - 1e-9)

    def test_unavailable_profile_is_none(self):
        self.assertIsNone(delay_profile.half_width(None, [1.0, 2.0]))
        self.assertIsNone(delay_profile.interval("Integrateur", read_trials(trials(0.0, 1))[0], 1.0, 5.0, None, 1.0))

    def test_autocorrelated_residuals_inflate_the_confidence_threshold(self):
        rng = np.random.default_rng(11)
        white = rng.normal(0, 1, 400)
        coloured = np.zeros(400)
        for i in range(1, 400):
            coloured[i] = 0.8 * coloured[i - 1] + rng.normal(0, 1)
        self.assertLess(delay_profile._inflation(white), 1.5)
        self.assertGreater(delay_profile._inflation(coloured), 4.0)          # (1+rho)/(1-rho) ≈ 9 pour rho = 0,8, après correction de biais de petit échantillon


class GuidedPayloadTests(unittest.TestCase):
    BASE = dict(family="FOPDT", gain=2.0, tauSeconds=10.0, delaySeconds=3.0, secondTauSeconds=None, sampleSeconds=0.5, standardErrors=dict(gain=0.05, tauSeconds=0.4, delaySeconds=0.05),
                objective="balanced", derivativeFilterRatio=None, processVariationPercent=5.0, optimise=False)

    def test_the_delay_half_width_only_widens_the_uncertainty_box(self):
        narrow = recommend.calculate(self.BASE)
        wide = recommend.calculate(dict(self.BASE, delayUncertaintyHalfWidthSeconds=1.5))
        self.assertEqual(wide["decision"], "recommended")
        self.assertLess(wide["recommendation"]["controller"]["kp"], narrow["recommendation"]["controller"]["kp"])          # boîte plus large : réglage plus prudent
        small = recommend.calculate(dict(self.BASE, delayUncertaintyHalfWidthSeconds=0.0))
        self.assertEqual(small["recommendation"], narrow["recommendation"])

    def test_the_key_is_validated_and_refused_outside_fopdt_and_sopdt(self):
        for bad in (-1.0, "1", float("nan") if False else True):
            with self.assertRaises(ValueError):
                recommend.calculate(dict(self.BASE, delayUncertaintyHalfWidthSeconds=bad))
        integrator = dict(self.BASE, family="Integrateur", tauSeconds=None, standardErrors=None, gain=0.02)
        with self.assertRaises(ValueError):
            recommend.calculate(dict(integrator, delayUncertaintyHalfWidthSeconds=1.0))

    def test_the_sopdt_without_standard_errors_gets_a_delay_box_from_the_profile(self):
        payload = dict(self.BASE, family="SOPDT", secondTauSeconds=3.0, standardErrors=None, processVariationPercent=None)
        plain = recommend.calculate(payload)
        self.assertFalse(plain["uncertaintyQuantified"])
        wide = recommend.calculate(dict(payload, delayUncertaintyHalfWidthSeconds=1.0))
        self.assertTrue(wide["uncertaintyQuantified"])

    def test_fitness_passes_the_half_width_and_refuses_when_it_could_not_be_computed(self):
        report = identify_fopdt(trials(0.08, 3))
        payload = fitness.guided_payload("FOPDT", report, 0.5, 0.05)
        self.assertEqual(payload["delayUncertaintyHalfWidthSeconds"], report["delayUncertaintyHalfWidthSeconds"])
        failed = dict(report, delayUncertaintyHalfWidthSeconds=None)
        self.assertNotIn("delayUncertaintyHalfWidthSeconds", fitness.guided_payload("FOPDT", failed, 0.5, 0.05))
        self.assertEqual(fitness.assess("FOPDT", failed, [], 0.5)["reason"], "delay_uncertainty_unavailable")
        legacy = {k: v for k, v in report.items() if k != "delayUncertaintyHalfWidthSeconds"}
        self.assertNotEqual(fitness.assess("FOPDT", legacy, [], 0.5).get("reason"), "delay_uncertainty_unavailable")


if __name__ == "__main__":
    unittest.main()
