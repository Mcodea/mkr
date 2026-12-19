"""SCI-002/003: reproduce the short-delay Windows demo and exercise both sides of the SIMC limit."""
import base64
from datetime import datetime, timedelta
import math
import unittest

import fopdt
import pi_simulation
import pi_tuning


def trial(day, amplitude):
    # SaveStepAsync in Mkr.Smoke: distinct days, opposite steps, exactly 60 one-second samples.
    start = datetime(2026, 1, day)
    lines = ["timestamp;mv;pv"]
    for i in range(60):
        elapsed = max(i - 6.5, 0)
        pv = 8 - 3 * amplitude * (1 - math.exp(-elapsed / 4))
        stamp = (start + timedelta(seconds=i)).isoformat()
        lines.append(f"{stamp}Z;{amplitude if i >= 6 else 0};{pv:.17g}")
    raw = base64.b64encode(("\n".join(lines) + "\n").encode()).decode()
    return dict(raw=raw, delimiter=";", timeColumn="timestamp", mvColumn="mv", pvColumn="pv")


def compare(gain, tau, delay):
    model = dict(gain=gain, tauSeconds=tau, delaySeconds=delay)
    tuning = pi_tuning.calculate(dict(**model, responseSeconds=12))
    controllers = {name: {key: tuning[name][key] for key in ("kp", "tiSeconds")}
                   for name in ("imc", "simc")}
    runs = pi_simulation.calculate(dict(**model, **controllers, sampleSeconds=1, durationSeconds=120,
                                       setpoint=1, minimumMv=-5, maximumMv=5, disturbance=0,
                                       disturbanceAtSeconds=0))
    return controllers, runs


class PiComparisonScenario(unittest.TestCase):
    def test_short_delay_csv_to_displayed_indicators(self):
        fit = fopdt.identify(dict(training=trial(7, 2), validation=trial(8, -1.5),
                                  mvTolerance=0.01, pvTolerance=0.01))
        self.assertIn("delay_resolution", fit["warnings"])
        for key, expected in (("gain", -3), ("tauSeconds", 4), ("delaySeconds", 0.5)):
            self.assertAlmostEqual(fit[key], expected, delta=1e-6)
        settings, runs = compare(fit["gain"], fit["tauSeconds"], fit["delaySeconds"])
        self.assertEqual(settings["imc"], settings["simc"])
        self.assertAlmostEqual(settings["imc"]["kp"], -8 / 75, delta=1e-7)
        self.assertAlmostEqual(settings["imc"]["tiSeconds"], 4, delta=1e-6)
        self.assertIn("coarse_sample", runs["warnings"])
        self.assertEqual(runs["imc"], runs["simc"])
        run = runs["imc"]
        self.assertEqual(len(run["points"]), 121)
        self.assertEqual(format(run["iae"], ".4g"), "12.5")
        self.assertEqual(run["setpointResponse"]["overshootPv"], 0)
        self.assertEqual(run["setpointResponse"]["settlingSeconds"], 34)

    def test_at_limit_and_above_it(self):
        # With a common target of 12 s and a 0.5 s delay, the SIMC limit is 50 s.
        settings, runs = compare(-3, 50, 0.5)
        self.assertEqual(settings["imc"]["tiSeconds"], 50)
        self.assertEqual(settings["imc"], settings["simc"])
        self.assertEqual(runs["imc"], runs["simc"])

        settings, runs = compare(-3, 100, 0.5)
        self.assertEqual(settings["imc"]["tiSeconds"], 100)
        self.assertEqual(settings["simc"]["tiSeconds"], 50)
        # At t=1 s, same PV and proportional term. Only the integral of the first unit
        # error differs: (-8/3) * (1/50 - 1/100). No actuator limit on either command.
        for method in ("imc", "simc"):
            self.assertAlmostEqual(runs[method]["points"][0]["mv"], -8 / 3)
        delta = runs["simc"]["points"][1]["mv"] - runs["imc"]["points"][1]["mv"]
        self.assertAlmostEqual(delta, -2 / 75, delta=1e-12)
        self.assertNotEqual(runs["simc"]["points"][2]["pv"], runs["imc"]["points"][2]["pv"])
        self.assertNotEqual(runs["simc"]["iae"], runs["imc"]["iae"])
