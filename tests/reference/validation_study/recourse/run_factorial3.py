"""Étude F3 du protocole `protocole-orientation-aide-F3.md` (figé avant ce code) : orientation comme aide. Indices 15000-15039 ; reprise automatique.
  python run_factorial3.py --out f3.jsonl"""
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

import family_comparison  # noqa: E402
import model_comparison  # noqa: E402
import run_factorial as rf  # noqa: E402
import run_orientation as ro  # noqa: E402
import trial_orientation  # noqa: E402
import validation_gate  # noqa: E402
from run_tailrule import ar1  # noqa: E402
from study import AMPLITUDE, BASELINE_ROWS  # noqa: E402

START, COUNT = 15000, 40
FAMILIES = ("P1", "P2", "P3", "P6", "I1", "I2")
LENGTHS, SNRS = (3, 5, 8), (20, 50, 200)
NOISES = (("white", 0.0), ("ar09", 0.9))
ORDER = family_comparison.ORDER


def build(family, length, snr, noise, index):
    phi = dict(NOISES)[noise]
    rng = np.random.default_rng([sum(map(ord, family)), length, snr, int(phi * 10), index, 103])
    plant, info, ts, n_post, _ = ro.draw(family, length, rng)
    n = BASELINE_ROWS + n_post
    probe = np.zeros(n); probe[BASELINE_ROWS:] = AMPLITUDE
    sigma = abs(float(plant.simulate(probe, ts)[-1])) / snr
    ratio = float(10 ** rng.uniform(math.log10(0.5), math.log10(2)))
    sources = []
    for day, amplitude in ((1, AMPLITUDE), (2, -AMPLITUDE * ratio)):
        u = np.zeros(n); u[BASELINE_ROWS:] = amplitude
        pv = 50.0 + plant.simulate(u, ts) + ar1(n, phi, sigma, rng)
        sources.append(ro.csv_source(day, ts, u, pv))
    scale = info.get("tau", info.get("t0", 0.0)) if family != "I1" else 10 * info["theta"]
    return plant, info, ts, sigma, sources[0], sources[1], max(60 * (scale + info["theta"]), 1.0)


def tune(report, family, ts):
    """Réglage guidé tel que l'application l'appelle (incertitude de profil publiée pour l'intégrateur)."""
    patched = dict(report)
    if family == "Integrateur" and report.get("uncertainty"):
        patched["standardErrors"] = report["uncertainty"]["equivalentStandardErrors"]
    return rf.tune(patched, family, ts)


def run_case(family, length, snr, noise, index):
    plant, info, ts, sigma, source_t, source_v, horizon = build(family, length, snr, noise, index)
    row = dict(family=family, length=length, snr=snr, noise=noise, index=index, truth="integrating" if family in ro.INTEGRATING else "self_regulating")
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

    def conclude(selected):
        entry = dict(selected=selected)
        if selected is None:
            entry["outcome"] = "abstained"
            return entry
        controller, reason, quantified = tune(reports[selected], selected, ts)
        if controller is None:
            entry.update(outcome="tuning_refused", reason=reason)
            return entry
        entry.update(outcome="recommended", uncertaintyQuantified=quantified, **rf.evaluate(plant, ts, controller, horizon))
        return entry

    try:
        a0 = model_comparison.compare(dict(trials=trials, **limits))
        row["A0"] = conclude(a0["selected"] if a0["selected"] in reports else None)
    except ValueError as error:
        row["A0"] = dict(selected=None, outcome="error", reason=str(error))
    row["A1"] = conclude("Integrateur" if "Integrateur" in reports and not rejections["Integrateur"] else None)

    def chain(candidates):
        candidates = [f for f in ORDER if f in candidates]
        if not candidates:
            return dict(selected=None, outcome="abstained", cause="no_plausible_family")
        if len(candidates) == 1:
            accepted = [f for f in candidates if f in reports and not rejections[f]]
            return conclude(accepted[0] if accepted else None)
        try:
            selected = family_comparison.compare(dict(trials=trials, families=candidates, **limits))["selected"]
        except ValueError:
            selected = None
        return conclude(selected)

    row["N"] = chain(ORDER)
    for arm, policy in (("B", "v2"), ("V", "v3")):
        try:
            orient = trial_orientation.orient(dict(trial=source_t, mvTolerance=ro.MV_TOL, policy=policy))
            plausible = set(orient["families"]["plausible"])
            if policy == "v2" and "Integrateur" in plausible:
                plausible.add("IntegrateurInertie")                       # extension IPDT, comme F2 (O1E1)
            row["orientation_" + policy] = dict(mode=orient["acquisition"]["mode"], category=orient["dynamics"]["category"], reason=orient["dynamics"]["reason"])
            row[arm] = chain(plausible)
        except ValueError as error:
            row[arm] = dict(selected=None, outcome="error", reason=str(error))
    return row


def job(args):
    try:
        return run_case(*args)
    except Exception as error:
        return dict(family=args[0], length=args[1], snr=args[2], noise=args[3], index=args[4], crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    options = parser.parse_args()
    out = Path(options.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line); done.add((r["family"], r["length"], r["snr"], r["noise"], r["index"]))
            except (ValueError, KeyError):
                pass
    todo = [(f, L, s, nz, i) for i in range(START, START + COUNT) for f in FAMILIES for L in LENGTHS for s in SNRS for nz, _ in NOISES if (f, L, s, nz, i) not in done]
    print(len(todo), "cas restants", flush=True)
    with mp.Pool(4) as pool, out.open("a", encoding="utf-8") as handle:
        for n, row in enumerate(pool.imap_unordered(job, todo, chunksize=2), 1):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()
            if n % 300 == 0:
                print(n, flush=True)


if __name__ == "__main__":
    main()
