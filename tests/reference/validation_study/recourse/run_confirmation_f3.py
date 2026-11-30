"""Confirmation de l'addendum 1 de `protocole-orientation-aide-F3.md` : orientation seule sur intégrateurs (indices 16000-16099), politiques v2 et v3.
  python run_confirmation_f3.py --out f3conf.jsonl"""
import argparse
import json
import multiprocessing as mp
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import run_factorial3 as r3  # noqa: E402
import run_orientation as ro  # noqa: E402
import trial_orientation  # noqa: E402

START, COUNT = 16000, 100


def case(family, length, snr, index):
    plant, info, ts, sigma, source_t, source_v, horizon = r3.build(family, length, snr, "white", index)
    row = dict(family=family, length=length, snr=snr, index=index)
    for policy in ("v2", "v3"):
        out = trial_orientation.orient(dict(trial=source_t, mvTolerance=ro.MV_TOL, policy=policy))
        row[policy] = dict(category=out["dynamics"]["category"], reason=out["dynamics"]["reason"])
    return row


def job(args):
    try:
        return case(*args)
    except Exception as error:
        return dict(family=args[0], length=args[1], snr=args[2], index=args[3], crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    options = parser.parse_args()
    todo = [(f, L, s, i) for i in range(START, START + COUNT) for f in ("I1", "I2") for L in (5, 8) for s in (50, 200)]
    with mp.Pool(4) as pool, open(options.out, "w", encoding="utf-8") as handle:
        for row in pool.imap_unordered(job, todo, chunksize=8):
            handle.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    main()
