"""Pilote N37 (protocole-non-regression-K-B-N37.md, figé avant ce code) : calcule un échantillon reproductible de cas d'un banc ancien avec le moteur du dépôt `--root`.
  python run_n37.py --root RACINE_DU_DEPOT --bench run_families --out F.jsonl [--f7] [--workers 4] [--max-seconds 540]
Échantillon : random.Random(37).sample de la liste canonique `todo` du banc (évaluée à partir du code source du banc, inchangé), 40 clés (tout le banc si moins). Reprise : clés déjà présentes ignorées."""
import argparse
import importlib
import json
import multiprocessing as mp
import random
import re
import sys
import time
from pathlib import Path

SAMPLE = 40


def canonical_keys(module, start, count):
    source = Path(module.__file__).read_text(encoding="utf-8")
    match = re.search(r"^    todo = (\[.*\])$", source, flags=re.M)
    expression = match[1].replace("if (f, L, s, i) not in done", "").replace("if (f, L, s, nz, i) not in done", "").replace("if (f, s, i) not in done", "") \
        .replace("if (f, p, s, i) not in done", "").replace("if (L, s, i) not in done", "")
    namespace = dict(vars(module), start=start, count=count)
    return [tuple(k) for k in eval(expression, namespace)]                      # noqa: S307 - expression lue dans un banc du dépôt, rendue sans filtre `done`


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--bench", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--f7", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--max-seconds", type=float, default=540)
    options = parser.parse_args()
    here = Path(options.root).resolve() / "tests" / "reference" / "validation_study" / "recourse"
    sys.path.insert(0, str(here))
    module = importlib.import_module(options.bench)
    assert Path(module.__file__).resolve().parent == here, module.__file__
    start, count = (23000, 150) if options.f7 else (getattr(module, "START", 0), getattr(module, "COUNT", 0))
    keys = canonical_keys(module, start, count)
    sample = random.Random(37).sample(keys, min(SAMPLE, len(keys)))
    out = Path(options.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            try:
                done.add(tuple(json.loads(line)["n37Key"]))
            except (ValueError, KeyError):
                pass
    todo = [k for k in sample if k not in done]
    print(options.bench, len(keys), "cas canoniques,", len(sample), "échantillon,", len(todo), "restants", flush=True)
    deadline = time.time() + options.max_seconds
    with mp.Pool(options.workers) as pool, out.open("a", encoding="utf-8") as handle:
        for key, row in zip(todo, pool.imap(module.job, todo, chunksize=1)):
            row["n37Key"] = list(key)
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()
            if time.time() > deadline:
                pool.terminate()
                print("tranche épuisée : relancer pour reprendre", flush=True)
                return


if __name__ == "__main__":
    main()
