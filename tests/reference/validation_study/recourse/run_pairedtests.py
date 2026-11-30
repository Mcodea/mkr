"""Étude W4-E1 du protocole `protocole-test-comparaison-modeles.md` (figé avant ce code) : taille et puissance de F, DM-HLN et Clark-West pour FOPDT contre SOPDT sur l'essai de validation.
  python run_pairedtests.py --out w4.jsonl     Indices 9000-9099 (reprise automatique si le fichier existe)."""
import argparse
import json
import math
import multiprocessing as mp
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import fopdt  # noqa: E402
import paired_tests  # noqa: E402
import run_orientation as ro  # noqa: E402
import sopdt  # noqa: E402
import validation_gate  # noqa: E402
from run_tailrule import ar1  # noqa: E402
from study import AMPLITUDE, BASELINE_ROWS  # noqa: E402

START, COUNT = 9000, 100
FAMILIES = ("P1", "P2", "P3")
LENGTHS = (3, 5, 8)
SNRS = (50, 200, 1000)
NOISES = (("white", 0.0), ("ar05", 0.5), ("ar09", 0.9))


def trial(plant, ts, n_post, amplitude, sigma, phi, rng, day):
    n = BASELINE_ROWS + n_post
    u = np.zeros(n); u[BASELINE_ROWS:] = amplitude
    clean = plant.simulate(u, ts)
    pv = 50.0 + clean + ar1(n, phi, sigma, rng)
    return ro.csv_source(day, ts, u, pv), clean


def case(family, length, snr, noise, index):
    phi = dict(NOISES)[noise]
    rng = np.random.default_rng([sum(map(ord, family)), length, snr, int(phi * 10), index, 94])
    plant, info, ts, n_post, _ = ro.draw(family, length, rng)
    probe = np.zeros(BASELINE_ROWS + n_post); probe[BASELINE_ROWS:] = AMPLITUDE
    sigma = abs(float(plant.simulate(probe, ts)[-1])) / snr
    ratio = float(10 ** rng.uniform(math.log10(0.5), math.log10(2)))
    source_t, _ = trial(plant, ts, n_post, AMPLITUDE, sigma, phi, rng, 1)
    source_v, clean_v = trial(plant, ts, n_post, -AMPLITUDE * ratio, sigma, phi, rng, 2)
    row = dict(family=family, length=length, snr=snr, noise=noise, index=index)
    payload = dict(training=source_t, validation=source_v, mvTolerance=ro.MV_TOL, pvTolerance=3 * sigma)
    try:
        a, b = fopdt.identify(payload), sopdt.identify(payload)
    except ValueError as error:
        return {**row, "fitted": False, "error": str(error)}
    pa, pb = a["validation"]["points"], b["validation"]["points"]
    if len(pa) != len(pb):
        return {**row, "fitted": False, "error": "points_mismatch"}
    obs = np.array([p["observed"] for p in pa]); ya = np.array([p["predicted"] for p in pa]); yb = np.array([p["predicted"] for p in pb])
    ea, eb = obs - ya, obs - yb
    scale = max(abs(float(obs[np.argmax(np.abs(obs - obs[0]))] - obs[0])), 1e-300)
    clean_at = np.array([50.0 + clean_v[BASELINE_ROWS + int(round(p["seconds"] / ts))] for p in pa])
    material = float(np.sqrt(np.mean((ya - clean_at) ** 2))) / abs(float(clean_v[-1]))
    f_better, f_info = validation_gate.significantly_better(a, b)
    row.update(fitted=True, n=len(pa), samples=a["validation"]["samples"], material_error=material, F=bool(f_better),
               DM=bool(paired_tests.diebold_mariano_hln(ea, eb)[0]), CW=bool(paired_tests.clark_west(ea, eb, ya, yb)[0]))
    return row


def job(args):
    try:
        return case(*args)
    except Exception as error:
        return dict(key=list(map(str, args)), crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    options = parser.parse_args()
    todo = [(f, L, s, nz, i) for i in range(START, START + COUNT) for f in FAMILIES for L in LENGTHS for s in SNRS for nz, _ in NOISES]
    done = set()
    if Path(options.out).exists():
        for line in Path(options.out).read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line); done.add((r["family"], r["length"], r["snr"], r["noise"], r["index"]))
            except (ValueError, KeyError):
                pass
    todo = [t for t in todo if t not in done]
    print(len(todo), "cas restants", flush=True)
    with mp.Pool(4) as pool, open(options.out, "a", encoding="utf-8") as handle:
        for n, row in enumerate(pool.imap_unordered(job, todo, chunksize=8), 1):
            handle.write(json.dumps(row, default=float) + "\n")
            if n % 2000 == 0:
                print(n, flush=True)


if __name__ == "__main__":
    main()
