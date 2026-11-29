"""Classification de la réponse indicielle : cas nets, essai trop court, bruit, entrées."""
import base64
import json
import unittest
from datetime import datetime, timedelta, timezone

import numpy as np

import mkr_engine
import response_class as rc


def trial(kind, noise, seed, rows=400, ts=1.0, base_rows=20, step=5.0, tau=20.0, delay=3.0, slope=0.05):
    rng = np.random.default_rng(seed)
    t = np.arange(rows) * ts
    u = np.zeros(rows); u[base_rows:] = step
    x = np.maximum(t - base_rows * ts - delay, 0.0)
    clean = (slope * step * x) if kind == "integrating" else (2.0 * step * (1 - np.exp(-x / tau)))
    pv = 50 + clean + noise * rng.standard_normal(rows)
    start = datetime(2026, 4, 1, tzinfo=timezone.utc)
    lines = ["timestamp,mv,pv"] + [f"{(start + timedelta(seconds=float(s))).isoformat(timespec='microseconds')},{float(a)!r},{float(b)!r}" for s, a, b in zip(t, u, pv)]
    return dict(raw=base64.b64encode("\n".join(lines).encode()).decode(), delimiter=",", timeColumn="timestamp", mvColumn="mv", pvColumn="pv")


class ClassifyTests(unittest.TestCase):
    def run_one(self, kind, **kw):
        return rc.classify(dict(trial=trial(kind, **kw), mvTolerance=5e-3))

    def test_settled_first_order_is_self_regulating(self):
        for seed in range(5):
            self.assertEqual(self.run_one("self", noise=0.1, seed=seed)["category"], "self_regulating", seed)

    def test_ramp_is_integrating(self):
        for seed in range(5):
            out = self.run_one("integrating", noise=0.1, seed=seed)
            self.assertEqual(out["category"], "integrating", (seed, out))
            self.assertEqual(out["reason"], "constant_slope")

    def test_a_short_unsettled_first_order_is_never_called_integrating(self):
        for seed in range(10):
            out = self.run_one("self", noise=0.05, seed=seed, rows=90, tau=60.0)          # 70 s de réponse pour tau = 60 s : pente qui décroît
            self.assertNotEqual(out["category"], "integrating", (seed, out))

    def test_too_few_samples_is_undetermined(self):
        out = rc.classify(dict(trial=trial("self", 0.1, 1, rows=45), mvTolerance=5e-3))
        self.assertEqual((out["category"], out["reason"]), ("undetermined", "too_few_samples"))

    def test_the_slope_sign_does_not_matter(self):
        out = self.run_one("integrating", noise=0.1, seed=3, slope=-0.05)
        self.assertEqual(out["category"], "integrating")

    def test_inputs_are_validated_and_the_operation_is_served(self):
        with self.assertRaises(ValueError):
            rc.classify(dict(trial=trial("self", 0.1, 1)))
        request = dict(version=1, requestId="t", operation="classify_response", payload=dict(trial=trial("self", 0.1, 1), mvTolerance=5e-3))
        self.assertEqual(mkr_engine.respond(json.dumps(request).encode("utf-8"))["result"]["category"], "self_regulating")


if __name__ == "__main__":
    unittest.main()
