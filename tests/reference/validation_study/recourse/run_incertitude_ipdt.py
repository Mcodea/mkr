"""Étude W8-IPDT du protocole `protocole-incertitude-ipdt.md` (figé) : P0 (actuelle) contre P1 (refus sans incertitude). Indices 14000-14099.
  python run_incertitude_ipdt.py --out w8ipdt.jsonl"""
import argparse
import json
import multiprocessing as mp
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import legacy_policies  # noqa: E402
legacy_policies.use_historical()          # ces études ont été pré-enregistrées avec les politiques historiques ; W9b adopté après

import ipdt  # noqa: E402
import run_factorial as rf  # noqa: E402
import validation_gate  # noqa: E402
from run_orientation import MV_TOL  # noqa: E402

START, COUNT = 14000, 100
LENGTHS, SNRS = (3, 5, 8), (20, 50, 200)


def case(length, snr, index):
    plant, info, ts, sigma, source_t, source_v, horizon = rf.build("I2", length, snr, index)
    row = dict(family="I2", length=length, snr=snr, index=index)
    trials = dict(training=source_t, validation=source_v, mvTolerance=MV_TOL, pvTolerance=3 * sigma)
    try:
        criteria = validation_gate.suggest(trials)
        report = ipdt.identify(trials)
    except ValueError as error:
        return {**row, "identified": False, "error": str(error)}
    if validation_gate.reasons(report, criteria):
        return {**row, "identified": False, "error": "rejected_by_gate"}
    row.update(identified=True, has_standard_errors=report["standardErrors"] is not None)
    controller, reason, quantified = rf.tune(report, "IntegrateurInertie", ts)
    row["P0"] = dict(outcome="refused", reason=reason) if controller is None else dict(outcome="recommended", quantified=quantified, **rf.evaluate(plant, ts, controller, horizon))
    row["P1"] = row["P0"] if row["has_standard_errors"] else dict(outcome="refused", reason="uncertainty_not_quantified")
    return row


def job(args):
    try:
        return case(*args)
    except Exception as error:
        return dict(length=args[0], snr=args[1], index=args[2], crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    options = parser.parse_args()
    todo = [(L, s, i) for i in range(START, START + COUNT) for L in LENGTHS for s in SNRS]
    done = set()
    if Path(options.out).exists():                                  # reprise : cas déjà calculés ignorés
        for line in Path(options.out).read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line); done.add((r["length"], r["snr"], r["index"]))
            except (ValueError, KeyError):
                pass
    todo = [t for t in todo if t not in done]
    with mp.Pool(4) as pool, open(options.out, "a", encoding="utf-8") as handle:
        for row in pool.imap_unordered(job, todo, chunksize=4):
            handle.write(json.dumps(row, default=float) + "\n")


if __name__ == "__main__":
    main()
