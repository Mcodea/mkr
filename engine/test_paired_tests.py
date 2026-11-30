import math
import unittest

import numpy as np
from scipy import stats

import paired_tests as pt


class PairedTests(unittest.TestCase):
    def test_long_run_variance_white_equals_variance_and_ar1_larger(self):
        rng = np.random.default_rng(1)
        white = rng.standard_normal(20000)
        self.assertAlmostEqual(pt.long_run_variance(white), 1.0, delta=0.1)
        phi = 0.5
        e = np.empty(20000); e[0] = rng.standard_normal()
        for i in range(1, 20000):
            e[i] = phi * e[i - 1] + rng.standard_normal()
        theory = 1 / (1 - phi) ** 2                          # variance de longue période d'un AR(1) de bruit unitaire
        self.assertAlmostEqual(pt.long_run_variance(e) / theory, 1.0, delta=0.25)

    def test_dm_matches_manual_computation(self):
        rng = np.random.default_rng(2)
        ea, eb = rng.standard_normal(200) * 1.3, rng.standard_normal(200)
        ok, info = pt.diebold_mariano_hln(ea, eb)
        d = ea ** 2 - eb ** 2
        manual = math.sqrt(199 / 200) * d.mean() / math.sqrt(pt.long_run_variance(d) / 200)
        self.assertAlmostEqual(info["statistic"], manual, places=12)
        self.assertEqual(ok, manual > stats.t.ppf(0.99, 199))
        self.assertTrue(ok)

    def test_clark_west_equals_dm_when_predictions_equal(self):
        rng = np.random.default_rng(3)
        ea, eb = rng.standard_normal(300), rng.standard_normal(300)
        p = rng.standard_normal(300)
        _, cw = pt.clark_west(ea, eb, p, p)
        d = ea ** 2 - eb ** 2
        self.assertAlmostEqual(cw["statistic"], d.mean() / math.sqrt(pt.long_run_variance(d) / 300), places=12)

    def test_nested_null_is_not_rejected_much_and_true_gain_is_detected(self):
        rng = np.random.default_rng(4)
        rejections = [0, 0]
        for _ in range(300):
            y = rng.standard_normal(150)
            noise_fit = rng.standard_normal(150) * 0.05                  # le modèle étendu ne diffère de A que par un petit bruit d'estimation
            ea, eb = y, y - noise_fit
            pa, pb = np.zeros(150), noise_fit
            rejections[0] += pt.clark_west(ea, eb, pa, pb)[0]
            rejections[1] += pt.diebold_mariano_hln(ea, eb)[0]
        self.assertLess(rejections[0] / 300, 0.05)
        self.assertLess(rejections[1] / 300, 0.05)
        x = rng.standard_normal(150)
        self.assertTrue(pt.clark_west(x + 1.0, x * 0.1, np.zeros(150), x * 0.9 + 1.0)[0])

    def test_zero_variance_never_decides(self):
        z = np.zeros(50)
        self.assertEqual(pt.diebold_mariano_hln(z, z), (False, None))


if __name__ == "__main__":
    unittest.main()
