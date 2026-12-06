import math
import os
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
        saved = vg.RESIDUAL_VARIANCE
        vg.RESIDUAL_VARIANCE = "fisher"                                                    # politique historique 1.1.0 (F28) : assertions inchangées
        try:
            self.assertFalse(vg.residuals_exceed_noise(threshold - 1e-4, n_v, noise))
            self.assertTrue(vg.residuals_exceed_noise(threshold + 1e-4, n_v, noise))
        finally:
            vg.RESIDUAL_VARIANCE = saved

    def test_bartlett_threshold_matches_a_manual_computation_and_is_the_default(self):
        """F28 : variance de atanh(r1) sous AR(1) = (1/(n-3) + 1/(m-3)) / (1 - rho^2) (Bartlett 1946)."""
        self.assertEqual(vg.RESIDUAL_VARIANCE, "bartlett")
        self.assertEqual(vg.VERSION, "1.3.0")
        n_v, n_b, rho = 300, 200, 0.7
        threshold = math.tanh(math.atanh(rho) + 2.3263478740408408 * math.sqrt((1 / (n_v - 3) + 1 / (n_b - 3)) / (1 - rho ** 2)))
        noise = dict(lagOne=rho, samples=n_b)
        self.assertFalse(vg.residuals_exceed_noise(threshold - 1e-4, n_v, noise))
        self.assertTrue(vg.residuals_exceed_noise(threshold + 1e-4, n_v, noise))

    def test_bartlett_equals_fisher_for_uncorrelated_noise_and_is_never_stricter(self):
        saved = vg.RESIDUAL_VARIANCE
        try:
            for rho in (0.0, 0.3, -0.5, 0.9):
                for lag in (-0.2, 0.0, 0.1, 0.4, 0.95):
                    noise = dict(lagOne=rho, samples=150)
                    vg.RESIDUAL_VARIANCE = "fisher"
                    strict = vg.residuals_exceed_noise(lag, 250, noise)
                    vg.RESIDUAL_VARIANCE = "bartlett"
                    adopted = vg.residuals_exceed_noise(lag, 250, noise)
                    self.assertTrue(strict or not adopted)                                 # G2 n'ajoute jamais de rejet à G1
                    if rho == 0.0:
                        self.assertEqual(strict, adopted)
        finally:
            vg.RESIDUAL_VARIANCE = saved

    def test_historical_policies_select_the_fisher_variance_and_restore(self):
        import legacy_policies
        with legacy_policies.historical():
            self.assertEqual(vg.RESIDUAL_VARIANCE, "fisher")
        self.assertEqual(vg.RESIDUAL_VARIANCE, "bartlett")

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
                self.assertAlmostEqual(out["lagOne"], vg.corrected_autocorrelation(manual, out["samples"]), places=9)      # défaut 1.3.0 : estimateur corrigé du biais (K1)
                saved = vg.NOISE_AUTOCORRELATION
                vg.NOISE_AUTOCORRELATION = "raw"
                try:
                    self.assertAlmostEqual(vg.noise_profile(dict(training=a, validation=b, mvTolerance=0.01, pvTolerance=1.0))["lagOne"], manual, places=9)       # historique : autocorrélation empirique
                finally:
                    vg.NOISE_AUTOCORRELATION = saved


class NoiseAutocorrelationCorrection(unittest.TestCase):
    """F31 (protocole `protocole-correction-biais-profil-bruit-F31.md`) : K1 adopté par défaut en 1.3.0 (protocole F32) ; « raw » reste disponible (études historiques)."""

    def setUp(self):
        self.saved = vg.NOISE_AUTOCORRELATION

    def tearDown(self):
        vg.NOISE_AUTOCORRELATION = self.saved

    def test_default_is_the_corrected_estimator_and_raw_is_the_unchanged_one(self):
        import subprocess, sys                    # processus propre : un import de banc dans la suite complète installe les politiques historiques
        fresh = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, %r); import validation_gate as g; print(g.NOISE_AUTOCORRELATION, g.VERSION)" % os.path.dirname(os.path.abspath(__file__))], capture_output=True, text=True, check=True)
        self.assertEqual(fresh.stdout.split(), ["marriott_pope", "1.3.0"])
        vg.NOISE_AUTOCORRELATION = "marriott_pope"
        self.assertEqual(vg.corrected_autocorrelation(0.69, 40), 0.74 / 0.85)
        vg.NOISE_AUTOCORRELATION = "raw"
        for raw in (-0.4, 0.0, 0.69, 0.95):
            self.assertEqual(vg.corrected_autocorrelation(raw, 40), raw)

    def test_marriott_pope_matches_the_manual_inversion_and_is_clamped(self):
        vg.NOISE_AUTOCORRELATION = "marriott_pope"
        # n_p = 20 : (0.69 + 0.05) / (1 - 0.15) = 0.870588...
        self.assertAlmostEqual(vg.corrected_autocorrelation(0.69, 40), 0.74 / 0.85, places=12)
        self.assertAlmostEqual(vg.corrected_autocorrelation(0.0, 40), 0.05 / 0.85, places=12)
        self.assertEqual(vg.corrected_autocorrelation(0.99, 40), 0.999)
        self.assertEqual(vg.corrected_autocorrelation(-5.0, 40), -0.999)
        self.assertEqual(vg.corrected_autocorrelation(0.3, 6), 0.3)         # paliers trop courts : estimateur inchangé

    def test_the_correction_removes_the_small_sample_bias_in_simulation(self):
        rng = np.random.default_rng(7)

        def estimate(rho):
            lag = square = 0.0
            for _ in range(2):
                x = np.empty(20); x[0] = rng.normal()
                for i in range(1, 20):
                    x[i] = rho * x[i - 1] + math.sqrt(1 - rho * rho) * rng.normal()
                x -= x.mean()
                lag += float(np.sum(x[:-1] * x[1:])); square += float(np.sum(x * x))
            return lag / square

        for rho, tolerance in ((0.0, 0.03), (0.5, 0.05), (0.9, 0.09)):
            raw = np.array([estimate(rho) for _ in range(1500)])
            vg.NOISE_AUTOCORRELATION = "marriott_pope"
            corrected = np.array([vg.corrected_autocorrelation(v, 40) for v in raw])
            vg.NOISE_AUTOCORRELATION = "raw"
            self.assertLess(abs(corrected.mean() - rho), abs(raw.mean() - rho))
            self.assertLess(abs(corrected.mean() - rho), tolerance)
            if rho > 0.0:
                self.assertLess(raw.mean(), rho - 0.1)          # le biais mesuré en F30 (médiane 0,69 pour 0,9) existe bien

    def test_historical_policies_select_the_raw_estimator_and_restore(self):
        import legacy_policies
        vg.NOISE_AUTOCORRELATION = "marriott_pope"
        with legacy_policies.historical():
            self.assertEqual(vg.NOISE_AUTOCORRELATION, "raw")
        self.assertEqual(vg.NOISE_AUTOCORRELATION, "marriott_pope")


class DeclaredTolerance(unittest.TestCase):
    def report(self, rmse, lag, peak=10.0):
        return dict(validation=dict(rmse=rmse, residualLagOne=lag, samples=300, baseline=0.0, points=[dict(observed=peak), dict(observed=-peak / 2)]), warnings=[])

    def test_without_declaration_nothing_changes(self):
        self.assertEqual(vg.reasons(self.report(1.5, 0.6), CRITERIA), ["validation_rmse", "validation_residuals"])
        self.assertIsNone(vg.declared_tolerance(self.report(1.5, 0.6), None))

    def test_error_within_the_declared_variation_is_accepted_even_if_structured(self):
        # variation 20 % de l'amplitude 10 -> tolérance 2,0 : une RMSE de 1,5 et des résidus corrélés (erreur de structure) sont couverts par la déclaration
        self.assertEqual(vg.reasons(self.report(1.5, 0.6), CRITERIA, None, 0.20), [])
        self.assertAlmostEqual(vg.declared_tolerance(self.report(1.5, 0.6), 0.20), 2.0, places=12)

    def test_error_above_the_declared_variation_is_still_refused_and_blocking_warnings_remain(self):
        self.assertEqual(vg.reasons(self.report(2.5, 0.6), CRITERIA, None, 0.20), ["validation_rmse", "validation_residuals"])
        bad = self.report(1.5, 0.6); bad["warnings"] = ["parameter_bound"]
        self.assertEqual(vg.reasons(bad, CRITERIA, None, 0.20), ["parameter_bound"])

    def test_declaration_never_waives_the_noise_floor_rule(self):
        self.assertEqual(vg.reasons(self.report(0.5, 0.05), CRITERIA, None, 0.05), [])             # déjà acceptable sans déclaration
        self.assertEqual(vg.reasons(self.report(0.5, 0.6), CRITERIA, None, 0.01), ["validation_residuals"])    # tolérance 0,1 < RMSE : règle des résidus inchangée


if __name__ == "__main__":
    unittest.main()
