"""Expérience pré-enregistrée `docs/science/lot4/protocole-tolerance-automatique.md` : R (tolérance de l'étude, 3 sigma vrai) contre N (tolérance automatique de Grubbs, sans la vérité), mêmes cas,
mêmes règles du moteur, même porte de validation, même réglage de référence. 7 familles x 5 SNR x indices 4000-4079.  Usage : python run_tolerance.py --out tolerance.jsonl"""
import argparse
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import evaluate  # noqa: E402
import fopdt  # noqa: E402
import study  # noqa: E402
import truth2  # noqa: E402
import validation_gate  # noqa: E402

POPULATIONS = ("P1", "P2", "P3", "P4", "P5", "P6", "P7")
SNRS = (10, 20, 50, 200, 1000)
START, COUNT = 4000, 80


def attempt(c, pv_tolerance):
    """Identification, porte de validation, réglage de référence et vérité pour UNE valeur de tolérance ; les refus sont enregistrés avec leur code."""
    payload = dict(training=c["source_t"], validation=c["source_v"], mvTolerance=1e-3 * study.AMPLITUDE, pvTolerance=pv_tolerance)
    out = dict(pvTolerance=pv_tolerance)
    try:
        criteria = validation_gate.suggest(payload)
        gate = validation_gate.assess(dict(family="FOPDT", trials=payload, maximumRmse=criteria["maximumRmse"], maximumResidualLagOne=criteria["maximumResidualLagOne"]))
    except ValueError as error:
        out["error"] = str(error)
        return out
    out["gate_accepted"] = bool(gate["assessment"]["accepted"])
    try:
        plan = evaluate.tuning_for(gate["report"], c["ts"])
    except (ValueError, KeyError, TypeError):
        out["no_tuning"] = True
        return out
    if plan.get("decision") != "recommended":
        out["no_tuning"] = True
        return out
    controller = plan["recommendation"]["controller"]
    m = truth2.behaviour(c["plant"], c["ts"], controller, sims=False)
    out["controller"] = dict(kp=controller["kp"], ti=controller["tiSeconds"])
    out["ms"] = m.get("ms")
    out["nyquist_stable"] = m.get("nyquist_stable")
    out["inept"] = bool(not (m.get("valid") and m.get("nyquist_stable") is True) or m["ms"] > 2.0)
    return out


def run_case(population, snr, index):
    c = evaluate.build_case(population, snr, index)
    row = dict(info=c["info"], snr=snr, index=index, sigma=c["sigma"])
    row["R"] = attempt(c, 3 * c["sigma"])
    try:
        suggestion = fopdt.suggest_tolerances(dict(training=c["source_t"], validation=c["source_v"], mvTolerance=1e-3 * study.AMPLITUDE))
    except ValueError as error:
        row["N"] = dict(error="suggest_" + str(error))
        return row
    row["suggestion"] = dict(tolerance=suggestion["pvTolerance"], ratio_to_sigma=suggestion["pvTolerance"] / c["sigma"], response_sufficient=suggestion["responseSufficient"],
                             factor_needed=suggestion["stepAmplitudeFactorNeeded"])
    row["N"] = attempt(c, suggestion["pvTolerance"])
    return row


def job(args):
    try:
        return run_case(*args)
    except Exception as error:
        return dict(info=dict(population=args[0]), snr=args[1], index=args[2], crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--workers", type=int, default=4)
    options = parser.parse_args()
    out = Path(options.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done.add((r["info"]["population"], r["snr"], r["index"]))
    todo = [(p, snr, i) for i in range(START, START + COUNT) for p in POPULATIONS for snr in SNRS if (p, snr, i) not in done]
    print(f"{len(todo)} cas à calculer", flush=True)
    started = time.time()
    with mp.Pool(options.workers) as pool, out.open("a", encoding="utf-8") as handle:
        for n, row in enumerate(pool.imap_unordered(job, todo, chunksize=2), 1):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()
            if n % 200 == 0:
                print(f"{n}/{len(todo)} en {time.time() - started:.0f} s", flush=True)


if __name__ == "__main__":
    main()
