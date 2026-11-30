"""La vérité complète évalue le PID entier : un PID avec dérivée n'est pas confondu avec son PI, et la stabilité exacte concorde avec la simulation temporelle sur les cas nets."""
import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))

import plants  # noqa: E402
import truth3  # noqa: E402


class FullControllerTests(unittest.TestCase):
    def test_derivative_and_filter_change_the_verdict(self):
        plant = plants.sopdt(1.0, 20.0, 15.0, 2.0)
        ts = 0.5
        pi = dict(kp=1.5, tiSeconds=30.0, tdSeconds=0.0, filterSeconds=0.0)
        pid = dict(kp=1.5, tiSeconds=30.0, tdSeconds=12.0, filterSeconds=1.2)
        a, b = truth3.full_behaviour(plant, ts, pi), truth3.full_behaviour(plant, ts, pid)
        self.assertNotAlmostEqual(a["ms"], b["ms"], places=3)          # la dérivée est bien évaluée
        self.assertNotEqual(a["spectral_radius"], b["spectral_radius"])

    def test_integrating_plants_are_assessed_exactly(self):
        ipdt = plants.Plant(0.05, (1.0,), (5.0, 1.0, 0.0), 2.0)
        good = truth3.full_behaviour(ipdt, 0.5, dict(kp=3.0, tiSeconds=30.0, tdSeconds=5.0, filterSeconds=1.0))
        bad = truth3.full_behaviour(ipdt, 0.5, dict(kp=30.0, tiSeconds=6.0, tdSeconds=5.0, filterSeconds=1.0))
        self.assertTrue(good["exact_stable"] and not truth3.inept(good, 3.0))
        self.assertFalse(bad["exact_stable"])
        self.assertTrue(truth3.inept(bad))

    def test_gain_is_part_of_the_transfer_function(self):
        stable = truth3.full_behaviour(plants.fopdt(1.0, 10.0, 2.0), 0.5, dict(kp=1.0, tiSeconds=10.0))
        high = truth3.full_behaviour(plants.fopdt(40.0, 10.0, 2.0), 0.5, dict(kp=1.0, tiSeconds=10.0))      # même régulateur, procédé 40 fois plus gourmand : instable
        self.assertTrue(stable["exact_stable"])
        self.assertFalse(high["exact_stable"])

    def test_invalid_controller_is_inept(self):
        self.assertTrue(truth3.inept(truth3.full_behaviour(plants.fopdt(1.0, 10.0, 2.0), 0.5, dict(kp=1.0, tiSeconds=None))))


if __name__ == "__main__":
    unittest.main()
