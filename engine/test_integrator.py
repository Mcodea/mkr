import base64
from datetime import datetime, timedelta, timezone
import unittest

import numpy as np
from scipy import stats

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


class UncertaintyPublicationTests(unittest.TestCase):
    def test_identify_publishes_profile_uncertainty_with_equivalent_standard_errors(self):
        def ramp(t):
            return -0.12 * max(t - 2.5, 0)
        out = identify(dict(training=source(1, 2, ramp, cadence=0.75), validation=source(2, -1.5, ramp), mvTolerance=0.01, pvTolerance=0.01))
        u = out["uncertainty"]
        self.assertEqual(u["basis"], "profile_likelihood_99")
        low, high = u["delayIntervalSeconds"]
        self.assertLessEqual(low, 2.5 + 0.075 + 1e-9); self.assertGreaterEqual(high, 2.5 - 0.075 - 1e-9)       # données sans bruit : résolution de la grille (cadence / 10)
        self.assertAlmostEqual(u["equivalentStandardErrors"]["delaySeconds"], max((high - low) / 4, 1e-12), places=12)
        self.assertEqual(u["equivalentStandardErrors"]["tauSeconds"], 0.0)


class TailStatesAreDistinguished(unittest.TestCase):
    def test_settling_is_demonstrated_incompatibility_with_its_own_code(self):
        import numpy as np
        rng = np.random.default_rng(3)

        def trial(day, response):
            t = np.arange(400.0)
            start = datetime(2026, 4, day, tzinfo=timezone.utc)
            u = np.where(t >= 20, 2.0, 0.0)
            pv = 5 + response(t) + 0.3 * rng.standard_normal(400)
            lines = ["ts,mv,pv"] + [f"{(start + timedelta(seconds=float(a))).isoformat()},{b},{c}" for a, b, c in zip(t, u, pv)]
            return dict(raw=base64.b64encode("\n".join(lines).encode()).decode(), delimiter=",", timeColumn="ts", mvColumn="mv", pvColumn="pv")
        settling = lambda t: 12 * (1 - np.exp(-np.maximum(t - 20, 0) / 40))
        # réponse qui se règle : incompatibilité DÉMONTRÉE (ralentissement) ; le message d'erreur le dit
        with self.assertRaisesRegex(ValueError, "fit_integrator_tail_incompatible"):
            identify(dict(training=trial(1, settling), validation=trial(2, settling), mvTolerance=0.01, pvTolerance=1.5))


class NoiseFreeRegression(unittest.TestCase):
    def test_noise_free_ramp_never_makes_identification_fail(self):
        # régression CI 18d9 : sans bruit SSE_min = 0, l'intervalle de profil était vide (IndexError -> engine_failure)
        def ramp(t):
            return -0.3 * max(t - 2.5, 0)
        for cadence in (1, 0.75, 0.5):
            out = identify(dict(training=source(5, 2, ramp, cadence), validation=source(6, -1.5, ramp, cadence), mvTolerance=0.01, pvTolerance=0.01))
            low, high = out["uncertainty"]["delayIntervalSeconds"]
            self.assertLessEqual(low, high)
            self.assertLess(abs(low - 2.5), cadence / 2 + 1e-9)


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

    def test_closed_form_matches_direct_weighted_least_squares(self):
        from integrator import profile_interval
        for seed in range(5):
            step = self.step(0.4, 700 + seed)
            low, high, best, se = profile_interval(step, 0.99)
            n_base, n = int(step.baseline_samples), len(step.times)
            cadence = float(np.median(np.diff(step.times)))
            grid = np.arange(0.0, float(step.times[-1]) / 2, max(cadence / 10, float(step.times[-1]) / 2 / 4000))
            sse = []
            for theta in grid:                                                 # référence indépendante : moindres carrés pondérés directs
                x = np.maximum(step.times - theta, 0.0)
                design = np.vstack(([1.0, 0.0], np.column_stack((np.ones(n), x))))
                target = np.concatenate(([step.baseline], step.observations))
                w = np.sqrt(np.concatenate(([float(n_base)], np.ones(n))))
                beta = np.linalg.lstsq(design * w[:, None], target * w, rcond=None)[0]
                sse.append(float(np.sum(((target - design @ beta) * w) ** 2)) + (n_base - 1) * step.baseline_noise ** 2)
            sse = np.array(sse); df = n + n_base - 3
            crit = sse.min() * (1 + stats.t.ppf(0.995, df) ** 2 / df)
            inside = np.flatnonzero(sse <= crit)
            self.assertAlmostEqual(low, grid[inside[0]], places=9); self.assertAlmostEqual(high, grid[inside[-1]], places=9)
            self.assertAlmostEqual(best, grid[int(np.argmin(sse))], places=9)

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
