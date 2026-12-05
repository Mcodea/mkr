"""F28 / E1 (figé) : 40 cas de F27 (20 blanc, 20 AR(1), graine 2801, cas analysables) recalculés avec le moteur modifié PAR DÉFAUT (sans patch de banc) doivent redonner les lignes *_G2 publiées
(décisions discrètes identiques, flottants à 1e-6). Usage : python check_f28_equivalence.py f27.jsonl.gz sortie.json"""
import gzip
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f26 as g  # noqa: E402
import run_f28_common  # noqa: E402

run_f28_common.install()
g.f.adopt()


def diff(a, b, p=""):
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in set(a) | set(b):
            out += diff(a.get(k), b.get(k), p + "/" + k)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            out += diff(x, y, p + f"[{i}]")
    elif isinstance(a, float) and isinstance(b, float):
        if abs(a - b) > 1e-6 * max(1.0, abs(a)):
            out.append((p, a, b))
    elif a != b:
        out.append((p, a, b))
    return out


rows = [json.loads(l) for l in gzip.open(sys.argv[1], "rt", encoding="utf-8")]
phi = dict(g.NOISES)
result = dict(checked=0, differences=[])
random.seed(2801)
for noise in ("white", "ar09"):
    pool = [r for r in rows if "crash" not in r and "P0" in r.get(f"{noise}_G2", {})]
    for r in random.sample(pool, 20):
        new = g.one(r["family"], r["length"], r["snr"], phi[noise], r["index"])
        d = diff(r[f"{noise}_G2"], new)
        result["checked"] += 1
        result["differences"] += [dict(case=[r["family"], r["length"], r["snr"], r["index"]], noise=noise, path=x[0], published=x[1], recomputed=x[2]) for x in d]
result["ok"] = result["checked"] == 40 and not result["differences"]
text = json.dumps(result, indent=1, default=str)
print(text[:1500])
Path(sys.argv[2]).write_text(text, encoding="utf-8")
sys.exit(0 if result["ok"] else 1)
