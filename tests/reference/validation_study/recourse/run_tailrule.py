"""Étude W3 du protocole `protocole-regle-queue-integrateur.md` (figé avant ce code) : R0 (règle actuelle, 3 tolérances), R1 (tail_test HAC), R1n (MCO classique), R2 (orientation v2).
  python run_tailrule.py --out w3.jsonl      Indices 8000-8099. Générateurs de run_orientation.py."""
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
import integrator  # noqa: E402
import run_orientation as ro  # noqa: E402
import tail_test  # noqa: E402
import trial_orientation  # noqa: E402
from study import AMPLITUDE, BASELINE_ROWS  # noqa: E402

START, COUNT = 8000, 100
FAMILIES = ro.SELF + ro.INTEGRATING
LENGTHS = (2, 3, 5, 8)
SNRS = (5, 20, 50, 200)
NOISES = (("white", 0.0), ("ar05", 0.5), ("ar09", 0.9))
DISTURBANCES = ("none", "drift2", "drift5", "load_step")
FACTORS = (0.3, 1.0, 3.0)


def ar1(n, phi, sigma, rng):
    if phi == 0.0:
        return sigma * rng.standard_normal(n)
    e = rng.standard_normal(n) * sigma * math.sqrt(1 - phi ** 2)
    x = np.empty(n); x[0] = rng.standard_normal() * sigma
    for i in range(1, n):
        x[i] = phi * x[i - 1] + e[i]
    return x


def case(family, length, snr, noise, disturbance, index):
    phi = dict(NOISES)[noise]
    rng = np.random.default_rng([sum(map(ord, family)), length, snr, int(phi * 10), sum(map(ord, disturbance)), index, 83])
    plant, info, ts, n_post, asymptote = ro.draw(family, length, rng)
    n = BASELINE_ROWS + n_post
    u = np.zeros(n); u[BASELINE_ROWS:] = AMPLITUDE
    drive = u.copy()
    if disturbance == "load_step":
        drive[BASELINE_ROWS + n_post // 2:] += 0.1 * AMPLITUDE            # perturbation de charge non enregistrée dans la commande
    clean = plant.simulate(drive, ts)
    undisturbed = plant.simulate(u, ts)
    final = float(clean[-1] if disturbance != "load_step" else undisturbed[-1])
    sigma = abs(float(undisturbed[-1])) / snr
    pv = 50.0 + clean + ar1(n, phi, sigma, rng)
    if disturbance.startswith("drift"):
        slope = float(disturbance[5:]) / 100 * abs(float(undisturbed[-1])) / n_post
        pv[BASELINE_ROWS:] += slope * np.arange(1, n_post + 1) * math.copysign(1, float(undisturbed[-1]))   # dérive de charge dans le sens de la réponse, depuis l'échelon
    source = ro.csv_source(0, ts, u, pv)
    truth = "integrating" if family in ro.INTEGRATING else ("confounded" if disturbance != "none" else None)
    settled = None if asymptote is None else bool(abs(float(undisturbed[-1]) - asymptote) <= 0.05 * abs(asymptote))
    if truth is None:
        truth = "self_regulating_settled" if settled else "self_regulating_unsettled"
    row = dict(family=family, length=length, snr=snr, noise=noise, disturbance=disturbance, index=index, truth=truth)
    try:
        suggestion = fopdt.suggest_pv_tolerance(source, ro.MV_TOL)
        tolerance = suggestion["tolerance"]
        step = fopdt.read_step(source, ro.MV_TOL, tolerance)
    except ValueError as error:
        return {**row, "readable": False, "error": str(error)}
    gain, delay, _ = integrator.estimate(step)
    sign = math.copysign(1, gain * step.amplitude)
    m = len(step.observations)
    window = max(2, m // 8)
    change = sign * (float(np.mean(step.observations[-window:])) - float(np.mean(step.observations[-2 * window:-window])))
    row.update(readable=True, **{f"r0_{f}": bool(change > 4 * f * tolerance) for f in FACTORS})
    r1 = tail_test.integrating_evidence(step.times, step.observations, delay, sign, True)
    r1n = tail_test.integrating_evidence(step.times, step.observations, delay, sign, False)
    r3 = tail_test.integrating_evidence(step.times, step.observations, delay, sign, True, rule="no_slowdown")        # candidate du protocole v2
    row.update(r1=r1["state"], r1n=r1n["state"], r1_reason=r1["reason"], r3=r3["state"], r3_reason=r3["reason"])
    row["r2"] = trial_orientation.orient(dict(trial=source, mvTolerance=ro.MV_TOL, policy="v2"))["dynamics"]["category"]
    return row


def job(args):
    try:
        return case(*args)
    except Exception as error:
        return dict(key=list(map(str, args)), crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--count", type=int, default=COUNT)
    parser.add_argument("--v2", action="store_true", help="protocole v2 : indices 8100-8199, L {3,5,8}, SNR {20,50,200}, perturbations {none, drift5, load_step}")
    options = parser.parse_args()
    start, lengths, snrs, disturbances = (8100, (3, 5, 8), (20, 50, 200), ("none", "drift5", "load_step")) if options.v2 else (START, LENGTHS, SNRS, DISTURBANCES)
    todo = [(f, L, s, nz, d, i) for i in range(start, start + options.count) for f in FAMILIES for L in lengths for s in snrs for nz, _ in NOISES for d in disturbances]
    done = set()
    if Path(options.out).exists():                         # reprise après interruption du conteneur : cas déjà calculés ignorés (aucun effet sur les résultats)
        for line in Path(options.out).read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
                done.add((r["family"], r["length"], r["snr"], r["noise"], r["disturbance"], r["index"]))
            except (ValueError, KeyError):
                pass
    todo = [t for t in todo if t not in done]
    print(len(todo), "cas restants", flush=True)
    with mp.Pool(4) as pool, open(options.out, "a", encoding="utf-8") as handle:
        for n, row in enumerate(pool.imap_unordered(job, todo, chunksize=16), 1):
            handle.write(json.dumps(row, default=float) + "\n")
            if n % 10000 == 0:
                print(n, flush=True)


if __name__ == "__main__":
    main()
