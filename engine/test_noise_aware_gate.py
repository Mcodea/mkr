import math
import unittest

import numpy as np

import validation_gate as vg


def report(rmse, lag, samples=300):
    return dict(validation=dict(rmse=rmse, residualLagOne=lag, samples=samples, points=[dict(observed=1.0)]), warnings=[])


CRITERIA = dict(maximumRmse=1.0, maximumResidualLagOne=0.2)


class NoiseAwareGate(unittest.TestCase):
    def test_default_behaviour_is_unchanged_without_noise_profile(self):
        self.assertEqual(vg.reasons(report(0.5, 0.6), CRITERIA), ["validation_residuals"])
        self.assertEqual(vg.reasons(report(0.5, 0.1), CRITERIA), [])

    def test_residual_correlation_equal_to_the_noise_is_accepted_but_excess_is_rejected(self):
        noise = dict(lagOne=0.85, samples=200)
        self.assertEqual(vg.reasons(report(0.5, 0.86), CRITERIA, noise), [])                    # même corrélation que le bruit : pas d'erreur de structure
        self.assertEqual(vg.reasons(report(0.5, 0.99), CRITERIA, noise), ["validation_residuals"])   # nettement au-dessus : erreur de structure
        self.assertEqual(vg.reasons(report(0.5, -0.9), CRITERIA, noise), ["validation_residuals"])  # une anticorrélation forte n'est jamais excusée

    def test_white_bound_remains_a_sufficient_condition_and_indeterminate_lag_is_rejected(self):
        self.assertEqual(vg.reasons(report(0.5, 0.05), CRITERIA, dict(lagOne=0.9, samples=200)), [])
        self.assertEqual(vg.reasons(report(0.5, None), CRITERIA, dict(lagOne=0.9, samples=200)), ["validation_residuals"])

    def test_fisher_threshold_matches_a_manual_computation(self):
        n_v, n_b, rho = 300, 200, 0.7
        threshold = math.tanh(math.atanh(rho) + 2.3263478740408408 * math.sqrt(1 / (n_v - 3) + 1 / (n_b - 3)))
        noise = dict(lagOne=rho, samples=n_b)
        self.assertFalse(vg.residuals_exceed_noise(threshold - 1e-4, n_v, noise))
        self.assertTrue(vg.residuals_exceed_noise(threshold + 1e-4, n_v, noise))

    def test_noise_profile_needs_40_baseline_points_and_matches_the_sample_autocorrelation(self):
        import base64
        from datetime import datetime, timedelta, timezone
        rng = np.random.default_rng(5)

        def trial(day, step, base_rows, phi):
            e = np.zeros(base_rows + 150)
            for k in range(1, len(e)):
                e[k] = phi * e[k - 1] + rng.standard_normal() * 0.1
            t = np.arange(len(e)) * 1.0
            u = np.zeros(len(e)); u[base_rows:] = step
            pv = 10 + 2 * step * (1 - np.exp(-np.maximum(t - base_rows - 2, 0) / 10)) * (t >= base_rows + 2) + e
            start = datetime(2026, 4, day, tzinfo=timezone.utc)
            lines = ["ts,mv,pv"] + [f"{(start + timedelta(seconds=float(s))).isoformat()},{a},{b}" for s, a, b in zip(t, u, pv)]
            return dict(raw=base64.b64encode("\n".join(lines).encode()).decode(), delimiter=",", timeColumn="ts", mvColumn="mv", pvColumn="pv"), e[:base_rows]
        for rows, expected_none in ((15, True), (100, False)):
            (a, ea), (b, eb) = trial(1, 5.0, rows, 0.8), trial(2, -4.0, rows, 0.8)
            out = vg.noise_profile(dict(training=a, validation=b, mvTolerance=0.01, pvTolerance=1.0))
            self.assertEqual(out is None, expected_none)
            if out:
                manual = sum(np.dot(x[:-1] - x.mean(), x[1:] - x.mean()) for x in (ea, eb)) / sum(np.dot(x - x.mean(), x - x.mean()) for x in (ea, eb))
                self.assertAlmostEqual(out["lagOne"], manual, places=9)


if __name__ == "__main__":
    unittest.main()
