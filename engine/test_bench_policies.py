"""Garde-fou du banc d'étude (erratum-politiques-banc.md) : les bancs F11 s'exécutent sous les politiques ADOPTÉES du moteur, malgré l'import de modules qui installent les politiques historiques."""
import sys
import unittest
from pathlib import Path

import fopdt
import validation_gate

BENCH = Path(__file__).resolve().parents[1] / "tests" / "reference" / "validation_study"


class BenchPolicies(unittest.TestCase):
    def test_f11_benches_run_under_adopted_policies(self):
        saved = (fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS)
        sys.path[:0] = [str(BENCH / "recourse"), str(BENCH)]
        try:
            import run_fitness7, run_fitness8                                      # noqa: E401  (l'import de run_factorial installe d'abord les politiques historiques)
            for module in (run_fitness7, run_fitness8):
                module.adopt_policies()
                self.assertEqual((fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS), ("effective_dof", True))
            self.assertEqual((run_fitness7.START, run_fitness8.START), (30000, 31000))
        finally:
            fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS = saved
            for name in ("run_fitness7", "run_fitness8"):
                sys.modules.pop(name, None)
            del sys.path[:2]

    def test_bench_tune_accepts_integrator_errors_without_time_constant(self):
        saved = (fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS)
        sys.path[:0] = [str(BENCH / "recourse"), str(BENCH)]
        try:
            import run_declared, run_factorial, run_families                       # noqa: E401
            report = dict(gain=0.02, delayIntervalSeconds=[5.0, 6.0], standardErrors=dict(gain=0.001, delaySeconds=0.3))
            for module in (run_factorial, run_declared, run_families):
                controller, reason, *_ = module.tune(report, "Integrateur", 1.0, None) if module is run_declared else module.tune(report, "Integrateur", 1.0)
                self.assertNotIn("recommend_error", str(reason))                    # aucun KeyError avalé en « erreur de réglage »
                self.assertIsNotNone(controller)
        finally:
            fopdt.COLORED_NOISE_POLICY, validation_gate.NOISE_AWARE_RESIDUALS = saved
            for name in ("run_declared", "run_factorial", "run_families"):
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
