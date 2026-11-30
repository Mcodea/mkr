import math
import unittest

import numpy as np

import fopdt
import integrator
import test_integrator as T


class ColoredNoisePolicy(unittest.TestCase):
    def tearDown(self):
        fopdt.COLORED_NOISE_POLICY = "effective_dof"

    def test_default_policy_is_the_adopted_effective_dof_and_white_remains_available(self):
        self.assertEqual(fopdt.COLORED_NOISE_POLICY, "effective_dof")
        fopdt.COLORED_NOISE_POLICY = "white"
        self.assertEqual(fopdt.autocorrelation_inflation(0.9), 1.0)
        self.assertEqual(fopdt.blocking_warnings(["correlated_residuals"]), {"correlated_residuals"})

    def test_inflation_is_bretherton_formula_with_cap_and_never_deflates(self):
        fopdt.COLORED_NOISE_POLICY = "effective_dof"
        self.assertAlmostEqual(fopdt.autocorrelation_inflation(0.5), 3.0, places=12)               # (1 + .5)/(1 - .5)
        self.assertAlmostEqual(fopdt.autocorrelation_inflation(0.99), 39.0, places=9)             # borné à 0,95 : 1,95/0,05
        for lag in (None, 0.0, -0.7):
            self.assertEqual(fopdt.autocorrelation_inflation(lag), 1.0)
        self.assertEqual(fopdt.blocking_warnings(["correlated_residuals", "delay_onset_uncertainty"]), set())
        self.assertEqual(fopdt.blocking_warnings(["correlated_residuals", "parameter_bound"]), {"parameter_bound"})

    def test_errors_are_scaled_by_the_square_root_of_the_inflation(self):
        fopdt.COLORED_NOISE_POLICY = "effective_dof"
        out = fopdt.inflate_errors(dict(gain=0.1, tauSeconds=2.0, delaySeconds=0.5), 0.5)
        self.assertAlmostEqual(out["gain"], 0.1 * math.sqrt(3.0), places=12)
        self.assertIsNone(fopdt.inflate_errors(None, 0.5))

    def test_profile_interval_widens_with_inflation_and_equals_the_white_one_at_one(self):
        step = T.ProfileIntervalTests().step(0.4, 3)
        white = integrator.profile_interval(step, 0.99, 1.0)
        colored = integrator.profile_interval(step, 0.99, 4.0)
        self.assertEqual(integrator.profile_interval(step, 0.99), white)
        self.assertLessEqual(colored[0], white[0]); self.assertGreaterEqual(colored[1], white[1])
        self.assertGreater(colored[3], white[3] * 1.9)              # erreur-type de pente multipliée par sqrt(4)


if __name__ == "__main__":
    unittest.main()
