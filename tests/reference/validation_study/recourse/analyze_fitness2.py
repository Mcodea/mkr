"""Critères S1-S3 de `protocole-aptitude-estimee-F9b.md` (figé, addendum 1) : V0, S1-S3. Usage : python analyze_fitness2.py f9b.jsonl [sortie.json]"""
import collections
import json
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402


def prop(k, n):
    return dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)


def rec(r, a):
    return r.get(a, {}).get("outcome") == "recommended"


def inept(r, a):
    return rec(r, a) and bool(r[a]["inept"])


def safe(r, a):
    return rec(r, a) and not r[a]["inept"]


def boot(values, seed=20261201):
    d = np.asarray(values, float)
    if not len(d):
        return dict(n=0, diff=None, ci=[None, None])
    rng = np.random.default_rng(seed)
    b = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
    return dict(n=int(len(d)), diff=float(d.mean()), ci=[float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))])


rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
crashes = sum("crash" in r for r in rows)
keys = collections.Counter((r["family"], r["snr"], r["index"]) for r in rows)
rows = [r for r in rows if "crash" not in r]
ok = [r for r in rows if "D0" in r]
res = dict(generated=len(rows), crashes=crashes, duplicates=sum(v > 1 for v in keys.values()), identification_errors=sum("identification_error" in r for r in rows))
for a in ("D0", "E2"):
    recs = [r for r in ok if rec(r, a)]
    res[f"{a}_recommendations"] = len(recs)
    res[f"{a}_inept"] = prop(sum(inept(r, a) for r in recs), len(recs))
    res[f"{a}_coverage_by_family_snr"] = {f"{f}|{s}": prop(sum(safe(r, a) for r in ok if r["family"] == f and r["snr"] == s), sum(1 for r in ok if r["family"] == f and r["snr"] == s)) for f in ("P1", "P2", "P3", "P5", "P6") for s in (20, 50, 200)}
apt = [r for r in ok if rec(r, "E2") and r["E2"].get("route") == "fit_for_control"]
res["E2_aptitude_route"] = dict(recommendations=len(apt), inept=prop(sum(bool(r["E2"]["inept"]) for r in apt), len(apt)),
                              estimated_variation_median=statistics.median([r["E2"]["estimatedVariation"] for r in apt]) if apt else None)
groups = dict(P2_P3_P6_snr200=lambda r: r["family"] in ("P2", "P3", "P6") and r["snr"] == 200, P5_mild=lambda r: r["family"] == "P5" and abs(r["kappa"]) <= 0.23, P1=lambda r: r["family"] == "P1")
for name, sel in groups.items():
    sub = [r for r in ok if sel(r)]
    res[f"S2S3_coverage_E2_minus_D0_{name}"] = boot([float(safe(r, "E2")) - float(safe(r, "D0")) for r in sub])
    res[f"coverage_{name}"] = {a: prop(sum(safe(r, a) for r in sub), len(sub)) for a in ("D0", "E2")}
res["S3_inept_P1_E2_minus_D0"] = boot([float(inept(r, "E2")) - float(inept(r, "D0")) for r in ok if r["family"] == "P1"])
common = [r for r in ok if safe(r, "E2") and safe(r, "D0") and r["E2"].get("responseSeconds") and r["D0"].get("responseSeconds")]
res["information_response_time_ratio_E2_over_D0"] = dict(n=len(common), median=statistics.median([r["E2"]["responseSeconds"] / r["D0"]["responseSeconds"] for r in common]) if common else None)
res["information_states"] = {s: sum(1 for r in ok for a in r["assessments"].values() if a["state"] == s) for s in ("compatible", "insufficient_data", "fit_for_control", "unfit")}
sop = [r for r in ok if rec(r, "D0") and r["D0"].get("selected") == "SOPDT"]
res["V0_D0_inept_SOPDT"] = prop(sum(inept(r, "D0") for r in sop), len(sop))
v = dict(V0_all=bool(res["D0_recommendations"]) and res["D0_inept"]["ci"][1] <= 0.01, V0_SOPDT=bool(sop) and res["V0_D0_inept_SOPDT"]["ci"][1] <= 0.01, S1_all=bool(res["E2_recommendations"]) and res["E2_inept"]["ci"][1] <= 0.01, S1_aptitude=bool(apt) and res["E2_aptitude_route"]["inept"]["ci"][1] <= 0.01,
         S2a=res["S2S3_coverage_E2_minus_D0_P2_P3_P6_snr200"]["ci"][0] is not None and res["S2S3_coverage_E2_minus_D0_P2_P3_P6_snr200"]["ci"][0] >= 0.20,
         S2b=res["S2S3_coverage_E2_minus_D0_P5_mild"]["ci"][0] is not None and res["S2S3_coverage_E2_minus_D0_P5_mild"]["ci"][0] >= 0.20,
         S3=bool(res["S2S3_coverage_E2_minus_D0_P1"]["ci"][0] >= -0.01 and res["S3_inept_P1_E2_minus_D0"]["ci"][1] <= 0.005))
v["adopted"] = all(v[k] for k in ("S1_all", "S1_aptitude", "S2a", "S2b", "S3"))
res["verdict"] = v
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
print(out)
