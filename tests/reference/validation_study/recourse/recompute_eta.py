"""Recalcule η avec la frontière à masque de stabilité (truth2.frontier corrigée) pour des résultats déjà produits. Ne modifie QUE le champ `eta` ; le fichier d'origine est conservé.
Usage : python recompute_eta.py entree.jsonl sortie.jsonl"""
import json
import multiprocessing as mp
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import evaluate  # noqa: E402
import truth2  # noqa: E402


def fix(line):
    row = json.loads(line)
    if any(k in row for k in ("crash", "identification_error", "wrapper_error")) or "candidates" not in row:
        return json.dumps(row)
    c = evaluate.build_case(row["info"]["population"], row["snr"], row["index"])
    ms, ki, stable = truth2.frontier(c["plant"], c["ts"])
    for name in ("A", "B"):
        m = row.get(name)
        if m and m.get("valid"):
            m["eta_v1_unstable_frontier"] = m.get("eta")
            m["eta"] = truth2.efficiency(ms, ki, stable, m["ki"], m["ms"])
    return json.dumps(row)


if __name__ == "__main__":
    lines = Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()
    with mp.Pool(4) as pool:
        out = pool.map(fix, lines, chunksize=20)
    Path(sys.argv[2]).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(len(out), "lignes")
