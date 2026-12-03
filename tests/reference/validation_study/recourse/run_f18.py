"""F18 (protocole-integrateurs-chaine-production-F18.md, figé avant ce code) : chaîne de production (orientation v3 + comparaison des familles, bras V ; bras A1 = intégrateur seul) de `run_factorial3.run_case`,
politiques ADOPTÉES fixées et enregistrées, I1/I2 x SNR {20,50} x L {2,3,5,8}, bruit blanc, indices 81000-81199. Reprise JSONL.
Usage : python run_f18.py --out f18.jsonl [--max N]"""
import argparse
import json
import multiprocessing as mp
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import fopdt  # noqa: E402
import run_factorial3 as bench  # noqa: E402  (applique les politiques historiques à l'import : annulé ci-dessous)
import validation_gate  # noqa: E402

START, COUNT = 81000, 200
FAMILIES, SNRS, LENGTHS = ("I1", "I2"), (20, 50), (2, 3, 5, 8)


def adopt():
    fopdt.COLORED_NOISE_POLICY = "effective_dof"
    validation_gate.NOISE_AWARE_RESIDUALS = True
    assert fopdt.COLORED_NOISE_POLICY == "effective_dof" and validation_gate.NOISE_AWARE_RESIDUALS is True


def job(args):
    adopt()
    family, length, snr, index = args
    try:
        row = bench.run_case(family, length, snr, "white", index)
    except Exception as error:
        return dict(family=family, length=length, snr=snr, noise="white", index=index, crash=f"{type(error).__name__}: {error}")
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
