"""Orientation avant l'identification : deux dimensions indépendantes, preuve positive d'autorégulation, indéterminé honnête, mode déclaré."""
import base64
import json
import math
import unittest
from datetime import datetime, timedelta, timezone

import numpy as np

import mkr_engine
import trial_orientation as to

MV_TOL = 5e-3


def make(kind="self", noise=0.05, seed=1, rows=400, ts=1.0, base_rows=20, step=5.0, tau=20.0, delay=3.0, slope=0.05, gain=2.0, mv_noise=0.0, mv_drift=0.0, mode=None, base_drift=0.0):
    rng = np.random.default_rng(seed)
    t = np.arange(rows) * ts
    u = np.zeros(rows); u[base_rows:] = step
    u = u + mv_noise * rng.standard_normal(rows) + mv_drift * np.maximum(t - base_rows * ts, 0.0)
    x = np.maximum(t - base_rows * ts - delay, 0.0)
    clean = slope * step * x if kind == "integrating" else gain * step * (1 - np.exp(-x / tau))
    pv = 50 + clean + noise * rng.standard_normal(rows) + base_drift * np.minimum(t, base_rows * ts) / max(base_rows * ts, 1)
    start = datetime(2026, 4, 1, tzinfo=timezone.utc)
    header = "timestamp,mv,pv" + (",MANUAL" if mode is not None else "")
    lines = [header] + [f"{(start + timedelta(seconds=float(s))).isoformat(timespec='microseconds')},{float(a)!r},{float(b)!r}" + (f",{mode(k)}" if mode is not None else "") for k, (s, a, b) in enumerate(zip(t, u, pv))]
    return dict(raw=base64.b64encode("\n".join(lines).encode()).decode(), delimiter=",", timeColumn="timestamp", mvColumn="mv", pvColumn="pv")


def orient(**kw):
    # politique v2 (bloquante) : le comportement d'origine reste testé tel quel ; la politique v3 adoptée (défaut) a ses propres tests ci-dessous
    return to.orient(dict(trial=make(**kw), mvTolerance=MV_TOL, policy="v2"))


class OrientationTests(unittest.TestCase):
    def test_settled_open_loop_first_order(self):
        out = orient(noise=0.05)
        self.assertEqual((out["acquisition"]["mode"], out["acquisition"]["proof"]), ("open_loop", "probable"))
        self.assertEqual((out["dynamics"]["category"], out["dynamics"]["reason"]), ("self_regulating", "settled_tail"))
        self.assertEqual(out["families"]["plausible"], ["FOPDT", "SOPDT"])
        self.assertTrue(out["adequacy"]["excitationSufficient"])

    def test_a_non_significant_slope_is_never_proof_of_self_regulation(self):
        # intégrateur à pente faible devant le bruit : la pente du dernier quart n'est pas significative, MAIS rien n'établit un plateau
        for seed in range(20):
            out = orient(kind="integrating", noise=4.0, slope=0.01, seed=seed, rows=200)
            self.assertNotEqual(out["dynamics"]["category"], "self_regulating", (seed, out["dynamics"]))
        for seed in range(20):                                        # première ordre bruité : la dérive bornée n'est pas assez petite
            out = orient(noise=3.0, seed=seed)
            self.assertNotEqual(out["dynamics"]["category"], "self_regulating", (seed, out["dynamics"]))

    def test_no_response_yet_is_undetermined(self):
        out = orient(delay=900.0, rows=400)                           # temps mort plus long que l'essai : la mesure n'a pas encore bougé
        self.assertEqual((out["dynamics"]["category"], out["dynamics"]["reason"]), ("undetermined", "no_significant_response"))
        self.assertEqual(out["families"]["plausible"], [])
        self.assertIn("apply_a_larger_step_or_wait_longer", out["families"]["advice"])

    def test_unsettled_slow_process_is_undetermined_and_asks_for_a_longer_trial(self):
        out = orient(tau=300.0, rows=120, noise=0.05)
        self.assertNotEqual(out["dynamics"]["category"], "self_regulating")
        if out["dynamics"]["category"] == "integrating":              # pente encore constante : l'intégrateur n'est PAS imposé, le premier ordre lent reste plausible
            self.assertIn("FOPDT", out["families"]["plausible"])
            self.assertIn("extend_the_trial_to_confirm", out["families"]["advice"])
        else:
            self.assertEqual(out["families"]["plausible"], [])

    def test_ramp_is_integrating(self):
        out = orient(kind="integrating", noise=0.1)
        self.assertEqual(out["dynamics"]["category"], "integrating")
        self.assertEqual(out["families"]["plausible"], ["Integrateur", "FOPDT"])
        self.assertEqual(out["families"]["primary"], "Integrateur")

    def test_closed_loop_response_never_tells_the_process_dynamics(self):
        out = orient(mv_drift=0.003, noise=0.05)                     # la commande dérive après le changement : pas un échelon net
        self.assertEqual((out["acquisition"]["mode"], out["acquisition"]["proof"]), ("closed_loop", "possible"))
        self.assertEqual(out["dynamics"]["category"], "undetermined")
        self.assertEqual(out["dynamics"]["reason"], "closed_loop_response_reflects_the_loop")
        self.assertEqual(out["families"]["plausible"], [])

    def test_the_declared_mode_column_wins_and_the_two_dimensions_stay_independent(self):
        manual = orient(mode=lambda k: 1)
        auto = orient(mode=lambda k: 1 if k < 100 else 0)
        self.assertEqual((manual["acquisition"]["mode"], manual["acquisition"]["proof"]), ("open_loop", "declared"))
        self.assertEqual((auto["acquisition"]["mode"], auto["acquisition"]["proof"]), ("closed_loop", "declared"))
        self.assertEqual(auto["dynamics"]["category"], "undetermined")           # automatique déclaré : la dynamique du procédé n'est pas lisible

    def test_a_drifting_baseline_blocks_the_conclusion(self):
        out = orient(base_drift=2.0, noise=0.05, seed=2)
        self.assertEqual(out["dynamics"]["reason"], "baseline_not_stationary")
        self.assertEqual(out["dynamics"]["category"], "undetermined")

    def test_no_step_is_reported_not_raised(self):
        flat = make()
        raw = base64.b64decode(flat["raw"]).decode().splitlines()
        rows = [raw[0]] + [",".join(line.split(",")[:1] + ["0.0"] + line.split(",")[2:]) for line in raw[1:]]
        out = to.orient(dict(trial=dict(flat, raw=base64.b64encode("\n".join(rows).encode()).decode()), mvTolerance=MV_TOL))
        self.assertEqual((out["acquisition"]["mode"], out["dynamics"]["reason"]), ("undetermined", "no_clean_step"))

    def test_inputs_are_validated_and_the_operation_is_served(self):
        with self.assertRaises(ValueError):
            to.orient(dict(trial=make()))
        request = dict(version=1, requestId="t", operation="orient_trial", payload=dict(trial=make(), mvTolerance=MV_TOL))
        self.assertEqual(mkr_engine.respond(json.dumps(request).encode("utf-8"))["result"]["acquisition"]["mode"], "open_loop")


class PolicyV3Tests(unittest.TestCase):
    """Protocole F3 : l'orientation est une AIDE ; la politique v2 reste le défaut."""

    def v3(self, **kw):
        return to.orient(dict(trial=make(**kw), mvTolerance=MV_TOL, policy="v3"))

    def test_default_policy_is_v3_and_policy_is_validated(self):
        self.assertEqual(to.orient(dict(trial=make(noise=0.05), mvTolerance=MV_TOL))["policy"], "v3")
        self.assertEqual(orient(noise=0.05)["policy"], "v2")
        with self.assertRaises(ValueError):
            to.orient(dict(trial=make(), mvTolerance=MV_TOL, policy="v9"))

    def test_v3_integrating_includes_the_lag_family_and_keeps_proof_levels(self):
        out = self.v3(kind="integrating", noise=0.05)
        self.assertEqual(out["dynamics"]["category"], "integrating")
        self.assertEqual(out["families"]["plausible"], ["Integrateur", "IntegrateurInertie", "FOPDT"])

    def test_v3_settled_process_is_never_called_integrating_even_under_correlated_noise(self):
        rng = np.random.default_rng(11)
        wrong = 0
        for seed in range(40):
            src = make(noise=0.05, seed=seed)
            raw = base64.b64decode(src["raw"]).decode().splitlines()
            ar = np.zeros(len(raw) - 1)
            for k in range(1, len(ar)):
                ar[k] = 0.9 * ar[k - 1] + 0.05 * math.sqrt(1 - 0.81) * 4 * rng.standard_normal()
            lines = [raw[0]] + [",".join(l.split(",")[:2] + [str(float(l.split(",")[2]) + ar[k])]) for k, l in enumerate(raw[1:])]
            out = to.orient(dict(trial=dict(src, raw=base64.b64encode("\n".join(lines).encode()).decode()), mvTolerance=MV_TOL, policy="v3"))
            wrong += out["dynamics"]["category"] == "integrating"
        self.assertLessEqual(wrong, 1)

    def test_v3_undetermined_open_loop_examines_all_families_without_declaring_the_dynamics(self):
        out = self.v3(kind="integrating", noise=4.0, slope=0.01, rows=200, seed=3)
        if out["dynamics"]["category"] == "undetermined":
            self.assertEqual(out["families"]["plausible"], ["Integrateur", "FOPDT", "IntegrateurInertie", "SOPDT"])
            self.assertTrue(out["families"]["examinedBecauseUndetermined"])
        self.assertNotEqual(out["dynamics"]["category"], "self_regulating")

    def test_v3_closed_loop_still_proposes_no_step_family(self):
        out = self.v3(mode=lambda k: 0)
        self.assertEqual(out["acquisition"]["mode"], "closed_loop")
        self.assertEqual(out["families"]["plausible"], [])


if __name__ == "__main__":
    unittest.main()
