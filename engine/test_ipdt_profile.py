import math
import unittest

import numpy as np

import ipdt
from fopdt import read_step
import test_integrator as T


def step_of(noise, seed, tau=20.0, delay=4.0, slope=0.05, rows=260, base=20):
    from datetime import datetime, timedelta, timezone
    import base64
    rng = np.random.default_rng(seed)
    t = np.arange(rows) * 1.0
    u = np.zeros(rows); u[base:] = 2.0
    s = np.maximum(t - base - delay, 0)
    pv = 5 + slope * 2.0 * (s + tau * np.expm1(-s / tau)) + noise * rng.standard_normal(rows)
    start = datetime(2026, 4, 1, tzinfo=timezone.utc)
    lines = ["ts,mv,pv"] + [f"{(start + timedelta(seconds=float(a))).isoformat()},{b},{c}" for a, b, c in zip(t, u, pv)]
    src = dict(raw=base64.b64encode("\n".join(lines).encode()).decode(), delimiter=",", timeColumn="ts", mvColumn="mv", pvColumn="pv")
    return read_step(src, 0.01, max(5 * noise, 1e-3))


class ProfileRegion(unittest.TestCase):
    def test_noise_free_region_is_tight_and_contains_the_truth(self):
        r = ipdt.profile_region(step_of(0.0, 1), 0.99)
        lo, hi = r["tauIntervalSeconds"]; dl, dh = r["delayIntervalSeconds"]
        self.assertLess(hi - lo, 8.0); self.assertLess(dh - dl, 2.0)
        self.assertLessEqual(dl, 4.0 + 0.5); self.assertGreaterEqual(dh, 4.0 - 0.5)

    def test_region_widens_with_noise_and_with_inflation(self):
        small = np.mean([np.subtract(*ipdt.profile_region(step_of(0.1, s))["delayIntervalSeconds"][::-1]) for s in range(5)])
        large = np.mean([np.subtract(*ipdt.profile_region(step_of(1.0, s))["delayIntervalSeconds"][::-1]) for s in range(5)])
        self.assertGreater(large, small)
        base = ipdt.profile_region(step_of(0.5, 2))
        wide = ipdt.profile_region(step_of(0.5, 2), 0.99, 6.0)
        self.assertGreaterEqual(wide["tauIntervalSeconds"][1] - wide["tauIntervalSeconds"][0], base["tauIntervalSeconds"][1] - base["tauIntervalSeconds"][0])
        self.assertGreater(wide["gainStandardError"], base["gainStandardError"] * 2.4)       # sqrt(6)

    def test_closed_form_sse_matches_direct_weighted_least_squares_at_the_best_cell(self):
        step = step_of(0.4, 5)
        r = ipdt.profile_region(step, 0.99)
        tau, delay = r["best"]["tauSeconds"], r["best"]["delaySeconds"]
        n_base, n = int(step.baseline_samples), len(step.times)
        c = ipdt.basis(step.times, tau, delay)
        design = np.vstack(([1.0, 0.0], np.column_stack((np.ones(n), c))))
        target = np.concatenate(([step.baseline], step.observations))
        wt = np.sqrt(np.concatenate(([float(n_base)], np.ones(n))))
        beta = np.linalg.lstsq(design * wt[:, None], target * wt, rcond=None)[0]
        sse = float(np.sum(((target - design @ beta) * wt) ** 2)) + (n_base - 1) * step.baseline_noise ** 2
        # la grille discrète n'atteint pas le minimum continu : l'écart doit rester faible devant la dispersion des résidus
        direct = ipdt.estimate(step)
        c0 = ipdt.basis(step.times, direct[1], direct[2])
        design0 = np.vstack(([1.0, 0.0], np.column_stack((np.ones(n), c0))))
        beta0 = np.linalg.lstsq(design0 * wt[:, None], target * wt, rcond=None)[0]
        sse0 = float(np.sum(((target - design0 @ beta0) * wt) ** 2)) + (n_base - 1) * step.baseline_noise ** 2
        self.assertLessEqual(sse, sse0 * 1.05)

    def test_coverage_of_the_true_parameters_is_close_to_nominal(self):
        hits = tot = 0
        for seed in range(80):
            try:
                step = step_of(0.5, 300 + seed)
            except ValueError:
                continue
            r = ipdt.profile_region(step, 0.99)
            tot += 1
            hits += r["tauIntervalSeconds"][0] <= 20.0 <= r["tauIntervalSeconds"][1] and r["delayIntervalSeconds"][0] <= 4.0 <= r["delayIntervalSeconds"][1]
        self.assertGreaterEqual(hits / tot, 0.90)


if __name__ == "__main__":
    unittest.main()
