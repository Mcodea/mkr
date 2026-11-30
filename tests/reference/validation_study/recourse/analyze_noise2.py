"""Critères K1'-K3' de `protocole-bruit-colore-W9b.md` (figé). Usage : python analyze_noise2.py w9b.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

SELF, INTEGRATING = ("P1", "P2", "P3", "P6"), ("I1", "I2")
ARMS = ("G0", "G1", "G1E")


def prop(k, n):
    return dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)


def rec(r, a):
    return r.get(a, {}).get("outcome") == "recommended"


def inept(r, a):
    return rec(r, a) and bool(r[a]["inept"])


def safe(r, a):
    return rec(r, a) and not r[a]["inept"]


def boot(values, seed=20261130):
    d = np.asarray(values, float)
    if not len(d):
        return dict(n=0, diff=None, ci=[None, None])
    rng = np.random.default_rng(seed)
    b = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
    return dict(n=int(len(d)), diff=float(d.mean()), ci=[float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))])


rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
crashes = sum("crash" in r for r in rows)
rows = [r for r in rows if "crash" not in r]
keys = collections.Counter((r["family"], r["length"], r["snr"], r["noise"], r["base_rows"], r["index"]) for r in rows)
res = dict(generated=len(rows), crashes=crashes, duplicates=sum(v > 1 for v in keys.values()), identification_errors=sum("identification_error" in r for r in rows))
ok = [r for r in rows if "G0" in r and "G1E" in r]
for r in ok:
    r["exploitable"] = any(safe(r, a) for a in ARMS)
res["exploitable"] = sum(r["exploitable"] for r in ok)
for a in ARMS:
    recs = [r for r in ok if rec(r, a)]
    res[f"{a}_inept"] = prop(sum(inept(r, a) for r in recs), len(recs))
    ar = [r for r in recs if r["noise"] in ("ar05", "ar09")]
    res[f"{a}_inept_ar"] = prop(sum(inept(r, a) for r in ar), len(ar))
    res[f"{a}_recommendations"] = len(recs)
    res[f"{a}_uncertainty_quantified"] = prop(sum(bool(r[a].get("uncertaintyQuantified")) for r in recs), len(recs))
cell = lambda noise=None, base=None: [r for r in ok if r["exploitable"] and (noise is None or r["noise"] in noise) and (base is None or r["base_rows"] == base)]
for noise in ("white", "ar05", "ar09"):
    for base in (20, 100):
        sub = cell((noise,), base)
        res[f"coverage_{noise}_n{base}"] = {a: prop(sum(safe(r, a) for r in sub), len(sub)) for a in ARMS}
for noise in ("white", "ar05", "ar09"):
    res[f"inept_by_noise_G1E_{noise}"] = prop(sum(inept(r, "G1E") for r in ok if r["noise"] == noise and rec(r, "G1E")), sum(1 for r in ok if r["noise"] == noise and rec(r, "G1E")))
whole = [r for r in ok if r["noise"] == "white" and r["base_rows"] == 100]
res["K2_inept_G1E_minus_G0_white_n100"] = boot([float(inept(r, "G1E")) - float(inept(r, "G0")) for r in whole])
res["K2_coverage_G1E_minus_G0_white_n100"] = boot([float(safe(r, "G1E")) - float(safe(r, "G0")) for r in cell(("white",), 100)])
res["K3_coverage_G1E_minus_G0_ar_n100"] = boot([float(safe(r, "G1E")) - float(safe(r, "G0")) for r in cell(("ar05", "ar09"), 100)])
res["information_G1E_minus_G1_coverage"] = boot([float(safe(r, "G1E")) - float(safe(r, "G1")) for r in ok if r["exploitable"]])
res["information_inept_by_family_G1E"] = {f: prop(sum(inept(r, "G1E") for r in ok if r["family"] == f and rec(r, "G1E")), sum(1 for r in ok if r["family"] == f and rec(r, "G1E"))) for f in SELF + INTEGRATING}
v = dict(K1_all=bool(res["G1E_recommendations"]) and res["G1E_inept"]["ci"][1] <= 0.01, K1_ar=bool(res["G1E_inept_ar"]["n"]) and res["G1E_inept_ar"]["ci"][1] <= 0.01,
         K2=bool(res["K2_inept_G1E_minus_G0_white_n100"]["ci"][1] <= 0.005 and res["K2_coverage_G1E_minus_G0_white_n100"]["ci"][0] >= -0.01),
         K3=bool(res["K3_coverage_G1E_minus_G0_ar_n100"]["ci"][0] is not None and res["K3_coverage_G1E_minus_G0_ar_n100"]["ci"][0] >= 0.10))
v["adopted"] = all(v.values())
res["verdict"] = v
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
print(out)
