"""F13 (protocole-second-pole-SOPDT-F13.md) : propagation de l'incertitude du second pôle SOPDT dans la boîte d'incertitude du réglage guidé. Tests déterministes."""
import unittest

import recommend
from recommend import calculate
from test_recommend import request

THREE = dict(gain=0.05, tauSeconds=2.0, delaySeconds=1.0)


def sopdt(second_error=None, **changes):
    errors = dict(THREE) if second_error is None else dict(THREE, secondTauSeconds=second_error)
    return request(family="SOPDT", secondTauSeconds=15.0, standardErrors=errors, **changes)


class SecondPole(unittest.TestCase):
    def test_box_has_sixteen_corners_with_the_fourth_error_and_eight_without(self):
        three, _ = recommend._corners(2.0, 40.0, 10.0, 15.0, THREE)
        four, quantified = recommend._corners(2.0, 40.0, 10.0, 15.0, dict(THREE, secondTauSeconds=1.5))
        self.assertTrue(quantified)
        self.assertEqual((len(three), len(four)), (9, 17))
        self.assertEqual({p[4] for p in three}, {15.0})                                  # historique : τ2 fixe
        self.assertEqual(sorted({round(p[4], 9) for p in four}), [12.0, 15.0, 18.0])        # τ2 ± COVERAGE·SE
        self.assertTrue(all(p[4] <= p[2] for p in four))                                   # τ2 ≤ τ1 sur chaque coin

    def test_second_tau_is_capped_by_the_slow_one_on_every_corner(self):
        plants, _ = recommend._corners(2.0, 20.0, 10.0, 19.0, dict(THREE, tauSeconds=1.0, secondTauSeconds=2.0))
        self.assertTrue(all(p[4] <= p[2] + 1e-12 for p in plants))

    def test_second_pole_not_established_excludes_the_model(self):
        result = calculate(sopdt(second_error=8.0))                                       # 15 − 2·8 < 0
        self.assertEqual(result["decision"], "refused")
        self.assertIn("parameter_uncertainty_excludes_the_model", result["reasons"])

    def test_note_is_kept_without_the_fourth_error_and_removed_with_it(self):
        self.assertIn("second_pole_uncertainty_not_propagated", calculate(sopdt())["warnings"])
        self.assertNotIn("second_pole_uncertainty_not_propagated", calculate(sopdt(second_error=0.5))["warnings"])

    def test_historical_three_key_decision_is_unchanged(self):
        a, b = calculate(sopdt()), calculate(request(family="SOPDT", secondTauSeconds=15.0))
        self.assertEqual(a["decision"], "recommended")
        self.assertEqual(a["recommendation"]["controller"], calculate(sopdt(second_error=None))["recommendation"]["controller"])
        self.assertEqual(b["decision"], "recommended")

    def test_a_larger_second_pole_error_can_only_slow_or_refuse(self):
        worst = []
        for se in (0.0, 0.5, 1.0, 2.0, 3.0):
            result = calculate(sopdt(second_error=se))
            worst.append(result["recommendation"]["responseSeconds"] if result["decision"] == "recommended" else float("inf"))
        self.assertTrue(all(a <= b + 1e-9 for a, b in zip(worst, worst[1:])), worst)

    def test_fourth_key_is_refused_outside_sopdt_and_unknown_keys_still_refused(self):
        with self.assertRaises(ValueError):
            calculate(request(standardErrors=dict(THREE, secondTauSeconds=1.0)))
        with self.assertRaises(ValueError):
            calculate(sopdt(second_error=-1.0))
        with self.assertRaises(ValueError):
            calculate(request(family="SOPDT", secondTauSeconds=15.0, standardErrors=dict(THREE, extra=1.0)))

    def test_variation_applies_to_the_second_pole_only_with_its_error(self):
        with_four = recommend._corners(2.0, 40.0, 10.0, 15.0, dict(THREE, secondTauSeconds=0.0), 10.0)[0]
        without = recommend._corners(2.0, 40.0, 10.0, 15.0, THREE, 10.0)[0]
        self.assertGreater(len({round(p[4], 9) for p in with_four}), 1)
        self.assertEqual({p[4] for p in without}, {15.0})

    def test_vertex_judgement_limit_is_always_stated_when_quantified_and_never_otherwise(self):
        """F14 : le pire cas n'est pas démontré se trouver à un sommet de la boîte ; la limite est publiée avec toute recommandation quantifiée."""
        self.assertIn("robustness_judged_on_box_vertices", calculate(sopdt())["warnings"])
        self.assertIn("robustness_judged_on_box_vertices", calculate(request())["warnings"])
        unquantified = calculate(request(standardErrors=None))
        self.assertNotIn("robustness_judged_on_box_vertices", unquantified["warnings"])
        self.assertIn("uncertainty_not_quantified", unquantified["warnings"])


if __name__ == "__main__":
    unittest.main()
