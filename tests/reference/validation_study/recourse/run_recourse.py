"""Exécute l'étude du wrapper de recours (protocole figé v1.0, docs/science/lot4/protocole-echelle-de-recours.md).

  python run_recourse.py --set calibration --out calibration.jsonl     (indices 2000..2099 par cellule)
  python run_recourse.py --set validation  --out validation.jsonl      (indices 3000..3239 par cellule)

Une ligne JSON par cas : le wrapper est exécuté UNE fois avec admissibleMs = 10 (preuves complètes) ; la décision à une valeur de M_adm donnée est reconstruite à l'analyse
(premier candidat de [A, B] stable sur tout M avec Ms pire <= M_adm : règle identique, calibrée sur la calibration seule). Vérité mesurée pour A ET B.
Reprise possible ; un cas qui plante est ENREGISTRÉ, jamais écarté."""
import argparse
import json
import math
import multiprocessing as mp
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[3] / "engine"))

import evaluate  # noqa: E402
import study  # noqa: E402
import truth2  # noqa: E402
import tuning_recourse  # noqa: E402
import validation_gate  # noqa: E402

POPULATIONS = ("P1", "P2", "P3", "P4", "P5", "P6", "P7")
SNRS = (10, 20, 50, 200, 1000)
SETS = {"calibration": (2000, 100), "validation": (3000, 240)}


def same_controller(a, b):
    return a is not None and b is not None and all(math.isclose(a[k], b[k], rel_tol=1e-9, abs_tol=1e-12) for k in ("kp", "tiSeconds"))


def run_case(population, snr, index):
    c = evaluate.build_case(population, snr, index)
    info, ts, sigma, plant = c["info"], c["ts"], c["sigma"], c["plant"]
    row = dict(info=info, snr=snr, index=index, ts=ts)
    payload = dict(training=c["source_t"], validation=c["source_v"], mvTolerance=1e-3 * study.AMPLITUDE, pvTolerance=3 * sigma)
    try:
        criteria = validation_gate.suggest(payload)
        gate = validation_gate.assess(dict(family="FOPDT", trials=payload, maximumRmse=criteria["maximumRmse"], maximumResidualLagOne=criteria["maximumResidualLagOne"]))
    except ValueError as error:
        row["identification_error"] = str(error)
        return row
    report = gate["report"]
    row["gate_accepted"] = bool(gate["assessment"]["accepted"])
    started = time.time()
    try:
        out = tuning_recourse.calculate(dict(report=report, sampleSeconds=ts, objective="balanced", admissibleMs=10.0))
    except ValueError as error:
        row["wrapper_error"] = str(error)
        return row
    row["wrapper_seconds"] = time.time() - started
    row["members"] = out["evidence"]["members"]
    row["candidates"] = out["evidence"]["candidates"]
    reference = None
    try:                                                      # A de RÉFÉRENCE : appel indépendant du moteur actuel (evaluate.tuning_for)
        plan = evaluate.tuning_for(report, ts)
        if plan.get("decision") == "recommended":
            reference = plan["recommendation"]["controller"]
    except (ValueError, KeyError, TypeError):
        pass
    row["reference_controller"] = reference
    row["wrapper_a_matches_reference"] = same_controller(reference, row["candidates"][0].get("controller")) if reference else None
    ms_matrix, ki_matrix, stable_matrix = truth2.frontier(plant, ts)
    for name, candidate in zip(("A", "B"), row["candidates"]):
        controller = candidate.get("controller")
        if controller is None:
            row[name] = None
            continue
        if name == "B" and same_controller(controller, row["candidates"][0].get("controller")):
            row[name] = dict(same_as_A=True)
            continue
        measured = truth2.behaviour(plant, ts, controller)
        if measured.get("valid"):
            measured["eta"] = truth2.efficiency(ms_matrix, ki_matrix, stable_matrix, measured["ki"], measured["ms"])
        row[name] = measured
    return row


def job(args):
    try:
        return run_case(*args)
    except Exception as error:     # un cas qui plante est ENREGISTRÉ
        return dict(info=dict(population=args[0]), snr=args[1], index=args[2], crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", choices=tuple(SETS), required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int, default=0, help="essai : ne traiter que N cas")
    options = parser.parse_args()
    start, count = SETS[options.set]
    out = Path(options.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done.add((r["info"]["population"], r["snr"], r["index"]))
    todo = [(p, snr, i) for i in range(start, start + count) for p in POPULATIONS for snr in SNRS if (p, snr, i) not in done]
    if options.limit:
        todo = todo[:options.limit]
    print(f"{len(todo)} cas à calculer ({len(done)} déjà faits)", flush=True)
    started = time.time()
    with mp.Pool(options.workers) as pool, out.open("a", encoding="utf-8") as handle:
        for count_done, row in enumerate(pool.imap_unordered(job, todo, chunksize=2), 1):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()
            if count_done % 100 == 0:
                print(f"{count_done}/{len(todo)} en {time.time() - started:.0f} s", flush=True)


if __name__ == "__main__":
    main()
