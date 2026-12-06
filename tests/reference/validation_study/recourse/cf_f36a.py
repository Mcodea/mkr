"""F36a (protocole-instruction-inaptes-F35-F36a.md, figé avant ce code) : contre-factuels des cas inaptes de F35 (procédé vrai conservé, bruit / durée modifiés), chaîne de production, trois objectifs.
Usage : python cf_f36a.py --keys cles.json --out cf.jsonl [--workers N] [--reps 8] [--max-seconds S]   (reprise : ne calcule que les clés (cas, variante, répétition) absentes)"""
import argparse
import json
import math
import multiprocessing as mp
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
import run_f24  # noqa: E402,F401
import run_f19 as f  # noqa: E402
import run_f31_common  # noqa: E402
import fitness  # noqa: E402
import recommend  # noqa: E402
import family_comparison  # noqa: E402
import trial_orientation  # noqa: E402
import validation_gate  # noqa: E402
import run_orientation as ro  # noqa: E402
import truth3  # noqa: E402

NOISE = {"f35a": "white", "f35b": "ar09"}
VARIANTS = ("V1", "V2", "V3", "V4")
run_f31_common.install("marriott_pope")


def trials_for(plant, info, ts, sigma, length, variant, rng):
    bench = f.bench
    n_post = max(int(math.ceil(length * (info["tau"] + info["theta"]) / ts)), 40)
    sigma_v, phi = sigma, 0.0
    if variant == "V2":
        phi = 0.9
    elif variant == "V3":
        sigma_v = sigma * 20.0 / 5000.0
    elif variant == "V4":
        phi, n_post = 0.9, 3 * n_post
    n = bench.BASELINE_ROWS + n_post
    ratio = float(10 ** rng.uniform(math.log10(0.5), math.log10(2)))
    sources = []
    for day, amplitude in ((1, bench.AMPLITUDE), (2, -bench.AMPLITUDE * ratio)):
        u = np.zeros(n); u[bench.BASELINE_ROWS:] = amplitude
        pv = 50.0 + plant.simulate(u, ts) + bench.ar1(n, phi, sigma_v, rng)
        sources.append(ro.csv_source(day, ts, u, pv))
    return dict(training=sources[0], validation=sources[1], mvTolerance=ro.MV_TOL, pvTolerance=3 * sigma_v), sources[0]


def chain(trials, source_t, plant, ts):
    out = dict(outcome="abstained")
    try:
        criteria = validation_gate.suggest(trials)
    except ValueError as error:
        return dict(outcome="identification_error", reason=str(error))
    limits = dict(maximumRmse=criteria["maximumRmse"], maximumResidualLagOne=criteria["maximumResidualLagOne"])
    reports, rejections = {}, {}
    for name in f.ORDER:
        try:
            reports[name] = family_comparison._fit(name)(trials)
            rejections[name] = validation_gate.reasons(reports[name], criteria)
        except ValueError as error:
            rejections[name] = ["not_applicable:" + str(error)]
    try:
        plausible = trial_orientation.orient(dict(trial=source_t, mvTolerance=ro.MV_TOL))["families"]["plausible"]
    except ValueError as error:
        return dict(outcome="orientation_error", reason=str(error))
    candidates = [x for x in f.ORDER if x in plausible]
    selected = None
    if len(candidates) == 1:
        selected = candidates[0] if candidates[0] in reports and not rejections[candidates[0]] else None
    elif candidates:
        try:
            selected = family_comparison.compare(dict(trials=trials, families=candidates, **limits))["selected"]
        except ValueError:
            selected = None
    if selected is None:
        return out
    swapped_trials = dict(trials, training=trials["validation"], validation=trials["training"])
    try:
        swapped = family_comparison._fit(selected)(swapped_trials)
    except ValueError:
        swapped = {}
    out = dict(outcome="analysed", selected=selected, objectives={})
    for objective in recommend.OBJECTIVES:
        entry = {}
        assessment = fitness.assess(selected, reports[selected], [], ts, objective=objective, swapped=swapped, estimate_compatible=True)
        entry.update(state=assessment["state"], estimatedVariation=assessment.get("estimatedVariation"))
        if assessment["state"] != "compatible":
            entry["outcome"] = "refused"
        else:
            try:
                plan = recommend.calculate(fitness.guided_payload(selected, reports[selected], ts, assessment.get("estimatedVariation"), objective))
            except (ValueError, KeyError, TypeError) as error:
                plan = dict(decision="error", reasons=[str(error)])
            if plan.get("decision") != "recommended":
                entry["outcome"] = "tuning_refused"
            else:
                behaviour = truth3.full_behaviour(plant, ts, plan["recommendation"]["controller"])
                entry.update(outcome="recommended", robust=assessment.get("estimationFailure") is None and assessment.get("estimatedVariation") is not None,
                             stable=bool(behaviour["exact_stable"]), ms=behaviour["ms"], inept=bool(truth3.inept(behaviour)))
        out["objectives"][objective] = entry
    return out


def job(args):
    campaign, key, variant, rep = args
    f.adopt()
    family, length, snr, index = key
    try:
        plant, info, ts, sigma, *_ = f.bench.build(family, length, snr, NOISE[campaign], index)
        rng = np.random.default_rng([index, length, snr, VARIANTS.index(variant) + 1, rep, 3601])
        trials, source_t = trials_for(plant, info, ts, sigma, length, variant, rng)
        row = chain(trials, source_t, plant, ts)
    except Exception as error:      # consigné, jamais ignoré
        row = dict(outcome="crash", reason=f"{type(error).__name__}: {error}")
    return dict(campaign=campaign, key=list(key), variant=variant, rep=rep, truth=info["population"], **row)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--keys", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--reps", type=int, default=8)
    parser.add_argument("--max-seconds", type=float, default=0.0)
    options = parser.parse_args()
    cases = json.loads(Path(options.keys).read_text(encoding="utf-8"))          # [[campagne, famille, L, SNR, indice], ...]
    todo = [(c[0], tuple(c[1:]), v, r) for c in cases for v in VARIANTS for r in range(options.reps)]
    out = Path(options.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            try:
                d = json.loads(line)
                done.add((d["campaign"], tuple(d["key"]), d["variant"], d["rep"]))
            except (ValueError, KeyError):
                pass
    todo = [t for t in todo if t not in done]
    print(len(todo), "restants sur", len(cases) * len(VARIANTS) * options.reps, flush=True)
    start = time.time()
    with mp.get_context("fork").Pool(options.workers) as pool, out.open("a", encoding="utf-8") as handle:
        for row in pool.imap_unordered(job, todo, chunksize=1):
            handle.write(json.dumps(row, ensure_ascii=False) + "\n"); handle.flush()
            if options.max_seconds and time.time() - start > options.max_seconds:
                pool.terminate()
                break


if __name__ == "__main__":
    main()
