"""Expérience pré-enregistrée `docs/science/lot4/protocole-classification-reponse.md` : classification intégrateur / autorégulant / indéterminé de la réponse indicielle.
Autorégulants : P1, P2, P3, P6 du générateur de l'étude. Intégrateurs (définis ICI, avant exécution) : I1 = K exp(-theta s)/s ; I2 = K exp(-theta s)/(s (T s + 1)), avec
T0 = 10^U(log10 2, log10 200), theta = T0 10^U(log10 0,05, log10 2), T = T0 (I2), pente telle que K A (10 theta) = 1 (A = 5) ; pas ts = max(theta/5 arrondi, 0,04) ;
durée après l'échelon = L (theta + 10 theta) = 11 L theta. Autorégulants : durée = L (tau + theta), pas ts = max(tau/50, 0,04) comme l'étude.
Bruit blanc sigma = |réponse finale| / SNR. Indices 5000-5099 par cellule. Usage : python run_classification.py --out classification.jsonl"""
import argparse
import json
import math
import multiprocessing as mp
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import plants  # noqa: E402
import response_class  # noqa: E402
import study  # noqa: E402
from study import AMPLITUDE  # noqa: E402

SELF = ("P1", "P2", "P3", "P6")
INTEGRATING = ("I1", "I2")
LENGTHS = (3, 5, 8)
SNRS = (20, 50, 200, 1000)
START, COUNT = 5000, 100


def build(family, length, snr, index):
    rng = np.random.default_rng([sum(map(ord, family)), length, snr, index])
    if family in SELF:
        plant, info = study.draw_plant(family, rng)
        ts = max(round(info["tau"] / 50, 3), 0.04)
        n_post = max(int(math.ceil(length * (info["tau"] + info["theta"]) / ts)), 40)
    else:
        t0 = 10 ** rng.uniform(math.log10(2), math.log10(200))
        theta = t0 * 10 ** rng.uniform(math.log10(0.05), math.log10(2))
        sign = float(rng.choice([-1.0, 1.0]))
        k = sign / (AMPLITUDE * 10 * theta)
        den = (1.0, 0.0) if family == "I1" else (t0, 1.0, 0.0)
        plant = plants.Plant(k, (1.0,), den, theta)
        info = dict(population=family, theta=theta, t0=t0, slope=k)
        ts = max(round(theta / 5, 3), 0.04)
        n_post = max(int(math.ceil(length * 11 * theta / ts)), 40)
    n = study.BASELINE_ROWS + n_post
    u = np.zeros(n); u[study.BASELINE_ROWS:] = AMPLITUDE
    clean = plant.simulate(u, ts)
    final = abs(float(clean[-1]))
    sigma = final / snr
    source, _, _, _ = study.make_trial(plant, ts, n_post, AMPLITUDE, sigma, rng)
    return source, info, ts, n_post


def run_case(family, length, snr, index):
    source, info, ts, n_post = build(family, length, snr, index)
    out = response_class.classify(dict(trial=source, mvTolerance=1e-3 * AMPLITUDE))
    return dict(family=family, length=length, snr=snr, index=index, truth="integrating" if family in INTEGRATING else "self_regulating", samples=n_post,
                category=out["category"], reason=out["reason"], slopes=out.get("slopes"))


def job(args):
    try:
        return run_case(*args)
    except Exception as error:
        return dict(family=args[0], length=args[1], snr=args[2], index=args[3], crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    options = parser.parse_args()
    todo = [(f, L, s, i) for f in SELF + INTEGRATING for L in LENGTHS for s in SNRS for i in range(START, START + COUNT)]
    print(len(todo), "cas", flush=True)
    with mp.Pool(4) as pool, open(options.out, "w", encoding="utf-8") as handle:
        for n, row in enumerate(pool.imap_unordered(job, todo, chunksize=8), 1):
            handle.write(json.dumps(row, default=float) + "\n")
            if n % 1000 == 0:
                print(n, flush=True)


if __name__ == "__main__":
    main()
