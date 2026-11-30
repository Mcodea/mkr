"""Étude W9 du protocole `protocole-bruit-colore-W9.md` (figé avant ce code) : porte G0 (actuelle) contre G1 (résidus comparés au bruit de palier). Indices 17000-17029 ; reprise automatique.
  python run_noise.py --out w9.jsonl"""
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
import run_factorial as rf  # noqa: E402
import run_factorial3 as r3  # noqa: E402
import run_orientation as ro  # noqa: E402
import trial_orientation  # noqa: E402
import validation_gate  # noqa: E402
from run_tailrule import ar1  # noqa: E402
from study import AMPLITUDE  # noqa: E402

START, COUNT = 17000, 30
FAMILIES = ("P1", "P2", "P3", "P6", "I1", "I2")
LENGTHS, SNRS = (5, 8), (50, 200)
NOISES = (("white", 0.0), ("ar05", 0.5), ("ar09", 0.9))
BASES = (20, 100)
ORDER = family_comparison.ORDER


def build(family, length, snr, noise, base_rows, index):
    phi = dict(NOISES)[noise]
    rng = np.random.default_rng([sum(map(ord, family)), length, snr, int(phi * 10), base_rows, index, 107])
    plant, info, ts, n_post, _ = ro.draw(family, length, rng)
    n = base_rows + n_post
    probe = np.zeros(n); probe[base_rows:] = AMPLITUDE
    sigma = abs(float(plant.simulate(probe, ts)[-1])) / snr
    ratio = float(10 ** rng.uniform(math.log10(0.5), math.log10(2)))
    sources = []
    for day, amplitude in ((1, AMPLITUDE), (2, -AMPLITUDE * ratio)):
        u = np.zeros(n); u[base_rows:] = amplitude
        pv = 50.0 + plant.simulate(u, ts) + ar1(n, phi, sigma, rng)
        sources.append(ro.csv_source(day, ts, u, pv))
    scale = info.get("tau", info.get("t0", 0.0)) if family != "I1" else 10 * info["theta"]
    return plant, info, ts, sigma, sources[0], sources[1], max(60 * (scale + info["theta"]), 1.0)


def run_case(family, length, snr, noise, base_rows, index):
    plant, info, ts, sigma, source_t, source_v, horizon = build(family, length, snr, noise, base_rows, index)
    row = dict(family=family, length=length, snr=snr, noise=noise, base_rows=base_rows, index=index, truth="integrating" if family in ro.INTEGRATING else "self_regulating")
    trials = dict(training=source_t, validation=source_v, mvTolerance=ro.MV_TOL, pvTolerance=5 * sigma)
    try:
        criteria = validation_gate.suggest(trials)
        profile = validation_gate.noise_profile(trials)
    except ValueError as error:
        row["identification_error"] = str(error)
        return row
    row["noise_lag_one"] = None if profile is None else profile["lagOne"]
    limits = dict(maximumRmse=criteria["maximumRmse"], maximumResidualLagOne=criteria["maximumResidualLagOne"])
    reports, errors = {}, {}
    for name in ORDER:
        try:
            reports[name] = family_comparison._fit(name)(trials)
        except ValueError as error:
            errors[name] = str(error)
    try:
        plausible = trial_orientation.orient(dict(trial=source_t, mvTolerance=ro.MV_TOL, policy="v3"))["families"]["plausible"]
    except ValueError:
        plausible = []
    candidates = [f for f in ORDER if f in plausible]
    for arm, noise_arg in (("G0", None), ("G1", profile)):
        causes = {f: validation_gate.reasons(reports[f], criteria, noise_arg) for f in candidates if f in reports}
        accepted = [f for f in candidates if f in causes and not causes[f]]
        selected = None
        if len(accepted) == 1:
            selected = accepted[0]
        elif len(accepted) > 1:
            payload = dict(trials=trials, families=candidates, **limits)
            if noise_arg is not None:
                payload["noise"] = noise_arg
            try:
                selected = family_comparison.compare(payload)["selected"]
            except ValueError:
                selected = None
        entry = dict(selected=selected, rejections={f: c for f, c in causes.items()})
        if selected is None:
            entry["outcome"] = "abstained"
        else:
            controller, reason, quantified = r3.tune(reports[selected], selected, ts)
            if controller is None:
                entry.update(outcome="tuning_refused", reason=reason)
            else:
                entry.update(outcome="recommended", uncertaintyQuantified=quantified, **rf.evaluate(plant, ts, controller, horizon))
        row[arm] = entry
    return row


def job(args):
    try:
        return run_case(*args)
    except Exception as error:
        return dict(family=args[0], length=args[1], snr=args[2], noise=args[3], base_rows=args[4], index=args[5], crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    options = parser.parse_args()
    out = Path(options.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line); done.add((r["family"], r["length"], r["snr"], r["noise"], r["base_rows"], r["index"]))
            except (ValueError, KeyError):
                pass
    todo = [(f, L, s, nz, b, i) for i in range(START, START + COUNT) for f in FAMILIES for L in LENGTHS for s in SNRS for nz, _ in NOISES for b in BASES
            if (f, L, s, nz, b, i) not in done]
    print(len(todo), "cas restants", flush=True)
    with mp.Pool(4) as pool, out.open("a", encoding="utf-8") as handle:
        for n, row in enumerate(pool.imap_unordered(job, todo, chunksize=2), 1):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()
            if n % 300 == 0:
                print(n, flush=True)


if __name__ == "__main__":
    main()
