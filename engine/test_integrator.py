import base64
from datetime import datetime, timedelta, timezone
import unittest

import numpy as np

from integrator import identify, profile_delay


def source(day, amplitude, response, cadence=1):
    start = datetime(2026, 4, day, tzinfo=timezone.utc)
    lines = ["ts,mv,pv"]
    for i in range(70):
        t = (i - 6) * cadence
        u = amplitude if t >= 0 else 0
        stamp = (start + timedelta(seconds=i * cadence)).isoformat()
        lines.append(f"{stamp},{u},{7 + amplitude * response(t)}")
    return dict(raw=base64.b64encode("\n".join(lines).encode()).decode(), delimiter=",",
                timeColumn="ts", mvColumn="mv", pvColumn="pv")


class IntegratorTests(unittest.TestCase):
    def test_disjoint_signed_validation(self):
        def ramp(t):
            return -0.12 * max(t - 2.5, 0)
        training = source(1, 2, ramp, cadence=0.75)
        validation = source(2, -1.5, ramp)
        payload = dict(training=training, validation=validation, mvTolerance=0.01, pvTolerance=0.01)
        result = identify(payload)
        self.assertAlmostEqual(result["gain"], -0.12, places=8)
        self.assertAlmostEqual(result["delaySeconds"], 2.5, places=8)
        self.assertLess(result["validation"]["rmse"], 1e-9)
        reversed_behavior = identify({**payload, "validation": source(2, -1.5, lambda t: -ramp(t))})
        self.assertEqual(reversed_behavior["gain"], result["gain"])
        self.assertIn("integrator_validation_tail", reversed_behavior["warnings"])

    def test_rejects_plateau_in_training(self):
        def plateau(t):
            return min(5, max(t - 2.5, 0))
        payload = dict(training=source(1, 2, plateau), validation=source(2, -1.5, plateau),
                       mvTolerance=0.01, pvTolerance=0.01)
        with self.assertRaisesRegex(ValueError, "fit_integrator_tail"):
            identify(payload)

    def test_profile_no_worse_than_independent_grid(self):
        t = np.linspace(0, 1, 43)
        y = 2.4 * np.maximum(t - 0.17, 0) + 0.2 * np.sin(20 * t) + 0.02
        delay, gain = profile_delay(t, y)
        error = np.linalg.norm(y - gain * np.maximum(t - delay, 0))
        for other in np.linspace(0, 0.5, 1001):
            a = np.maximum(t - other, 0)
            fitted = a * np.linalg.lstsq(a.reshape(-1, 1), y, rcond=None)[0][0]
            self.assertLessEqual(error, np.linalg.norm(y - fitted) + 1e-12)


class ProfileIntervalTests(unittest.TestCase):
    def step(self, noise, seed, delay=6.0, slope=0.1, rows=120, base=20):
        from fopdt import read_step
        rng = np.random.default_rng(seed)
        t = np.arange(rows) * 1.0
        u = np.zeros(rows); u[base:] = 2.0
        pv = 5 + slope * 2.0 * np.maximum(t - base - delay, 0) + noise * rng.standard_normal(rows)
        start = datetime(2026, 4, 1, tzinfo=timezone.utc)
        lines = ["ts,mv,pv"] + [f"{(start + timedelta(seconds=float(s))).isoformat()},{a},{b}" for s, a, b in zip(t, u, pv)]
        src = dict(raw=base64.b64encode("\n".join(lines).encode()).decode(), delimiter=",", timeColumn="ts", mvColumn="mv", pvColumn="pv")
        return read_step(src, 0.01, max(4 * noise, 1e-3))

    def test_noise_free_interval_is_tight_around_the_true_delay(self):
        from integrator import profile_interval
        low, high, best, se = profile_interval(self.step(0.0, 1))
        self.assertLessEqual(low, 6.0 + 1e-9); self.assertGreaterEqual(high, 6.0 - 1e-9); self.assertLess(high - low, 0.3)

    def test_interval_widens_with_noise_and_covers_the_truth_about_95_percent(self):
        from integrator import profile_interval
        small = np.mean([np.subtract(*profile_interval(self.step(0.05, s))[1::-1]) for s in range(8)])
        large = np.mean([np.subtract(*profile_interval(self.step(0.8, s))[1::-1]) for s in range(8)])
        self.assertGreater(large, small)
        hits = 0
        for s in range(200):
            lo, hi, *_ = profile_interval(self.step(0.5, 100 + s))
            hits += lo <= 6.0 <= hi
        self.assertGreaterEqual(hits / 200, 0.88)               # nominal 95 % : tolérance d'une simulation de 200 essais et de l'approximation du profil


if __name__ == "__main__":
    unittest.main()
