"""Étude W8 du protocole `protocole-incertitude-integrateur.md` (figé, addendum 1) : politiques U0 / U1 / U2 pour le réglage du chemin intégrateur. Indices 12000-12099 ; reprise automatique.
  python run_incertitude.py --out w8.jsonl"""
import argparse
import json
import math
import multiprocessing as mp
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import legacy_policies  # noqa: E402
legacy_policies.use_historical()          # ces études ont été pré-enregistrées avec les politiques historiques ; W9b adopté après

import fopdt  # noqa: E402
import integrator  # noqa: E402
import run_factorial as rf  # noqa: E402
import validation_gate  # noqa: E402
from run_orientation import MV_TOL  # noqa: E402

START, COUNT = 12000, 100
FAMILIES = ("I1", "I2")
LENGTHS = (3, 5, 8)
SNRS = (20, 50, 200)
COVERAGE = 2.0


def case(family, length, snr, index):
    plant, info, ts, sigma, source_t, source_v, horizon = rf.build(family, length, snr, index)
    row = dict(family=family, length=length, snr=snr, index=index, true_delay=info["theta"])
    trials = dict(training=source_t, validation=source_v, mvTolerance=MV_TOL, pvTolerance=3 * sigma)
    try:
        criteria = validation_gate.suggest(trials)
        report = integrator.identify(trials)
    except ValueError as error:
        return {**row, "identified": False, "error": str(error)}
    if validation_gate.reasons(report, criteria):
        return {**row, "identified": False, "error": "rejected_by_gate"}
    row["identified"] = True
    row["has_standard_errors"] = report["standardErrors"] is not None

    def run(policy, errors):
        patched = dict(report, standardErrors=errors)
        controller, reason, quantified = rf.tune(patched, "Integrateur", ts)
        if controller is None:
            return dict(outcome="refused", reason=reason)
        return dict(outcome="recommended", quantified=quantified, **rf.evaluate(plant, ts, controller, horizon))

    row["U0"] = run("U0", report["standardErrors"])
    row["U1"] = run("U1", report["standardErrors"]) if report["standardErrors"] is not None else dict(outcome="refused", reason="uncertainty_not_quantified")
    step = fopdt.read_step(source_t, MV_TOL, 3 * sigma)
    for name, level, key in (("U2", 0.95, "profile"), ("U2b", 0.99, "profile99")):          # U2b : niveau 99 % (protocole v2)
        profile = integrator.profile_interval(step, level)
        if profile is None:
            row[name] = dict(outcome="refused", reason="profile_unavailable")
            continue
        low, high, best, gain_se = profile
        row[key] = dict(low=low, high=high, best=best, contains_truth=bool(low <= info["theta"] <= high))
        row[name] = run(name, dict(gain=gain_se, tauSeconds=0.0, delaySeconds=max((high - low) / 2 / COVERAGE, 1e-12)))
    return row


def job(args):
    try:
        return case(*args)
    except Exception as error:
        return dict(family=args[0], length=args[1], snr=args[2], index=args[3], crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--v2", action="store_true", help="protocole v2 : indices 13000-13099")
    options = parser.parse_args()
    start = 13000 if options.v2 else START
    out = Path(options.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line); done.add((r["family"], r["length"], r["snr"], r["index"]))
            except (ValueError, KeyError):
                pass
    todo = [(f, L, s, i) for i in range(start, start + COUNT) for f in FAMILIES for L in LENGTHS for s in SNRS if (f, L, s, i) not in done]
    print(len(todo), "cas restants", flush=True)
    with mp.Pool(4) as pool, out.open("a", encoding="utf-8") as handle:
        for n, row in enumerate(pool.imap_unordered(job, todo, chunksize=4), 1):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()
            if n % 300 == 0:
                print(n, flush=True)


if __name__ == "__main__":
    main()
