"""Étude F9c du protocole `protocole-securite-SOPDT-F9c.md` (figé avant ce code) : bras D0 seul (chaîne actuelle, banc corrigé). Indices 26000-26199, P2/P3/P6 ; reprise automatique.
  python run_fitness3.py --out f9c.jsonl     (politiques ADOPTÉES du moteur)"""
import argparse
import json
import math
import multiprocessing as mp
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import family_comparison  # noqa: E402
import fitness  # noqa: E402
import recommend  # noqa: E402
import run_declared as rd  # noqa: E402
import run_factorial as rf  # noqa: E402
import run_nonlinear as rnl  # noqa: E402
import run_orientation as ro  # noqa: E402
import trial_orientation  # noqa: E402
import validation_gate  # noqa: E402

START, COUNT = 26000, 200
FAMILIES = ("P2", "P3", "P6")
SNRS = (20, 50, 200)
ORDER = family_comparison.ORDER


def evaluate(family, plant, ts, controller, horizon):
    return rnl.truth_of(plant, ts, controller, horizon) if family == "P5" else rf.evaluate(plant, ts, controller, horizon)


def tuned(family, plant, truth_family, report, ts, variation, horizon):
    try:
        plan = recommend.calculate(fitness.guided_payload(family, report, ts, variation))
    except (ValueError, KeyError, TypeError) as error:
        return dict(outcome="tuning_refused", reason=f"exception:{type(error).__name__}:{error}")
    if plan.get("decision") != "recommended":
        return dict(outcome="tuning_refused", reason=",".join(plan.get("reasons") or []))
    chosen = plan["recommendation"]
    return dict(outcome="recommended", responseSeconds=chosen["responseSeconds"], uncertaintyQuantified=bool(plan.get("uncertaintyQuantified")),
                **evaluate(truth_family, plant, ts, chosen["controller"], horizon))


def run_case(family, snr, index):
    plant, info, ts, sigma, source_t, source_v, horizon = rd.build(family, 5, snr, index)
    row = dict(family=family, snr=snr, index=index, kappa=getattr(plant, "kappa", 0.0))
    trials = dict(training=source_t, validation=source_v, mvTolerance=ro.MV_TOL, pvTolerance=3 * sigma)
    try:
        criteria = validation_gate.suggest(trials)
        noise = validation_gate.automatic_noise(trials)
    except ValueError as error:
        row["identification_error"] = str(error)
        return row
    limits = dict(maximumRmse=criteria["maximumRmse"], maximumResidualLagOne=criteria["maximumResidualLagOne"])
    reports = {}
    for name in ORDER:
        try:
            reports[name] = family_comparison._fit(name)(trials)
        except ValueError:
            pass
    try:
        plausible = trial_orientation.orient(dict(trial=source_t, mvTolerance=ro.MV_TOL))["families"]["plausible"]
    except ValueError:
        plausible = []
    candidates = [f for f in ORDER if f in plausible and f in reports]
    rejections = {f: validation_gate.reasons(reports[f], criteria, noise) for f in candidates}
    # D0 : chaîne actuelle
    accepted = [f for f in candidates if not rejections[f]]
    selected = None
    if len(accepted) == 1:
        selected = accepted[0]
    elif len(accepted) > 1:
        try:
            selected = family_comparison.compare(dict(trials=trials, families=[f for f in ORDER if f in plausible], **limits))["selected"]
        except ValueError:
            selected = None
    row["D0"] = dict(selected=selected, outcome="abstained") if selected is None else dict(selected=selected, **tuned(selected, plant, family, reports[selected], ts, None, horizon))
    return row


def job(args):
    try:
        return run_case(*args)
    except Exception as error:
        return dict(family=args[0], snr=args[1], index=args[2], crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    options = parser.parse_args()
    out = Path(options.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line); done.add((r["family"], r["snr"], r["index"]))
            except (ValueError, KeyError):
                pass
    todo = [(f, s, i) for i in range(START, START + COUNT) for f in FAMILIES for s in SNRS if (f, s, i) not in done]
    print(len(todo), "cas restants", flush=True)
    with mp.Pool(4) as pool, out.open("a", encoding="utf-8") as handle:
        for row in pool.imap_unordered(job, todo, chunksize=2):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()


if __name__ == "__main__":
    main()
