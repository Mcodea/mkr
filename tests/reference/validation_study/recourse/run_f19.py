"""F19 (protocole-integrateurs-variation-estimee-F19.md, figé avant ce code) : mêmes cellules que F18 (I1/I2 x SNR {20,50} x L {2,3,5,8}, bruit blanc), indices 82000-82199, politiques ADOPTÉES.
Sélection identique à F18 (orientation v3 + compare). Bras P0 (profil seul, comme F18) et P1 (production : fitness.assess avec variation estimée, E3). Reprise JSONL.
Usage : python run_f19.py --out f19.jsonl [--max N]"""
import argparse
import json
import multiprocessing as mp
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import fopdt  # noqa: E402
import run_factorial3 as bench  # noqa: E402  (politiques historiques à l'import : annulées par adopt())
import family_comparison  # noqa: E402
import fitness  # noqa: E402
import recommend  # noqa: E402
import run_factorial as rf  # noqa: E402
import run_orientation as ro  # noqa: E402
import trial_orientation  # noqa: E402
import validation_gate  # noqa: E402

START, COUNT = 82000, 200
FAMILIES, SNRS, LENGTHS = ("I1", "I2"), (20, 50), (2, 3, 5, 8)
ORDER = family_comparison.ORDER


def adopt():
    fopdt.COLORED_NOISE_POLICY = "effective_dof"
    validation_gate.NOISE_AWARE_RESIDUALS = True
    assert fopdt.COLORED_NOISE_POLICY == "effective_dof" and validation_gate.NOISE_AWARE_RESIDUALS is True


def p1(selected, report, swapped, ts, plant, horizon):
    assessment = fitness.assess(selected, report, [], ts, swapped=swapped, estimate_compatible=True)
    entry = dict(selected=selected, state=assessment["state"], estimatedVariation=assessment.get("estimatedVariation"), relativeError=assessment.get("relativeError"), reason=assessment.get("reason"),
                 estimationFailure=assessment.get("estimationFailure"))
    if assessment["state"] != "compatible":
        entry["outcome"] = "refused"
        return entry
    variation = assessment.get("estimatedVariation")
    try:
        plan = recommend.calculate(fitness.guided_payload(selected, report, ts, variation))
    except (ValueError, KeyError, TypeError) as error:
        entry.update(outcome="tuning_refused", reason=f"exception:{type(error).__name__}:{error}")
        return entry
    if plan.get("decision") != "recommended":
        entry.update(outcome="tuning_refused", reason=",".join(plan.get("reasons") or []))
        return entry
    chosen = plan["recommendation"]
    entry.update(outcome="recommended", robust=assessment.get("estimationFailure") is None and variation is not None, responseSeconds=chosen["responseSeconds"], **rf.evaluate(plant, ts, chosen["controller"], horizon))
    return entry


def run_case(family, length, snr, index):
    plant, info, ts, sigma, source_t, source_v, horizon = bench.build(family, length, snr, "white", index)
    row = dict(family=family, length=length, snr=snr, index=index)
    trials = dict(training=source_t, validation=source_v, mvTolerance=ro.MV_TOL, pvTolerance=3 * sigma)
    try:
        criteria = validation_gate.suggest(trials)
    except ValueError as error:
        row["identification_error"] = str(error)
        return row
    limits = dict(maximumRmse=criteria["maximumRmse"], maximumResidualLagOne=criteria["maximumResidualLagOne"])
    reports, rejections = {}, {}
    for name in ORDER:
        try:
            reports[name] = family_comparison._fit(name)(trials)
            rejections[name] = validation_gate.reasons(reports[name], criteria)
        except ValueError as error:
            rejections[name] = ["not_applicable:" + str(error)]
    try:
        plausible = trial_orientation.orient(dict(trial=source_t, mvTolerance=ro.MV_TOL))["families"]["plausible"]
    except ValueError as error:
        row["orientation_error"] = str(error)
        return row
    candidates = [f for f in ORDER if f in plausible]
    selected = None
    if len(candidates) == 1:
        selected = candidates[0] if candidates[0] in reports and not rejections[candidates[0]] else None
    elif candidates:
        try:
            selected = family_comparison.compare(dict(trials=trials, families=candidates, **limits))["selected"]
        except ValueError:
            selected = None
    row["selected"] = selected
    if selected is None:
        row["P0"] = row["P1"] = dict(selected=None, outcome="abstained")
        return row
    controller, reason, quantified = bench.tune(reports[selected], selected, ts)
    if controller is None:
        row["P0"] = dict(selected=selected, outcome="tuning_refused", reason=reason)
    else:
        row["P0"] = dict(selected=selected, outcome="recommended", uncertaintyQuantified=quantified, **rf.evaluate(plant, ts, controller, horizon))
    swapped_trials = dict(trials, training=source_v, validation=source_t)
    try:
        swapped = family_comparison._fit(selected)(swapped_trials)
    except ValueError:
        swapped = {}
    row["P1"] = p1(selected, reports[selected], swapped, ts, plant, horizon)
    return row


def job(args):
    adopt()
    try:
        row = run_case(*args)
    except Exception as error:
        return dict(family=args[0], length=args[1], snr=args[2], index=args[3], crash=f"{type(error).__name__}: {error}")
    row["policies"] = dict(coloredNoise=fopdt.COLORED_NOISE_POLICY, noiseAwareResiduals=validation_gate.NOISE_AWARE_RESIDUALS)
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--max", type=int, default=0)
    options = parser.parse_args()
    out = Path(options.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if "crash" not in r:
                done.add((r["family"], r["length"], r["snr"], r["index"]))
    todo = [(f, L, s, i) for i in range(START, START + COUNT) for f in FAMILIES for s in SNRS for L in LENGTHS if (f, L, s, i) not in done]
    if options.max:
        todo = todo[:options.max]
    print(len(todo), "cas", flush=True)
    with mp.Pool(4) as pool, out.open("a", encoding="utf-8") as handle:
        for n, row in enumerate(pool.imap_unordered(job, todo, chunksize=2), 1):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()
            if n % 200 == 0:
                print(n, flush=True)


if __name__ == "__main__":
    main()
