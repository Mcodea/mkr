import unittest

import fitness


def report(rmse, peak=10.0, gain=2.0, tau=20.0, delay=3.0):
    return dict(validation=dict(rmse=rmse, baseline=0.0, points=[dict(observed=peak), dict(observed=-peak / 2)]), gain=gain, tauSeconds=tau, delaySeconds=delay,
                delayIntervalSeconds=[delay, delay + 0.5], secondTauSeconds=None, standardErrors=dict(gain=0.02, tauSeconds=0.4, delaySeconds=0.1), warnings=[])


class Fitness(unittest.TestCase):
    def test_relative_error_is_measured_not_declared(self):
        self.assertAlmostEqual(fitness.relative_error(report(1.5)), 0.15, places=12)
        self.assertIsNone(fitness.relative_error(report(1.0, peak=0.0)))

    def test_states_distinguish_missing_data_from_model_error(self):
        self.assertEqual(fitness.assess("FOPDT", report(0.1), [], 1.0)["state"], "compatible")
        blocked = fitness.assess("FOPDT", report(1.5), ["validation_rmse", "parameter_bound"], 1.0)
        self.assertEqual(blocked["state"], "insufficient_data")
        self.assertIn("parameter_bound", blocked["reason"])

    def test_small_measured_error_is_fit_for_control_and_a_large_one_is_not(self):
        small = fitness.assess("FOPDT", report(0.8), ["validation_rmse", "validation_residuals"], 1.0)        # 8 % de la réponse
        self.assertEqual(small["state"], "fit_for_control")
        self.assertAlmostEqual(small["estimatedVariation"], 0.08, places=12)
        huge = fitness.assess("FOPDT", report(6.0), ["validation_rmse"], 1.0)                                  # 60 % : hors du domaine du réglage guidé
        self.assertEqual((huge["state"], huge["reason"]), ("unfit", "model_error_too_large"))

    def test_the_upper_limit_emerges_from_the_existence_of_a_robust_tuning(self):
        # la faisabilité est monotone en la variation : une fois infaisable, toujours infaisable (la limite haute est celle de la faisabilité OU, à défaut, le domaine 0,5 du réglage guidé)
        feasible = [fitness.assess("FOPDT", report(10.0 * e), ["validation_rmse"], 1.0)["state"] == "fit_for_control" for e in (0.02, 0.1, 0.2, 0.3, 0.4, 0.49)]
        self.assertTrue(feasible[0])
        self.assertTrue(all(a or not b for a, b in zip(feasible, feasible[1:])))
        self.assertFalse(fitness.assess("FOPDT", report(10.0 * 0.51), ["validation_rmse"], 1.0)["state"] == "fit_for_control")      # au-delà du domaine : jamais apte

    def test_variation_between_independent_trials_raises_the_estimate_and_missing_swap_is_insufficient_data(self):
        base = report(0.3)                                                    # ε = 3 %
        steady = fitness.assess("FOPDT", base, ["validation_rmse"], 1.0, swapped=report(0.3, gain=2.02, tau=20.2))
        self.assertAlmostEqual(steady["estimatedVariation"], 0.03, places=2)                      # écarts de 1 % : l'erreur de validation domine
        drift = fitness.assess("FOPDT", base, ["validation_rmse"], 1.0, swapped=report(0.3, gain=1.0))                 # gain divisé par deux entre les essais
        self.assertAlmostEqual(drift["estimatedVariation"], 2 / 3, places=12)
        self.assertEqual((drift["state"], drift["reason"]), ("unfit", "model_error_too_large"))
        self.assertEqual(fitness.assess("FOPDT", base, ["validation_rmse"], 1.0, swapped={})["reason"], "inter_trial_variation_unavailable")
        self.assertAlmostEqual(fitness.inter_trial_variation(dict(gain=3.0), dict(gain=1.0)), 1.0, places=12)               # intégrateur : gain seul

    def test_variation_can_be_estimated_for_compatible_families_too(self):
        base = report(0.3)
        plain = fitness.assess("FOPDT", base, [], 1.0)
        self.assertIsNone(plain["estimatedVariation"])                                              # comportement inchangé par défaut
        rated = fitness.assess("FOPDT", base, [], 1.0, swapped=report(0.3, gain=2.02), estimate_compatible=True)
        self.assertEqual(rated["state"], "compatible")
        self.assertAlmostEqual(rated["estimatedVariation"], 0.03, places=2)
        drift = fitness.assess("FOPDT", base, [], 1.0, swapped=report(0.3, gain=0.5), estimate_compatible=True)       # écart de gain de 120 % entre essais
        self.assertEqual((drift["state"], drift["reason"]), ("unfit", "model_error_too_large"))
        unknown = fitness.assess("FOPDT", base, [], 1.0, swapped={}, estimate_compatible=True)
        self.assertEqual((unknown["state"], unknown["estimatedVariation"]), ("compatible", None))

    def test_estimation_failures_are_explicit_never_silent(self):
        base = report(0.3)
        none_swapped = fitness.assess("FOPDT", base, [], 1.0, swapped={}, estimate_compatible=True)
        self.assertEqual((none_swapped["state"], none_swapped["estimationFailure"]), ("compatible", "no_swapped_fit"))
        no_response = fitness.assess("FOPDT", report(0.3, peak=0.0), [], 1.0, swapped=report(0.3), estimate_compatible=True)
        self.assertEqual(no_response["estimationFailure"], "no_validation_response")
        ok = fitness.assess("FOPDT", base, [], 1.0, swapped=report(0.3, gain=2.02), estimate_compatible=True)
        self.assertNotIn("estimationFailure", ok)

    def test_gain_sign_change_between_independent_trials_is_never_robust(self):
        base = report(0.3, gain=2.0)
        flipped = report(0.3, gain=-2.0)                                  # |gain| identique : l'ancien calcul (valeurs absolues) y voyait une variation nulle
        self.assertTrue(fitness.sign_inconsistent(base, flipped))
        self.assertIsNone(fitness.inter_trial_variation(base, flipped))
        for compatible in (True, False):
            rejection = [] if compatible else ["validation_rmse"]
            out = fitness.assess("FOPDT", base, rejection, 1.0, swapped=flipped, estimate_compatible=True)
            self.assertEqual((out["state"], out["reason"]), ("unfit", "gain_sign_inconsistent_between_trials"))
        self.assertFalse(fitness.sign_inconsistent(base, report(0.3, gain=1.5)))
        self.assertFalse(fitness.sign_inconsistent(dict(gain=None), flipped))

    def test_integrator_standard_errors_have_no_time_constant_and_never_crash_the_payload(self):
        """Défaut du banc/du moteur d'étude (erratum-harnais-integrateur.md) : l'intégrateur publie (gain, retard) ; exiger tauSeconds levait KeyError (et, dans `assess`, un faux « tuning_unavailable »)."""
        rep = dict(report(0.3), tauSeconds=None, secondTauSeconds=None, standardErrors=dict(gain=0.001, delaySeconds=0.3))
        payload = fitness.guided_payload("Integrateur", rep, 1.0, 0.1)
        self.assertEqual(payload["standardErrors"], dict(gain=0.001, tauSeconds=0.0, delaySeconds=0.3))
        self.assertIsNone(payload["tauSeconds"])

    def test_ipdt_without_standard_errors_never_receives_the_estimated_variation(self):
        # erratum F19 : la variation estimée ne remplace pas l'incertitude de paramètres absente de l'IPDT (politique W8-IPDT)
        bare = dict(report(0.3), standardErrors=None)
        compatible = fitness.assess("IntegrateurInertie", bare, [], 1.0, swapped=report(0.3, gain=2.02), estimate_compatible=True)
        self.assertEqual((compatible["state"], compatible["estimatedVariation"]), ("compatible", None))
        refused = fitness.assess("IntegrateurInertie", bare, ["validation_rmse"], 1.0, swapped=report(0.3, gain=2.02))
        self.assertEqual((refused["state"], refused["estimatedVariation"], refused["reason"]), ("insufficient_data", None, "ipdt_requires_parameter_uncertainty"))
        quantified = fitness.assess("IntegrateurInertie", report(0.3), [], 1.0, swapped=report(0.3, gain=2.02), estimate_compatible=True)       # avec erreurs-types : inchangé
        self.assertEqual(quantified["state"], "compatible")
        self.assertIsNotNone(quantified["estimatedVariation"])
        other = fitness.assess("FOPDT", bare, [], 1.0, swapped=report(0.3, gain=2.02), estimate_compatible=True)                                      # autres familles : inchangé
        self.assertIsNotNone(other["estimatedVariation"])

    def test_select_keeps_the_simplest_usable_family(self):
        reports = dict(FOPDT=report(0.5), SOPDT=report(0.4))
        out = fitness.select(["FOPDT", "SOPDT"], reports, dict(FOPDT=dict(state="fit_for_control"), SOPDT=dict(state="insufficient_data")))
        self.assertEqual(out, "FOPDT")
        self.assertIsNone(fitness.select(["FOPDT"], reports, dict(FOPDT=dict(state="unfit"))))


if __name__ == "__main__":
    unittest.main()
