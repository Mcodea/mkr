"""Garde-fou du banc d'étude (erratum-politiques-banc.md) : les bancs F11 s'exécutent sous les politiques ADOPTÉES du moteur, malgré l'import de modules qui installent les politiques historiques."""
import sys
import unittest
from pathlib import Path

import fopdt
import validation_gate

BENCH = Path(__file__).resolve().parents[1] / "tests" / "reference" / "validation_study"


class BenchPolicies(unittest.TestCase):
    def test_f11_benches_run_under_adopted_policies(self):
        saved = (fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION)
        sys.path[:0] = [str(BENCH / "recourse"), str(BENCH)]
        try:
            import run_fitness7, run_fitness8                                      # noqa: E401  (l'import de run_factorial installe d'abord les politiques historiques)
            for module in (run_fitness7, run_fitness8):
                module.adopt_policies()
                self.assertEqual((fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS), ("effective_dof", True))
            self.assertEqual((run_fitness7.START, run_fitness8.START), (30000, 31000))
        finally:
            fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION = saved
            for name in ("run_fitness7", "run_fitness8"):
                sys.modules.pop(name, None)
            del sys.path[:2]

    def test_bench_tune_accepts_integrator_errors_without_time_constant(self):
        saved = (fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION)
        sys.path[:0] = [str(BENCH / "recourse"), str(BENCH)]
        try:
            import run_declared, run_factorial, run_families                       # noqa: E401
            report = dict(gain=0.02, delayIntervalSeconds=[5.0, 6.0], standardErrors=dict(gain=0.001, delaySeconds=0.3))
            for module in (run_factorial, run_declared, run_families):
                controller, reason, *_ = module.tune(report, "Integrateur", 1.0, None) if module is run_declared else module.tune(report, "Integrateur", 1.0)
                self.assertNotIn("recommend_error", str(reason))                    # aucun KeyError avalé en « erreur de réglage »
                self.assertIsNotNone(controller)
        finally:
            fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION = saved
            for name in ("run_declared", "run_factorial", "run_families"):
                sys.modules.pop(name, None)
            del sys.path[:2]

    def test_f28_benches_run_under_adopted_policies_including_the_bartlett_variance(self):
        """F28 : l'import de run_factorial installe RESIDUAL_VARIANCE = "fisher" ; les bancs F28 doivent le ramener à "bartlett" (et l'enregistrer)."""
        saved = (fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION)
        sys.path[:0] = [str(BENCH / "recourse"), str(BENCH)]
        try:
            import run_f28a, run_f28_common                                         # noqa: E401
            validation_gate.RESIDUAL_VARIANCE = "fisher"                            # état que laisse l'import historique de run_factorial
            run_f28_common.adopt_f28()
            self.assertEqual((fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE), ("effective_dof", True, "bartlett"))
            self.assertEqual((run_f28a.f.START, run_f28a.f.COUNT), (84000, 200))
        finally:
            fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION = saved
            for name in ("run_f28a", "run_f28_common"):
                sys.modules.pop(name, None)
            del sys.path[:2]

    def test_f31_benches_fix_and_record_the_noise_autocorrelation_option(self):
        """F31 : F31a = estimateur historique « raw », F31b = « marriott_pope » ; les deux sous les politiques adoptées de F28 (Bartlett, porte 1.2.0) ; mêmes indices."""
        saved = (fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION)
        sys.path[:0] = [str(BENCH / "recourse"), str(BENCH)]
        try:
            import run_f19                                                          # noqa: E401
            original_hooks = (run_f19.adopt, run_f19.job)                           # l'import des bancs F31 appelle install() qui les remplace : à restaurer (sinon fuite vers les autres tests)
            import run_f31a, run_f31b, run_f31_common                               # noqa: E401
            self.assertEqual((run_f31a.f.START, run_f31a.f.COUNT, run_f31b.f.START, run_f31b.f.COUNT), (92000, 100, 92000, 100))
            for mode in ("raw", "marriott_pope"):
                run_f31_common.install(mode)
                validation_gate.NOISE_AUTOCORRELATION = "marriott_pope" if mode == "raw" else "raw"     # état arbitraire laissé par un import
                run_f31_common.adopt_f31()
                self.assertEqual((validation_gate.NOISE_AUTOCORRELATION, validation_gate.RESIDUAL_VARIANCE, validation_gate.VERSION), (mode, "bartlett", validation_gate.VERSION))
        finally:
            fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION = saved
            if "run_f19" in sys.modules and "original_hooks" in locals():
                sys.modules["run_f19"].adopt, sys.modules["run_f19"].job = original_hooks
            for name in ("run_f31a", "run_f31b", "run_f31_common", "run_f28_common", "run_f26"):
                sys.modules.pop(name, None)
            del sys.path[:2]

    def test_f32_non_regression_benches_install_the_corrected_noise_profile_with_the_original_keys(self):
        """F32 : rejeu à l'identique de F23/F25/F21 sous K1 (marriott_pope) ; mêmes indices que les originaux."""
        saved = (fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION)
        sys.path[:0] = [str(BENCH / "recourse"), str(BENCH)]
        try:
            import run_f19                                                          # noqa: E401
            original_hooks = (run_f19.adopt, run_f19.job)
            names = ("START", "COUNT", "FAMILIES", "SNRS", "LENGTHS")
            original_constants = {n: getattr(run_f19, n) for n in names if hasattr(run_f19, n)}    # les bancs F23/F25/F32 fixent ces constantes de run_f19 à l'import : à restaurer
            original_build = run_f19.bench.build                                    # run_f25 remplace ce constructeur (bruit AR(0,9)) à l'import : à restaurer
            import run_f32a, run_f32b, run_f32c, run_f31_common                     # noqa: E401
            self.assertEqual(run_f31_common.MODE, "marriott_pope")
            self.assertIs(run_f19.adopt, run_f31_common.adopt_f31)
            run_f19.adopt()
            self.assertEqual((validation_gate.NOISE_AUTOCORRELATION, validation_gate.RESIDUAL_VARIANCE, validation_gate.VERSION), ("marriott_pope", "bartlett", validation_gate.VERSION))
            self.assertEqual((run_f32c.f.START, run_f32c.f.COUNT), (84000, 200))
        finally:
            fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION = saved
            if "run_f19" in sys.modules and "original_hooks" in locals():
                sys.modules["run_f19"].adopt, sys.modules["run_f19"].job = original_hooks
            if "run_f19" in sys.modules and "original_build" in locals():
                sys.modules["run_f19"].bench.build = original_build
            if "run_f19" in sys.modules and "original_constants" in locals():
                for n, v in original_constants.items():
                    setattr(sys.modules["run_f19"], n, v)
            for name in ("run_f32a", "run_f32b", "run_f32c", "run_f31_common", "run_f28_common", "run_f23", "run_f25"):
                sys.modules.pop(name, None)
            del sys.path[:2]

    def test_f33_bench_replays_f24_under_the_production_gate_with_the_original_keys(self):
        """F33 : rejeu de F24 sous l'état de production 1.3.0 (Bartlett + K1) ; mêmes indices que F24 ; p1 par objectif restauré."""
        saved = (fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION)
        sys.path[:0] = [str(BENCH / "recourse"), str(BENCH)]
        try:
            import run_f19                                                          # noqa: E401
            original = (run_f19.adopt, run_f19.job, run_f19.p1, run_f19.START, run_f19.COUNT)
            import run_f33, run_f31_common                                          # noqa: E401
            self.assertEqual((run_f19.START, run_f19.COUNT), (86000, 200))
            self.assertIs(run_f19.adopt, run_f31_common.adopt_f31)
            self.assertEqual(run_f31_common.MODE, "marriott_pope")
            run_f19.adopt()
            self.assertEqual((validation_gate.NOISE_AUTOCORRELATION, validation_gate.RESIDUAL_VARIANCE, validation_gate.VERSION), ("marriott_pope", "bartlett", "1.3.0"))
        finally:
            fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION = saved
            if "run_f19" in sys.modules and "original" in locals():
                module = sys.modules["run_f19"]
                module.adopt, module.job, module.p1, module.START, module.COUNT = original
            for name in ("run_f33", "run_f24", "run_f31_common", "run_f28_common"):
                sys.modules.pop(name, None)
            del sys.path[:2]

    def test_f34_bench_uses_ar1_noise_new_indices_and_the_production_gate(self):
        """F34 : bruit AR(1) 0,9 imposé au constructeur d'essais, indices neufs 93000-93199 (aucun recouvrement avec les bancs antérieurs), état de production 1.3.0 ; hooks restaurés."""
        saved = (fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION)
        sys.path[:0] = [str(BENCH / "recourse"), str(BENCH)]
        try:
            import run_f19                                                          # noqa: E401
            original = (run_f19.adopt, run_f19.job, run_f19.p1, run_f19.START, run_f19.COUNT, run_f19.SNRS, run_f19.bench.build)
            seen = []
            run_f19.bench.build = lambda family, length, snr, noise, index: seen.append(noise)
            import run_f34, run_f31_common                                          # noqa: E401
            self.assertEqual((run_f19.START, run_f19.COUNT, run_f19.SNRS), (93000, 200, (20, 50, 200)))
            run_f19.bench.build("I1", 2, 20, "white", 93000)
            self.assertEqual(seen, ["ar09"])
            self.assertEqual(run_f31_common.MODE, "marriott_pope")
            run_f19.adopt()
            self.assertEqual((validation_gate.NOISE_AUTOCORRELATION, validation_gate.RESIDUAL_VARIANCE, validation_gate.VERSION), ("marriott_pope", "bartlett", "1.3.0"))
        finally:
            fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION = saved
            if "run_f19" in sys.modules and "original" in locals():
                module = sys.modules["run_f19"]
                module.adopt, module.job, module.p1, module.START, module.COUNT, module.SNRS, module.bench.build = original
            for name in ("run_f34", "run_f24", "run_f31_common", "run_f28_common"):
                sys.modules.pop(name, None)
            del sys.path[:2]

    def test_f35_benches_cover_the_self_regulating_cells_with_new_indices_and_each_noise(self):
        """F35 : P2/P3/P6 x SNR 20/50/200 x L 3/5/8, indices neufs (94000 blanc, 95000 AR(1)), production 1.3.0 ; hooks restaurés."""
        saved = (fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION)
        sys.path[:0] = [str(BENCH / "recourse"), str(BENCH)]
        try:
            import run_f19                                                          # noqa: E401
            names = ("adopt", "job", "p1", "START", "COUNT", "FAMILIES", "SNRS", "LENGTHS")
            original = {n: getattr(run_f19, n) for n in names}
            original_build = run_f19.bench.build
            for module, start, noise in (("run_f35a", 94000, "white"), ("run_f35b", 95000, "ar09")):
                seen = []
                run_f19.bench.build = lambda family, length, snr, noise_, index, seen=seen: seen.append(noise_)
                __import__(module)
                self.assertEqual((run_f19.START, run_f19.COUNT, run_f19.FAMILIES, run_f19.SNRS, run_f19.LENGTHS), (start, 222, ("P2", "P3", "P6"), (20, 50, 200), (3, 5, 8)))
                run_f19.bench.build("P2", 3, 20, "white", start)
                self.assertEqual(seen, [noise if noise == "ar09" else "white"])
                run_f19.adopt()
                self.assertEqual((validation_gate.NOISE_AUTOCORRELATION, validation_gate.RESIDUAL_VARIANCE, validation_gate.VERSION), ("marriott_pope", "bartlett", "1.3.0"))
                run_f19.bench.build = original_build
                for n, v in original.items():
                    setattr(run_f19, n, v)
                for name in (module, "run_f24", "run_f31_common", "run_f28_common"):
                    sys.modules.pop(name, None)
        finally:
            fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION = saved
            if "run_f19" in sys.modules and "original" in locals():
                module = sys.modules["run_f19"]
                for n, v in original.items():
                    setattr(module, n, v)
                module.bench.build = original_build
            for name in ("run_f35a", "run_f35b", "run_f24", "run_f31_common", "run_f28_common"):
                sys.modules.pop(name, None)
            del sys.path[:2]

    def test_f36b_candidate_boxes_are_never_narrower_than_the_current_chain(self):
        """F36b : chaque candidat n'élargit la boîte qu'autour du nominal de la chaîne actuelle (jamais moins prudent) ; composante muette = charge utile identique."""
        saved = (fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION)
        sys.path[:0] = [str(BENCH / "recourse"), str(BENCH)]
        try:
            import run_f36b_common as common
            base = dict(family="SOPDT", gain=2.0, tauSeconds=10.0, delaySeconds=3.0, secondTauSeconds=4.0, sampleSeconds=0.5,
                        standardErrors=dict(gain=0.05, tauSeconds=0.4, delaySeconds=0.1), objective="balanced", derivativeFilterRatio=None, processVariationPercent=5.0, optimise=False)
            other = dict(base, gain=2.2, tauSeconds=11.0, delaySeconds=2.5, secondTauSeconds=3.0)
            widths = common._widths(base)
            self.assertEqual(common._enlarged(base, [None, None, None, None])["standardErrors"], dict(gain=widths[0] / 2, tauSeconds=widths[1] / 2, delaySeconds=widths[2] / 2))
            extra = common.envelope_extra(base, other)
            enlarged = common._enlarged(base, extra)
            new = common._widths(enlarged)
            for before, after in zip(widths[:3], new[:3]):
                self.assertGreaterEqual(after, before - 1e-12)
            self.assertGreaterEqual(new[0], abs(other["gain"] - base["gain"]) + common._widths(other)[0] - 1e-12)      # la boîte de M' est contenue autour du nominal de M
            self.assertEqual((enlarged["gain"], enlarged["tauSeconds"], enlarged["delaySeconds"]), (base["gain"], base["tauSeconds"], base["delaySeconds"]))
            self.assertIn("secondTauSeconds", enlarged["standardErrors"])
        finally:
            fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS, validation_gate.RESIDUAL_VARIANCE, validation_gate.NOISE_AUTOCORRELATION = saved
            for name in ("run_f36b_common",):
                sys.modules.pop(name, None)
            del sys.path[:2]

    def test_half_rule_bench_is_independent_of_the_policies(self):
        """F15 : la règle de la moitié IPDT est déterministe, sans ajustement ni porte : elle n'importe aucun module qui porte une politique (argument de la non-affectation par l'erratum)."""
        source = (BENCH / "recourse" / "run_half_rule.py").read_text(encoding="utf-8")
        for module in ("validation_gate", "fopdt", "family_comparison", "fitness", "identify"):
            self.assertNotIn("import " + module, source)
        self.assertNotIn("from " + "validation_gate", source)


if __name__ == "__main__":
    unittest.main()
