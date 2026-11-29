"""Tests de la vérité de l'étude du wrapper : le masque de stabilité de la frontière doit concorder avec le critère de Nyquist de l'étude (truth.nyquist_stable)."""
import sys
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))

import plants  # noqa: E402
import truth  # noqa: E402
import truth2  # noqa: E402


class FrontierTests(unittest.TestCase):
    def test_stability_mask_agrees_with_nyquist(self):
        agree = total = 0
        for plant, ts in ((plants.fopdt(2.0, 10.0, 3.0), 0.2), (plants.fopdt(-1.0, 20.0, 15.0), 0.4), (plants.sopdt(1.5, 30.0, 5.0, 4.0), 0.6)):
            ms, ki, stable = truth2.frontier(plant, ts)
            scale = abs(plant.denominator[0]) if len(plant.denominator) == 2 else truth2.time_scale(plant)
            rng = np.random.default_rng(5)
            for _ in range(40):
                i, j = int(rng.integers(0, 40)), int(rng.integers(0, 30))
                kp = (1 if plant.gain > 0 else -1) * truth2.GRID_KC[i] / abs(plant.gain)
                ti = truth2.GRID_TI[j] * (scale + plant.delay)
                nyq, _ = truth.nyquist_stable(plant, ts, kp, ti)
                if nyq is None:
                    continue
                total += 1
                agree += bool(stable[i, j]) == bool(nyq)
        self.assertGreater(total, 60)
        self.assertGreaterEqual(agree / total, 0.97, (agree, total))

    def test_efficiency_is_at_most_one_and_uses_only_stable_loops(self):
        plant, ts = plants.fopdt(1.0, 4.3, 2.5), 0.1
        ms, ki, stable = truth2.frontier(plant, ts)
        self.assertFalse(stable[28, 0])                              # l'optimum « Ms seul » de la v1 était instable (Ms = 1,54 mais Nyquist instable)
        best = float(ki[(ms <= 1.7) & stable].max())
        self.assertEqual(truth2.efficiency(ms, ki, stable, best, 1.7), 1.0)
        self.assertLess(truth2.efficiency(ms, ki, stable, best / 4, 1.7), 0.3)


if __name__ == "__main__":
    unittest.main()
