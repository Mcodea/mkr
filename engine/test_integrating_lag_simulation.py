import math
import unittest

import numpy as np
from scipy import signal

import pid_simulation
from fopdt_simulation import integrating_lag_step


class IntegratingLagSimulation(unittest.TestCase):
    def test_open_loop_step_matches_the_analytic_response_including_fractional_delay(self):
        gain, tau, delay, h = 0.05, 12.0, 3.3, 0.5                         # 3,3 s = 6,6 périodes : retard fractionnaire
        advance = integrating_lag_step(gain, tau, delay, h, 200.0)
        inputs, pv, worst = [], 0.0, 0.0
        for k in range(300):
            inputs.append(1.0)
            t = (k + 1) * h
            pv = advance(pv, inputs)
            shifted = max(t - delay, 0.0)
            exact = gain * (shifted - tau * (1 - math.exp(-shifted / tau)))
            worst = max(worst, abs(pv - exact))
        self.assertLess(worst, 1e-9)

    def request(self, **changes):
        base = dict(gain=0.02, tauSeconds=30.0, delaySeconds=0.0, controller=dict(kp=3.0, tiSeconds=120.0, tdSeconds=0.0, filterSeconds=0.0), sampleSeconds=0.06,
                    durationSeconds=300.0, setpoint=1.0, minimumMv=-1e9, maximumMv=1e9, disturbance=0.0, disturbanceAtSeconds=0.0, processKind="integrating_lag")
        base.update(changes)
        return base

    def test_closed_loop_pi_matches_the_exact_linear_response(self):
        # référence indépendante : boucle LTI sans retard (scipy), réponse indicielle en consigne
        out = pid_simulation.calculate(self.request())
        gain, tau, kp, ti = 0.02, 30.0, 3.0, 120.0
        controller_num, controller_den = [kp * ti, kp], [ti, 0.0]
        plant_num, plant_den = [gain], [tau, 1.0, 0.0]
        open_num, open_den = np.polymul(controller_num, plant_num), np.polymul(controller_den, plant_den)
        closed = signal.TransferFunction(open_num, np.polyadd(open_den, open_num))
        times = np.array([p["seconds"] for p in out["points"] if p["pv"] is not None])
        _, exact = signal.step(closed, T=times)
        simulated = np.array([p["pv"] for p in out["points"] if p["pv"] is not None])
        self.assertLess(float(np.max(np.abs(simulated - exact))), 0.01)       # PI discret (Euler arrière) contre PI continu : écart petit devant la consigne unitaire

    def test_payload_validation(self):
        with self.assertRaises(ValueError):
            pid_simulation.calculate(self.request(processKind="other"))
        with self.assertRaises(ValueError):
            pid_simulation.calculate(self.request(secondTauSeconds=5.0))
        historical = self.request(); del historical["processKind"]
        out = pid_simulation.calculate(historical)                                # sans processKind : FOPDT historique, inchangé
        self.assertIn("points", out)


if __name__ == "__main__":
    unittest.main()
