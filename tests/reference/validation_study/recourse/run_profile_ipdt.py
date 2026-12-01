"""Étude W8-IPDT2 du protocole `protocole-profil-IPDT.md` (figé, addendum 1) : P1 (politique actuelle) contre P2 (région de profil). Indices 22000-22099 ; reprise automatique.
  python run_profile_ipdt.py --out w8ipdt2.jsonl     (politiques ADOPTÉES du moteur : pas de legacy_policies)"""
import argparse
import json
import multiprocessing as mp
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import fopdt  # noqa: E402
import ipdt  # noqa: E402
import run_factorial as rf  # noqa: E402
import validation_gate  # noqa: E402
from run_orientation import MV_TOL  # noqa: E402

START, COUNT = 22000, 100
LENGTHS, SNRS = (3, 5, 8), (20, 50, 200)


def case(length, snr, index):
    plant, info, ts, sigma, source_t, source_v, horizon = rf.build("I2", length, snr, index)
    row = dict(family="I2", length=length, snr=snr, index=index, truth=dict(tau=info["t0"], delay=info["theta"]))
    trials = dict(training=source_t, validation=source_v, mvTolerance=MV_TOL, pvTolerance=3 * sigma)
    try:
        criteria = validation_gate.suggest(trials)
        noise = validation_gate.automatic_noise(trials)
        report = ipdt.identify(trials)
    except ValueError as error:
        return {**row, "identified": False, "error": str(error)}
    if validation_gate.reasons(report, criteria, noise):
        return {**row, "identified": False, "error": "rejected_by_gate"}
    row.update(identified=True, has_standard_errors=report["standardErrors"] is not None)

    def tuned(errors):
        controller, reason, quantified = rf.tune(dict(report, standardErrors=errors), "IntegrateurInertie", ts)
        if controller is None:
            return dict(outcome="refused", reason=reason)
        return dict(outcome="recommended", quantified=quantified, **rf.evaluate(plant, ts, controller, horizon))

    row["P1"] = tuned(report["standardErrors"])
    step = fopdt.read_step(source_t, MV_TOL, 3 * sigma)
    region = ipdt.profile_region(step, 0.99, fopdt.autocorrelation_inflation(report["training"]["residualLagOne"]))
    if region is None:
        row["P2"] = dict(outcome="refused", reason="profile_unavailable")
    else:
        row["region"] = dict(tau=region["tauIntervalSeconds"], delay=region["delayIntervalSeconds"],
                             contains_truth=bool(region["tauIntervalSeconds"][0] <= info["t0"] <= region["tauIntervalSeconds"][1] and region["delayIntervalSeconds"][0] <= info["theta"] <= region["delayIntervalSeconds"][1]))
        row["P2"] = tuned(region["equivalentStandardErrors"])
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
    out = Path(options.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line); done.add((r["length"], r["snr"], r["index"]))
            except (ValueError, KeyError):
                pass
    todo = [(L, s, i) for i in range(START, START + COUNT) for L in LENGTHS for s in SNRS if (L, s, i) not in done]
    print(len(todo), "cas restants", flush=True)
    with mp.Pool(4) as pool, out.open("a", encoding="utf-8") as handle:
        for row in pool.imap_unordered(job, todo, chunksize=2):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()


if __name__ == "__main__":
    main()
