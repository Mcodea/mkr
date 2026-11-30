import math
import unittest

import numpy as np
from scipy import stats

import tail_test as tt


def ar1(n, phi, sigma, rng):
    e = rng.standard_normal(n) * sigma * math.sqrt(1 - phi ** 2)
    x = np.zeros(n); x[0] = rng.standard_normal() * sigma
    for i in range(1, n):
        x[i] = phi * x[i - 1] + e[i]
    return x


class TailTest(unittest.TestCase):
    def test_slope_matches_numpy_and_classic_se(self):
        rng = np.random.default_rng(1)
        t = np.arange(80.0); y = 3 + 0.5 * t + rng.standard_normal(80)
        s, se = tt.slope(t, y, robust=False)
        res = stats.linregress(t, y)
        self.assertAlmostEqual(s, res.slope, places=10)
        self.assertAlmostEqual(se, res.stderr, places=10)

    def test_robust_se_equals_white_se_scale_for_white_noise(self):
        rng = np.random.default_rng(2)
        t = np.arange(400.0); ratios = []
        for _ in range(40):
            y = rng.standard_normal(400)
            ratios.append(tt.slope(t, y, True)[1] / tt.slope(t, y, False)[1])
        self.assertLess(abs(np.mean(ratios) - 1), 0.1)

    def test_robust_se_larger_under_positive_autocorrelation(self):
        # Référence indépendante : la variance de la pente MCO sous AR(1) est approx. celle du bruit blanc × (1+φ)/(1−φ) (grande taille) ; l'erreur-type HAC doit s'en approcher
        rng = np.random.default_rng(3)
        n, phi = 600, 0.8
        t = np.arange(float(n))
        empirical = np.std([tt.slope(t, ar1(n, phi, 1.0, rng), False)[0] for _ in range(1500)])
        classic = np.mean([tt.slope(t, ar1(n, phi, 1.0, rng), False)[1] for _ in range(100)])
        robust = np.mean([tt.slope(t, ar1(n, phi, 1.0, rng), True)[1] for _ in range(100)])
        self.assertLess(abs(robust - empirical), abs(classic - empirical))      # le robuste est plus près de la vérité (Monte-Carlo) que le classique

    def test_ramp_is_admissible_and_sign_symmetric(self):
        rng = np.random.default_rng(4)
        t = np.arange(0.0, 200.0); y = 0.3 * np.maximum(t - 5, 0) + 0.2 * rng.standard_normal(200)
        a = tt.integrating_evidence(t, y, 5.0, 1.0)
        b = tt.integrating_evidence(t, -y, 5.0, -1.0)
        self.assertEqual(a["state"], "admissible"); self.assertEqual(b["state"], "admissible")

    def test_settled_response_is_never_admissible(self):
        rng = np.random.default_rng(5)
        t = np.arange(0.0, 400.0); y = 4 * (1 - np.exp(-t / 10)) + 0.05 * rng.standard_normal(400)
        r = tt.integrating_evidence(t, y, 0.0, 1.0)
        self.assertNotEqual(r["state"], "admissible")

    def test_slowing_response_is_incompatible_and_noise_only_is_insufficient(self):
        rng = np.random.default_rng(6)
        t = np.arange(0.0, 400.0); y = 4 * (1 - np.exp(-t / 120)) + 0.01 * rng.standard_normal(400)
        self.assertEqual(tt.integrating_evidence(t, y, 0.0, 1.0)["state"], "incompatible")
        flat = 0.5 * rng.standard_normal(400)
        self.assertEqual(tt.integrating_evidence(t, flat, 0.0, 1.0)["state"], "insufficient_data")

    def test_no_slowdown_accepts_accelerating_integrator_with_lag_and_rejects_settling(self):
        rng = np.random.default_rng(7)
        t = np.arange(0.0, 400.0)
        lag = 0.05 * (t - 40 * (1 - np.exp(-t / 40))) + 0.05 * rng.standard_normal(400)          # K [t - tau (1 - e^{-t/tau})] : pente croissante
        self.assertEqual(tt.integrating_evidence(t, lag, 0.0, 1.0, rule="no_slowdown")["state"], "admissible")
        self.assertNotEqual(tt.integrating_evidence(t, lag, 0.0, 1.0, rule="equal_slopes")["state"], "admissible")     # la règle v1 le refusait : motif de la v2
        settling = 4 * (1 - np.exp(-t / 120)) + 0.01 * rng.standard_normal(400)
        self.assertEqual(tt.integrating_evidence(t, settling, 0.0, 1.0, rule="no_slowdown")["state"], "incompatible")
        self.assertEqual(tt.integrating_evidence(t, -lag, 0.0, -1.0, rule="no_slowdown")["state"], "admissible")

    def test_too_few_samples(self):
        t = np.arange(30.0)
        self.assertEqual(tt.integrating_evidence(t, t, 0.0, 1.0)["reason"], "too_few_samples")


if __name__ == "__main__":
    unittest.main()
