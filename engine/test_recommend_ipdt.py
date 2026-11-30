import math, unittest
import numpy as np
import recommend as rec
import recommend_ipdt as ri
import sampled_stability as ss

BASE = dict(family="IntegrateurInertie", gain=0.02, tauSeconds=30.0, delaySeconds=5.0, secondTauSeconds=None, sampleSeconds=1.0,
            standardErrors=dict(gain=0.001, tauSeconds=3.0, delaySeconds=0.5), objective="balanced", derivativeFilterRatio=None,
            processVariationPercent=None, optimise=False)


def time_domain_stable(gain, tau, delay, h, c, scheme, steps=60000):
    """Référence indépendante : boucle simulée au pas h (Euler sous-pas pour le procédé, retard multiple de h), PID filtré ; stable si la sortie reste bornée."""
    n = 40
    dt = h / n
    d = int(round(delay / dt))
    buf = [0.0] * (d + 1)
    y = v = 0.0       # y = sortie, v = vitesse (état de l'inertie : v' = (gain*u - v)/tau ; y' = v)
    integral = 0.0; previous = 0.0; deriv = 0.0
    r = 1.0
    peak = 0.0
    for k in range(steps):
        if k % n == 0:
            e = r - y
            alpha = c["filterSeconds"] / (c["filterSeconds"] + h) if c["filterSeconds"] > 0 else 0.0
            if scheme == "forward_euler_integral":
                u_int = integral; integral += c["kp"] * h / c["tiSeconds"] * e
            else:
                integral += c["kp"] * h / c["tiSeconds"] * e; u_int = integral
            deriv = alpha * deriv + (1 - alpha) * c["tdSeconds"] * c["kp"] * (e - previous) / h if c["tdSeconds"] > 0 else 0.0
            previous = e
            u = c["kp"] * e + u_int + deriv
        buf.append(u); delayed = buf.pop(0)
        v += dt * (gain * delayed - v) / tau
        y += dt * v
        peak = max(peak, abs(y))
        if peak > 1e6:
            return False
    return abs(y - 1.0) < 0.05


class RecommendIpdt(unittest.TestCase):
    def test_simc_formulas_against_published_rule(self):
        # Skogestad 2003, tableau 1 : Kc = 1/(k'(τc+θ)), τI = 4(τc+θ), τD = τ (série) ; conversion série -> idéale vérifiée à la main
        k, tau, theta, tauc = 0.02, 30.0, 5.0, 12.0
        c, reduced = ri.simc(k, tau, theta, tauc, 10.0)
        kc, ti = 1 / (k * (tauc + theta)), 4 * (tauc + theta)
        self.assertIsNone(reduced)
        self.assertAlmostEqual(c["kp"], kc * (ti + tau) / ti, places=12)
        self.assertAlmostEqual(c["tiSeconds"], ti + tau, places=12)
        self.assertAlmostEqual(c["tdSeconds"], ti * tau / (ti + tau), places=12)
        # produit Kp*Ti idéal = Kc*TI_série*(1+tau/TI) ... : identité des deux formes
        self.assertAlmostEqual(c["kp"] * c["tiSeconds"], kc * ti * (1 + tau / ti) ** 2, places=9)

    def test_half_rule_when_lag_below_delay(self):
        c, reduced = ri.simc(0.02, 2.0, 5.0, 10.0)
        self.assertEqual(c["structure"], "PI")
        self.assertEqual(reduced["kind"], "pure_integrator")
        self.assertAlmostEqual(c["kp"], 1 / (0.02 * (10.0 + 6.0)), places=12)
        self.assertAlmostEqual(c["tiSeconds"], 4 * 16.0, places=12)

    def test_sign_mirror(self):
        a, b = rec.calculate(BASE), rec.calculate({**BASE, "gain": -0.02})
        self.assertEqual(a["decision"], "recommended"); self.assertEqual(b["decision"], "recommended")
        ca, cb = a["recommendation"]["controller"], b["recommendation"]["controller"]
        self.assertAlmostEqual(ca["kp"], -cb["kp"], places=12)
        self.assertAlmostEqual(ca["tiSeconds"], cb["tiSeconds"], places=12)
        self.assertAlmostEqual(a["recommendation"]["sampledWorstPeakSensitivity"], b["recommendation"]["sampledWorstPeakSensitivity"], places=9)

    def test_objective_ordering_and_limits(self):
        multiples = {}
        for objective in ("robust", "balanced", "performance"):
            out = rec.calculate({**BASE, "objective": objective})
            self.assertEqual(out["decision"], "recommended")
            self.assertLessEqual(out["recommendation"]["sampledWorstPeakSensitivity"], rec.OBJECTIVES[objective] + 1e-9)
            self.assertTrue(out["recommendation"]["stableOnAllCorners"])
            multiples[objective] = out["recommendation"]["multipleOfEffectiveDelay"]
        self.assertGreaterEqual(multiples["robust"], multiples["balanced"])
        self.assertGreaterEqual(multiples["balanced"], multiples["performance"])

    def test_more_uncertainty_never_faster(self):
        small = rec.calculate(BASE)["recommendation"]["multipleOfEffectiveDelay"]
        large = rec.calculate({**BASE, "standardErrors": dict(gain=0.001, tauSeconds=3.0, delaySeconds=3.0)})["recommendation"]["multipleOfEffectiveDelay"]
        self.assertGreaterEqual(large, small)

    def test_refusal_when_box_contains_zero_gain_or_zero_lag(self):
        out = rec.calculate({**BASE, "standardErrors": dict(gain=0.02, tauSeconds=3.0, delaySeconds=0.5)})
        self.assertEqual(out["decision"], "refused"); self.assertIn("parameter_uncertainty_excludes_the_model", out["reasons"])
        out = rec.calculate({**BASE, "tauSeconds": 2.0})              # τ ± 6 : inertie non établie
        self.assertEqual(out["decision"], "refused")

    def test_recommendation_stable_in_independent_time_domain_simulation(self):
        out = rec.calculate({**BASE, "standardErrors": dict(gain=0.0005, tauSeconds=1.0, delaySeconds=0.2)})
        c = out["recommendation"]["controller"]
        for scheme in ss.SCHEMES:
            self.assertTrue(time_domain_stable(0.02, 30.0, 5.0, 1.0, c, scheme), scheme)

    def test_no_tuning_on_the_nominal_model_alone(self):
        out = rec.calculate({**BASE, "standardErrors": None})
        self.assertEqual((out["decision"], out["reasons"]), ("refused", ["uncertainty_not_quantified"]))
        self.assertTrue(out["actions"])
        declared = rec.calculate({**BASE, "standardErrors": None, "processVariationPercent": 10})          # une variation déclarée borne l'incertitude : le réglage redevient possible
        self.assertEqual(declared["decision"], "recommended")

    def test_closed_loop_performance_matches_the_exact_linear_response(self):
        # référence indépendante : boucle LTI sans retard, réponse indicielle exacte (scipy.signal) du PI en série avec K/(s(τs+1))
        from scipy import signal
        gain, tau = 0.02, 30.0
        c = dict(kp=3.0, tiSeconds=120.0, tdSeconds=0.0, filterSeconds=0.0)
        perf = rec.closed_loop_performance(gain, 1.0, None, 0.0, c, integrating=True, inertia=tau)
        num_c, den_c = [c["kp"] * c["tiSeconds"], c["kp"]], [c["tiSeconds"], 0.0]                         # kp (1 + 1/(Ti s))
        plant_num, plant_den = [gain], [tau, 1.0, 0.0]
        open_num, open_den = np.polymul(num_c, plant_num), np.polymul(den_c, plant_den)
        closed = signal.TransferFunction(open_num, np.polyadd(open_den, open_num))
        t = np.linspace(0, perf["horizonSeconds"], 200001)
        _, y = signal.step(closed, T=t)
        iae = float(np.trapezoid(np.abs(1 - y), t))
        self.assertAlmostEqual(perf["setpointStep"]["iae"] / iae, 1.0, delta=0.02)
        self.assertGreater(perf["setpointStep"]["overshootPercent"], 0.0)

    def test_recommendation_carries_a_simulated_performance(self):
        out = rec.calculate(BASE)
        self.assertIn("recommended", out["performance"])
        self.assertTrue(out["performance"]["recommended"]["curves"]["setpoint"]["seconds"])

    def test_unsupported_second_pole_rejected(self):
        with self.assertRaises(ValueError):
            rec.calculate({**BASE, "secondTauSeconds": 3.0})

    def test_exact_stability_rejects_aggressive_controller(self):
        aggressive = dict(kp=50.0, tiSeconds=2.0, tdSeconds=0.0, filterSeconds=0.0)
        stable, worst = ri._judge(aggressive, [("nominal", 0.02, 30.0, 5.0, None)], 1.0, 800)
        self.assertFalse(stable)
        self.assertFalse(time_domain_stable(0.02, 30.0, 5.0, 1.0, aggressive, "backward_euler_integral", steps=30000))


if __name__ == "__main__":
    unittest.main()
