"""La décision reconstruite à l'analyse (analyze_recourse.decide, à partir des preuves enregistrées avec admissibleMs = 10) doit être IDENTIQUE à celle de tuning_recourse.calculate
appelé directement avec la même valeur de admissibleMs (sinon la calibration et la validation ne mesureraient pas le wrapper livré)."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import analyze_recourse as an  # noqa: E402
import evaluate  # noqa: E402
import fopdt  # noqa: E402
import study  # noqa: E402
import tuning_recourse  # noqa: E402


class EquivalenceTests(unittest.TestCase):
    def test_reconstructed_decision_equals_the_wrapper_decision(self):
        checked = 0
        for population, snr, index in (("P1", 50, 2500), ("P4", 20, 2501), ("P5", 200, 2502), ("P5", 50, 2503), ("P2", 200, 2504), ("P4", 50, 2505)):
            c = evaluate.build_case(population, snr, index)
            try:
                report = fopdt.identify(dict(training=c["source_t"], validation=c["source_v"], mvTolerance=1e-3 * study.AMPLITUDE, pvTolerance=3 * c["sigma"]))
            except ValueError:
                continue                                          # identification impossible : le wrapper n'est pas appelé (même exclusion que l'étude)
            checked += 1
            full = tuning_recourse.calculate(dict(report=report, sampleSeconds=c["ts"], objective="balanced", admissibleMs=10.0))
            row = dict(candidates=full["evidence"]["candidates"])
            for m in (1.2, 1.5, 1.7, 2.0, 10.0):
                direct = tuning_recourse.calculate(dict(report=report, sampleSeconds=c["ts"], objective="balanced", admissibleMs=m))
                expected = {"abstained": None, "requested": "A", "more_robust": "B"}[direct["step"]]
                self.assertEqual(an.decide(row, m), expected, (population, m))
        self.assertGreaterEqual(checked, 3)


if __name__ == "__main__":
    unittest.main()
