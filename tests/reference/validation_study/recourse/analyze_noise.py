"""Critères K1-K4 de `protocole-bruit-colore-W9.md` (figé). Usage : python analyze_noise.py w9.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

SELF, INTEGRATING = ("P1", "P2", "P3", "P6"), ("I1", "I2")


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
ok = [r for r in rows if "G0" in r]
for r in ok:
    r["exploitable"] = safe(r, "G0") or safe(r, "G1")
res["exploitable"] = sum(r["exploitable"] for r in ok)
for arm in ("G0", "G1"):
    recs = [r for r in ok if rec(r, arm)]
    res[f"{arm}_inept"] = prop(sum(inept(r, arm) for r in recs), len(recs))
    res[f"{arm}_recommendations"] = len(recs)
cell = lambda noise=None, base=None: [r for r in ok if r["exploitable"] and (noise is None or r["noise"] in noise) and (base is None or r["base_rows"] == base)]
for noise in ("white", "ar05", "ar09"):
    for base in (20, 100):
        sub = cell((noise,), base)
        res[f"coverage_{noise}_n{base}"] = {a: prop(sum(safe(r, a) for r in sub), len(sub)) for a in ("G0", "G1")}
w = cell(("white",), 100)
res["K2_inept_G1_minus_G0_white_n100"] = boot([float(inept(r, "G1")) - float(inept(r, "G0")) for r in [r for r in ok if r["noise"] == "white" and r["base_rows"] == 100]])
res["K2_coverage_G1_minus_G0_white_n100"] = boot([float(safe(r, "G1")) - float(safe(r, "G0")) for r in w])
c = cell(("ar05", "ar09"), 100)
res["K3_coverage_G1_minus_G0_ar_n100"] = boot([float(safe(r, "G1")) - float(safe(r, "G0")) for r in c])
res["K4_short_baseline_identical"] = all(r["G0"]["selected"] == r["G1"]["selected"] for r in ok if r["base_rows"] == 20)
res["K4_differences"] = sum(r["G0"]["selected"] != r["G1"]["selected"] for r in ok if r["base_rows"] == 20)
res["information_inept_by_noise_G1"] = {nz: prop(sum(inept(r, "G1") for r in ok if r["noise"] == nz and rec(r, "G1")), sum(1 for r in ok if r["noise"] == nz and rec(r, "G1"))) for nz in ("white", "ar05", "ar09")}
res["information_by_family_ar09_n100"] = {f: dict(G0=sum(safe(r, "G0") for r in cell(("ar09",), 100) if r["family"] == f), G1=sum(safe(r, "G1") for r in cell(("ar09",), 100) if r["family"] == f),
                                                   n=sum(1 for r in cell(("ar09",), 100) if r["family"] == f)) for f in SELF + INTEGRATING}
v = dict(K1=res["G1_inept"]["ci"][1] <= 0.01 if res["G1_recommendations"] else False, K2=bool(res["K2_inept_G1_minus_G0_white_n100"]["ci"][1] <= 0.005 and res["K2_coverage_G1_minus_G0_white_n100"]["ci"][0] >= -0.01),
         K3=bool(res["K3_coverage_G1_minus_G0_ar_n100"]["ci"][0] is not None and res["K3_coverage_G1_minus_G0_ar_n100"]["ci"][0] >= 0.10), K4=res["K4_short_baseline_identical"])
v["adopted"] = all(v.values())
res["verdict"] = v
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
print(out)
