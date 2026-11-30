"""Stabilité exacte de la boucle échantillonnée : références analytiques, accord avec la forme polynomiale du wrapper (FOPDT + PI), accord avec une simulation temporelle INDÉPENDANTE
(PID complet avec dérivée filtrée, procédés intégrateurs), symétrie de signe, marginal = non stable."""
import math
import unittest

import numpy as np

import sampled_stability as ss
import tuning_recourse as tr


def independent_simulation(num, den, delay, h, kp, ti, td, tf, scheme, seconds=600.0, fine=100):
    """Boucle simulée avec un schéma INDÉPENDANT : procédé continu intégré en Euler fin (h/fine) avec retard par file, régulateur discret aux instants k h."""
    from scipy import signal
    a, b, c, _ = signal.tf2ss(np.atleast_1d(np.asarray(num, float)), np.asarray(den, float))
    dt = h / fine
    x = 0.1 * np.ones((a.shape[0], 1))                 # perturbation initiale : sans elle l'état nul reste nul et toute boucle paraît stable
    queue = [0.0] * int(round(delay / dt))
    integral = d_prev = e_prev = 0.0
    u = 0.0
    peak = 0.0
    for k in range(int(seconds / h)):
        y = float((c @ x).item())
        e = 0.0 - y
        if scheme == "forward_euler_integral":
            u = kp * e + integral + d_prev * 0.0
            integral_next = integral + (kp * h / ti) * e if math.isfinite(ti) else 0.0
        else:
            integral_next = integral + (kp * h / ti) * e if math.isfinite(ti) else 0.0
            u = kp * e + integral_next
        d = 0.0
        if td > 0:
            d = (tf / (tf + h)) * d_prev + (kp * td / (tf + h)) * (e - e_prev) if tf > 0 else kp * td * (e - e_prev) / h
            u += d
        integral, d_prev, e_prev = integral_next, d, e
        for _ in range(fine):
            queue.append(u)
            delayed = queue.pop(0)
            x = x + dt * (a @ x + b * delayed)
        peak = max(peak, abs(y))
        if peak > 1e6:
            return False
    tail = abs(float((c @ x).item()))
    return bool(peak < 1e3 and tail < 1e-2 * max(peak, 1e-9) + 1e-6)


class AnalyticTests(unittest.TestCase):
    def test_pure_integrator_with_proportional_control(self):
        for k, kp, expected in ((1.0, 0.5, 0.5), (1.0, 1.99, 0.99), (1.0, 2.01, 1.01), (-1.0, -0.5, 0.5), (-1.0, 0.5, 1.5)):
            self.assertAlmostEqual(ss.spectral_radius([k], [1.0, 0.0], 0.0, 1.0, kp, math.inf), expected, places=9)

    def test_one_sample_delay_integrator(self):
        for kk in (0.5, 0.9, 0.99):
            self.assertAlmostEqual(ss.spectral_radius([1.0], [1.0, 0.0], 1.0, 1.0, kk, math.inf), math.sqrt(kk), places=9)       # z^2 - z + K kp h = 0, |z| = sqrt(K kp h) si complexe
        self.assertGreater(ss.spectral_radius([1.0], [1.0, 0.0], 1.0, 1.0, 1.01, math.inf), 1.0)

    def test_marginal_is_not_stable(self):
        out = ss.analyze([1.0], [1.0, 0.0], 0.0, 1.0, dict(kp=2.0, tiSeconds=math.inf))
        self.assertFalse(out["stable"])
        self.assertAlmostEqual(out["spectralRadius"], 1.0, places=9)

    def test_sign_symmetry(self):
        a = ss.spectral_radius([2.0], [10.0, 1.0, 0.0], 3.3, 0.5, 0.4, 20.0, 2.0, 0.4)
        b = ss.spectral_radius([-2.0], [10.0, 1.0, 0.0], 3.3, 0.5, -0.4, 20.0, 2.0, 0.4)
        self.assertAlmostEqual(a, b, places=9)


class AgreementTests(unittest.TestCase):
    def test_agrees_with_the_polynomial_form_for_fopdt_with_pi(self):
        rng = np.random.default_rng(11)
        checked = 0
        for _ in range(150):
            tau, h = 10 ** rng.uniform(0, 2), 10 ** rng.uniform(-1.3, 0.3)
            delay = tau * 10 ** rng.uniform(-1.3, 0.5)
            gain = float(rng.choice([-1, 1])) * 10 ** rng.uniform(-1, 1)
            kp, ti = float(rng.choice([-1, 1])) * 10 ** rng.uniform(-1.5, 0.5) / abs(gain), tau * 10 ** rng.uniform(-1, 0.5)
            for scheme in ss.SCHEMES:
                radius = ss.spectral_radius([gain], [tau, 1.0], delay, h, kp, ti, 0.0, 0.0, scheme)
                if abs(radius - 1.0) < 1e-6:
                    continue
                self.assertEqual(radius < 1.0, tr.sampled_pi_stable(gain, tau, delay, h, kp, ti, scheme), (gain, tau, delay, h, kp, ti, scheme, radius))
                checked += 1
        self.assertGreater(checked, 250)

    def test_agrees_with_an_independent_time_simulation_for_full_pid_and_integrating_processes(self):
        cases = [
            ([2.0], [10.0, 1.0], 2.0, 0.5, 0.8, 10.0, 2.0, 0.5),            # FOPDT, PID filtré, stable
            ([2.0], [10.0, 1.0], 2.0, 0.5, 6.0, 4.0, 2.0, 0.5),             # gain excessif : instable
            ([0.05], [1.0, 0.0], 2.0, 0.5, 4.0, 32.0, 0.0, 0.0),            # intégrateur pur + PI SIMC : stable
            ([0.05], [1.0, 0.0], 2.0, 0.5, 40.0, 8.0, 0.0, 0.0),            # intégrateur pur : instable
            ([0.05], [5.0, 1.0, 0.0], 2.0, 0.5, 3.0, 30.0, 5.0, 1.0),       # IPDT + PID filtré
            ([0.05], [5.0, 1.0, 0.0], 2.0, 0.5, 30.0, 6.0, 5.0, 1.0),       # IPDT instable
            ([-0.05], [5.0, 1.0, 0.0], 2.3, 0.5, -3.0, 30.0, 5.0, 1.0),     # gain négatif, retard fractionnaire
        ]
        for num, den, delay, h, kp, ti, td, tf in cases:
            for scheme in ss.SCHEMES:
                radius = ss.spectral_radius(num, den, delay, h, kp, ti, td, tf, scheme)
                if abs(radius - 1.0) < 0.02:
                    continue
                self.assertEqual(radius < 1.0, independent_simulation(num, den, delay, h, kp, ti, td, tf, scheme), (num, den, delay, kp, ti, td, tf, scheme, radius))

    def test_inputs_are_validated(self):
        for bad in (dict(h=0.0), dict(delay=-1.0), dict(ti=0.0)):
            args = dict(num=[1.0], den=[1.0, 1.0], delay=1.0, h=0.5, kp=1.0, ti=5.0) | {k: v for k, v in bad.items()}
            with self.assertRaises(ValueError):
                ss.spectral_radius(args["num"], args["den"], args["delay"], args["h"], args["kp"], args["ti"])


if __name__ == "__main__":
    unittest.main()
