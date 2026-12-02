"""Comparaison automatique de familles plausibles : mêmes règles que compare_models généralisées, familles non applicables rejetées sans masquer les défauts de données."""
import base64
import json
import unittest
from datetime import datetime, timedelta, timezone

import numpy as np

import family_comparison as fc
import mkr_engine


def trial(kind, step, day, noise=0.02, seed=1, rows=300, ts=1.0, base_rows=20, tau=15.0, delay=3.0, slope=0.04, gain=2.0):
    rng = np.random.default_rng(seed)
    t = np.arange(rows) * ts
    u = np.zeros(rows); u[base_rows:] = step
    x = np.maximum(t - base_rows * ts - delay, 0.0)
    clean = slope * step * x if kind == "integrating" else gain * step * (1 - np.exp(-x / tau)) * (t >= base_rows * ts + delay)
    pv = 50 + clean + noise * rng.standard_normal(rows)
    start = datetime(2026, 4, day, tzinfo=timezone.utc)
    lines = ["timestamp,mv,pv"] + [f"{(start + timedelta(seconds=float(s))).isoformat(timespec='microseconds')},{float(a)!r},{float(b)!r}" for s, a, b in zip(t, u, pv)]
    return dict(raw=base64.b64encode("\n".join(lines).encode()).decode(), delimiter=",", timeColumn="timestamp", mvColumn="mv", pvColumn="pv")


def payload(kind, families, **kw):
    return dict(trials=dict(training=trial(kind, 5.0, 1, seed=3, **kw), validation=trial(kind, -6.0, 2, seed=4, **kw), mvTolerance=5e-3, pvTolerance=0.1),
                families=families, maximumRmse=0.2, maximumResidualLagOne=0.5)


class FamilyComparisonTests(unittest.TestCase):
    def test_integrating_data_selects_the_lowest_order_acceptable_family(self):
        out = fc.compare(payload("integrating", ["Integrateur", "FOPDT"]))
        self.assertEqual(out["selected"], "Integrateur")
        self.assertIsNotNone(out["report"])

    def test_a_settled_process_rejects_the_integrator_as_not_applicable_and_keeps_the_others(self):
        out = fc.compare(payload("self", ["Integrateur", "FOPDT", "SOPDT"]))
        self.assertEqual(out["candidates"]["Integrateur"]["rejectionReasons"], ["not_applicable:fit_integrator_tail_incompatible"])      # démontré : la réponse ralentit, incompatible avec un intégrateur
        self.assertEqual(out["candidates"]["Integrateur"]["evidence"]["state"], "incompatible")
        self.assertEqual(out["selected"], "FOPDT")
        self.assertIn(out["decision"], ("lowest_parameter_count", "single_acceptable"))

    def test_no_acceptable_family_gives_no_selection(self):
        bad = payload("self", ["FOPDT", "SOPDT"])
        bad["maximumRmse"] = 1e-9
        out = fc.compare(bad)
        self.assertEqual((out["selected"], out["decision"], out["report"]), (None, "insufficient_evidence", None))

    def test_a_data_defect_common_to_all_families_is_raised_not_hidden(self):
        flat = payload("self", ["FOPDT", "SOPDT"])
        raw = base64.b64decode(flat["trials"]["training"]["raw"]).decode().splitlines()
        rows = [raw[0]] + [",".join(line.split(",")[:1] + ["0.0"] + line.split(",")[2:]) for line in raw[1:]]
        flat["trials"]["training"]["raw"] = base64.b64encode("\n".join(rows).encode()).decode()
        with self.assertRaises(ValueError) as caught:
            fc.compare(flat)
        self.assertEqual(str(caught.exception), "fit_step")

    def test_three_state_conclusion_separates_incompatibility_from_missing_data(self):
        # un essai court : aucune famille ne peut être jugée adéquate ni démontrée incompatible -> données insuffisantes, jamais « aucun modèle ne convient »
        ok = fc.compare(payload("integrating", ["Integrateur", "FOPDT"]))
        self.assertEqual(ok["conclusion"], "supported")
        self.assertEqual(ok["candidates"]["Integrateur"]["evidence"]["state"], "adequate")
        bad = payload("self", ["FOPDT", "SOPDT"]); bad["maximumRmse"] = 1e-9
        out = fc.compare(bad)
        self.assertEqual(out["conclusion"], "all_incompatible")             # inadéquation MESURÉE sur la validation indépendante pour chaque famille
        self.assertTrue(all(c["evidence"]["state"] == "incompatible" for c in out["candidates"].values()))
        settled = fc.compare(payload("self", ["Integrateur", "FOPDT"]))
        self.assertIn(settled["candidates"]["Integrateur"]["evidence"]["state"], ("incompatible", "insufficient_data"))   # la queue de l'intégrateur le dit via l'état de R3
        self.assertEqual(settled["conclusion"], "supported")                # FOPDT est retenu

    def test_evidence_mapping_is_deterministic(self):
        rep = lambda lag: dict(validation=dict(residualLagOne=lag))
        self.assertEqual(fc.evidence(rep(0.1), [])["state"], "adequate")
        self.assertEqual(fc.evidence(rep(0.1), ["validation_rmse"])["state"], "incompatible")
        self.assertEqual(fc.evidence(rep(None), ["validation_residuals"])["state"], "insufficient_data")      # corrélation indéterminée : pas de preuve d'inadéquation
        self.assertEqual(fc.evidence(rep(0.9), ["validation_residuals"])["state"], "incompatible")
        self.assertEqual(fc.evidence(rep(0.1), ["parameter_bound"])["state"], "insufficient_data")
        self.assertEqual(fc.evidence(rep(0.1), ["short_horizon", "validation_rmse"])["state"], "incompatible")   # une inadéquation mesurée prime
        self.assertEqual(fc.evidence(None, ["not_applicable:fit_integrator_tail"], "insufficient_data")["state"], "insufficient_data")

    def test_fitness_is_published_beside_the_unchanged_selection(self):
        result = fc.compare(payload("self", ["FOPDT", "SOPDT"]))
        self.assertEqual(result["selected"], "FOPDT")
        self.assertEqual(result["fitness"]["FOPDT"]["state"], "compatible")
        self.assertEqual((result["fitSelected"], result["fitConclusion"]), ("FOPDT", "supported"))
        self.assertGreater(result["fitness"]["FOPDT"]["estimatedVariation"], 0)          # F12 : la variation estimée est publiée aussi pour une famille compatible

    def test_inputs_are_validated_and_the_operation_is_served(self):
        for bad in (dict(payload("self", ["FOPDT"])), dict(payload("self", ["FOPDT", "FOPDT"])), dict(payload("self", ["FOPDT", "Broida"])), {"trials": {}}):
            with self.assertRaises(ValueError):
                fc.compare(bad)
        request = dict(version=1, requestId="t", operation="compare_families", payload=payload("self", ["FOPDT", "SOPDT"]))
        response = mkr_engine.respond(json.dumps(request).encode("utf-8"))
        self.assertEqual(response["result"]["selected"], "FOPDT")


if __name__ == "__main__":
    unittest.main()
