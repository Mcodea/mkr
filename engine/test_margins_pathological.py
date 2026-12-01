import time
import unittest

import recommend
import stability_margins as sm


class PathologicalTimeScales(unittest.TestCase):
    def test_long_delay_with_a_very_fast_corner_time_constant_is_fast(self):
        # régression F7 : un coin d'incertitude (tau 0,1 s, retard 280 s) faisait énumérer 4,5e5 croisements de phase (minutes)
        start = time.time()
        out = sm.analyze(14.68, [0.1], 280.0, 0.05, 100.0, 0.0, 0.0)
        self.assertLess(time.time() - start, 5.0)
        self.assertIn("nominal_unstable", out["warnings"])        # le gain 0,05 x 14,68 avec 280 s de retard sur 0,1 s est instable : le résultat reste physique
        self.assertLess(out["gainMargin"], 1.0)

    def test_the_recommendation_that_hung_returns_promptly(self):
        request = dict(family="FOPDT", gain=14.68021856921018, tauSeconds=534.616120817909, delaySeconds=92.29270147755929, secondTauSeconds=None, sampleSeconds=3.229,
                       standardErrors=dict(gain=3.8248870701377284, tauSeconds=267.2719094841672, delaySeconds=93.83541353903337), objective="balanced",
                       derivativeFilterRatio=None, processVariationPercent=None, optimise=False)
        start = time.time()
        out = recommend.calculate(request)
        self.assertLess(time.time() - start, 30.0)
        self.assertIn(out["decision"], ("recommended", "refused"))

    def test_moderate_case_matches_a_dense_sweep_reference(self):
        # référence indépendante : balayage dense du gain de boucle au croisement de phase -180 degrés
        import numpy as np
        gain, tau, delay, kp, ti = 2.0, 20.0, 5.0, 1.5, 30.0
        out = sm.analyze(gain, [tau], delay, kp, ti, 0.0, 0.0)
        w = np.logspace(-4, 1, 400000)
        s = 1j * w
        loop = kp * (1 + 1 / (ti * s)) * gain / (tau * s + 1) * np.exp(-s * delay)
        phase = np.unwrap(np.angle(loop))
        index = np.flatnonzero((phase[:-1] + np.pi) * (phase[1:] + np.pi) < 0)[0]
        reference = 1 / abs(loop[index])
        self.assertAlmostEqual(out["gainMargin"] / reference, 1.0, delta=1e-3)


if __name__ == "__main__":
    unittest.main()
