"""Critères S1-S4 de `protocole-variation-estimee-compatibles-F12.md` (figé). Usage : python analyze_fitness10.py f12.jsonl [sortie.json]"""
import collections
import json
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
keys = collections.Counter((r["family"], r["snr"], r["index"]) for r in rows)
ok = [r for r in rows if "D0" in r]
rec = lambda r, a: r.get(a, {}).get("outcome") == "recommended"          # noqa: E731
inept = lambda r, a: rec(r, a) and bool(r[a]["inept"])                   # noqa: E731
safe = lambda r, a: rec(r, a) and not r[a]["inept"]                      # noqa: E731
prop = lambda k, n: dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)   # noqa: E731


def boot(values, seed=20261202):
    d = np.asarray(values, float)
    if not len(d):
        return dict(n=0, diff=None, ci=[None, None])
    g = np.random.default_rng(seed)
    b = [d[g.integers(0, len(d), len(d))].mean() for _ in range(2000)]
    return dict(n=int(len(d)), diff=float(d.mean()), ci=[float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))])


res = dict(cases=len(rows), crashes=sum("crash" in r for r in rows), duplicates=sum(v > 1 for v in keys.values()), analysable=len(ok))
for a in ("D0", "E2", "E3"):
    R = [r for r in ok if rec(r, a)]
    res[f"{a}_recommendations"] = len(R)
    res[f"{a}_inept"] = prop(sum(inept(r, a) for r in R), len(R))
    sop = [r for r in R if r[a]["selected"] == "SOPDT"]
    res[f"{a}_inept_SOPDT"] = prop(sum(inept(r, a) for r in sop), len(sop))
groups = dict(P2_P3_P6_snr200=lambda r: r["family"] in ("P2", "P3", "P6") and r["snr"] == 200, P5_mild=lambda r: r["family"] == "P5" and abs(r["kappa"]) <= 0.23, P1=lambda r: r["family"] == "P1")
for name, sel in groups.items():
    sub = [r for r in ok if sel(r)]
    res[f"coverage_E3_minus_D0_{name}"] = boot([float(safe(r, "E3")) - float(safe(r, "D0")) for r in sub])
res["coverage_E3_minus_E2_all"] = boot([float(safe(r, "E3")) - float(safe(r, "E2")) for r in ok])
res["inept_E3_minus_E2_all"] = boot([float(inept(r, "E3")) - float(inept(r, "E2")) for r in ok])
common = [r for r in ok if safe(r, "E3") and safe(r, "E2") and r["E3"].get("responseSeconds") and r["E2"].get("responseSeconds")]
res["response_time_ratio_E3_over_E2"] = dict(n=len(common), median=statistics.median([r["E3"]["responseSeconds"] / r["E2"]["responseSeconds"] for r in common]) if common else None)
res["coverage_all"] = {a: prop(sum(safe(r, a) for r in ok), len(ok)) for a in ("D0", "E2", "E3")}
sopn = res["E3_inept_SOPDT"]["n"]
v = dict(S1_all=bool(res["E3_recommendations"]) and res["E3_inept"]["ci"][1] <= 0.01,
         S1_SOPDT=("not_evaluable" if sopn < 367 else res["E3_inept_SOPDT"]["ci"][1] <= 0.01),
         S2a=res["coverage_E3_minus_D0_P2_P3_P6_snr200"]["ci"][0] >= 0.20, S2b=res["coverage_E3_minus_D0_P5_mild"]["ci"][0] >= 0.20,
         S3_cost=res["coverage_E3_minus_E2_all"]["ci"][0] >= -0.03, S3_P1=res["coverage_E3_minus_D0_P1"]["ci"][0] >= -0.03, S3_inept=res["inept_E3_minus_E2_all"]["ci"][1] <= 0.005)
v["adopted"] = all(x is True or x == "not_evaluable" for x in v.values())
res["verdict"] = v
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
print(out)
