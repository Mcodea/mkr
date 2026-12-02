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


if __name__ == "__main__":
    unittest.main()
