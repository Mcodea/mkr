"""Étude F20 (D1 adopté) : jugement du réglage de l'intégrateur sur l'ensemble de modèles (région de profil IPDT). Tests déterministes, indépendants de l'étude."""
import sys
import unittest
from pathlib import Path

import fitness
import integrator_structure
import recommend as rec
import recommend_ipdt as ri
import sampled_stability as ss

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tests" / "reference" / "validation_study" / "recourse"))
sys.path.insert(0, str(HERE.parent / "tests" / "reference" / "validation_study"))

STRUCTURE = dict(basis="ipdt_profile_region_99", gain=0.002, tauSeconds=40.0, delaySeconds=10.0, gainStandardError=0.00005, tauIntervalSeconds=[5.0, 180.0], delayIntervalSeconds=[4.0, 22.0])
BASE = dict(family="Integrateur", gain=0.002, tauSeconds=None, delaySeconds=10.0, secondTauSeconds=None, sampleSeconds=2.0, standardErrors=dict(gain=0.00005, tauSeconds=0, delaySeconds=2.0),
            objective="balanced", derivativeFilterRatio=None, processVariationPercent=None, optimise=False)


def vertices(structure, variation):
    """Sommets de l'ensemble de modèles recalculés ICI, indépendamment de `recommend._structure_plants`."""
    v = 0.0 if variation is None else variation / 100.0
    half = max(2.0 * structure["gainStandardError"] / abs(structure["gain"]), v)
    out = []
    for g in (-1, 1):
        for t in (structure["tauIntervalSeconds"][0] * (1 - v), structure["tauIntervalSeconds"][1] * (1 + v)):
            for d in (max(structure["delayIntervalSeconds"][0] - v * structure["delaySeconds"], 0.0), structure["delayIntervalSeconds"][1] + v * structure["delaySeconds"]):
                out.append((structure["gain"] * (1 + g * half), t, d))
    return out


class ModelSet(unittest.TestCase):
    def test_without_structure_the_behaviour_is_unchanged_and_says_so(self):
        plan = rec.calculate(dict(BASE))
        self.assertIn("integrator_structure_not_assessed", plan["warnings"])
        self.assertFalse(plan["modelSetJudged"])

    def test_the_chosen_tuning_meets_the_limit_on_every_vertex_of_the_model_set(self):
        plan = rec.calculate(dict(BASE, structure=STRUCTURE))
        self.assertEqual(plan["decision"], "recommended")
        self.assertTrue(plan["modelSetJudged"])
        self.assertIn("robustness_judged_on_model_set", plan["warnings"])
        controller = plan["recommendation"]["controller"]
        for k, tau, delay in vertices(STRUCTURE, None):
            self.assertTrue(ss.analyze([k], [tau, 1.0, 0.0], delay, 2.0, controller)["stable"])
            peak = max(ss.sensitivity_peak([k], [tau, 1.0, 0.0], delay, 2.0, controller, scheme, 4000) for scheme in ss.SCHEMES)
            self.assertLessEqual(peak, rec.OBJECTIVES["balanced"] + 1e-9)

    def test_judging_on_the_model_set_never_speeds_the_loop_up(self):
        plain = rec.calculate(dict(BASE))
        judged = rec.calculate(dict(BASE, structure=STRUCTURE))
        self.assertGreater(judged["recommendation"]["responseSeconds"], plain["recommendation"]["responseSeconds"])         # une constante de temps non exclue ralentit le réglage
        narrow = dict(STRUCTURE, tauIntervalSeconds=[5.0, 8.0], delayIntervalSeconds=[8.0, 12.0])
        self.assertLessEqual(rec.calculate(dict(BASE, structure=narrow))["recommendation"]["responseSeconds"], judged["recommendation"]["responseSeconds"])

    def test_a_wider_lag_interval_can_only_slow_the_tuning_or_refuse_it(self):
        previous = 0.0
        for upper in (20.0, 60.0, 180.0, 600.0):
            plan = rec.calculate(dict(BASE, structure=dict(STRUCTURE, tauIntervalSeconds=[5.0, upper])))
            if plan["decision"] == "refused":
                break
            self.assertGreaterEqual(plan["recommendation"]["responseSeconds"], previous)
            previous = plan["recommendation"]["responseSeconds"]

    def test_an_unsettled_slope_is_refused_never_tuned(self):
        plan = rec.calculate(dict(BASE, structure=dict(STRUCTURE, gainStandardError=0.0011)))              # 2 SE >= le gain : la pente n'est pas établie
        self.assertEqual((plan["decision"], plan["reasons"]), ("refused", ["parameter_uncertainty_excludes_the_model"]))

    def test_optimisation_is_withheld_when_the_model_set_is_judged(self):
        plan = rec.calculate(dict(BASE, structure=STRUCTURE, optimise=True))
        self.assertIsNone(plan["optimized"])
        self.assertIsNone(plan["optimizedPid"])
        self.assertIn("optimisation_not_available_with_structure_uncertainty", plan["warnings"])

    def test_the_input_contract_is_strict(self):
        with self.assertRaises(ValueError):
            rec.calculate(dict(BASE, family="FOPDT", tauSeconds=10.0, structure=STRUCTURE))
        for broken in (dict(STRUCTURE, gain=0.0), dict(STRUCTURE, tauIntervalSeconds=[9.0, 3.0]), dict(STRUCTURE, extra=1), {k: v for k, v in STRUCTURE.items() if k != "basis"}, "x"):
            with self.assertRaises(ValueError):
                rec.calculate(dict(BASE, structure=broken))

    def test_the_estimated_variation_widens_the_model_set(self):
        plain = rec.calculate(dict(BASE, structure=STRUCTURE))
        widened = rec.calculate(dict(BASE, structure=STRUCTURE, processVariationPercent=15))
        self.assertTrue(widened["decision"] == "refused" or widened["recommendation"]["responseSeconds"] >= plain["recommendation"]["responseSeconds"])

    def test_the_guided_payload_carries_the_structure_only_for_the_integrator(self):
        report = dict(gain=0.002, delayIntervalSeconds=[9.0, 10.0], standardErrors=None, uncertainty=dict(equivalentStandardErrors=dict(gain=5e-5, tauSeconds=0.0, delaySeconds=2.0)), structure=STRUCTURE)
        self.assertEqual(fitness.guided_payload("Integrateur", report, 2.0, 0.05)["structure"], STRUCTURE)
        self.assertNotIn("structure", fitness.guided_payload("Integrateur", dict(report, structure=None), 2.0, None))
        self.assertTrue(rec.calculate(fitness.guided_payload("Integrateur", report, 2.0, 0.05))["modelSetJudged"])


class Publication(unittest.TestCase):
    def test_identify_publishes_the_model_set_or_an_explicit_warning(self):
        import integrator
        import run_orientation as ro
        import run_factorial3 as bench
        from study import AMPLITUDE
        plant, info, ts, sigma, source_t, source_v, horizon = bench.build("I2", 3, 50, "white", 83006)
        trials = dict(training=source_t, validation=source_v, mvTolerance=ro.MV_TOL, pvTolerance=3 * sigma)
        report = integrator.identify(trials)
        self.assertEqual(report["algorithmVersion"], "1.4.0")
        self.assertEqual(report["structure"], integrator_structure.structure(trials))
        if report["structure"] is None:
            self.assertIn("structure_unavailable", report["warnings"])
        original = integrator_structure.structure
        integrator_structure.structure = lambda payload: None
        try:
            self.assertIn("structure_unavailable", integrator.identify(trials)["warnings"])
        finally:
            integrator_structure.structure = original


class BenchEquivalence(unittest.TestCase):
    """Le moteur retrouve exactement le réglage du bras D1 évalué par F20 (mêmes cas, mêmes données)."""
    CASES = (("I2", 2, 50, 83006), ("I2", 2, 20, 83006), ("I1", 5, 50, 83000), ("I1", 8, 20, 83049))

    def test_engine_matches_the_study_bench_on_fixed_cases(self):
        import run_f20
        for case in self.CASES:
            run_f20.base.adopt()
            row = run_f20.run_case(*case)
            d0, d1 = row["D0"], row["D1"]
            self.assertEqual(d0.get("selected"), "Integrateur")
            plant, info, ts, sigma, source_t, source_v, horizon = run_f20.base.bench.build(*case[:3], "white", case[3])
            trials = dict(training=source_t, validation=source_v, mvTolerance=run_f20.ro.MV_TOL, pvTolerance=3 * sigma)
            import integrator
            report = integrator.identify(trials)
            plan = rec.calculate(fitness.guided_payload("Integrateur", report, ts, d0["estimatedVariation"]))
            if d1["outcome"] == "recommended":
                self.assertEqual(plan["decision"], "recommended", case)
                self.assertAlmostEqual(plan["recommendation"]["responseSeconds"], d1["responseSeconds"], places=6, msg=case)
            else:
                self.assertEqual(plan["decision"], "refused", case)


if __name__ == "__main__":
    unittest.main()
