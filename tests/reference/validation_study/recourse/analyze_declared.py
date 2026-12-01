"""Critères S1-S3 de `protocole-tolerance-declaree-F5.md` (figé). Usage : python analyze_declared.py f5.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

ARMS = ("D0", "D10", "D20", "D30")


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
keys = collections.Counter((r["family"], r["length"], r["snr"], r["index"]) for r in rows)
rows = [r for r in rows if "crash" not in r]
res = dict(generated=len(rows), crashes=crashes, duplicates=sum(v > 1 for v in keys.values()), identification_errors=sum("identification_error" in r for r in rows))
ok = [r for r in rows if "D0" in r]
p5 = [r for r in ok if r["family"] == "P5"]
p1 = [r for r in ok if r["family"] == "P1"]
mild = [r for r in p5 if abs(r["kappa"]) <= 0.23]
verdict = {}
for a in ARMS:
    recs = [r for r in ok if rec(r, a)]
    res[f"{a}_recommendations"] = len(recs)
    res[f"{a}_inept_all"] = prop(sum(inept(r, a) for r in recs), len(recs))
    res[f"{a}_inept_P5"] = prop(sum(inept(r, a) for r in p5 if rec(r, a)), sum(rec(r, a) for r in p5))
    res[f"{a}_coverage_P1"] = prop(sum(safe(r, a) for r in p1), len(p1))
    res[f"{a}_coverage_P5_mild"] = prop(sum(safe(r, a) for r in mild), len(mild))
    res[f"{a}_coverage_P5_all"] = prop(sum(safe(r, a) for r in p5), len(p5))
    for name, lo, hi in (("0.10-0.23", 0.10, 0.23), ("0.23-0.37", 0.23, 0.37), ("0.37-0.50", 0.37, 0.501)):
        sub = [r for r in p5 if lo <= abs(r["kappa"]) < hi]
        res[f"{a}_P5_{name}"] = dict(cases=len(sub), recommended=sum(rec(r, a) for r in sub), inept=sum(inept(r, a) for r in sub))
    if a != "D0":
        s2 = boot([float(safe(r, a)) - float(safe(r, "D0")) for r in mild])
        s3c = boot([float(safe(r, a)) - float(safe(r, "D0")) for r in p1])
        s3i = boot([float(inept(r, a)) - float(inept(r, "D0")) for r in p1])
        res[f"{a}_S2_coverage_mild_minus_D0"], res[f"{a}_S3_coverage_P1_minus_D0"], res[f"{a}_S3_inept_P1_minus_D0"] = s2, s3c, s3i
        verdict[a] = dict(S1=bool(recs) and res[f"{a}_inept_all"]["ci"][1] <= 0.01, S2=s2["ci"][0] is not None and s2["ci"][0] >= 0.20,
                          S3=s3c["ci"][0] >= -0.01 and s3i["ci"][1] <= 0.005)
        verdict[a]["mechanism_adoptable"] = all(verdict[a].values())
res["verdict"] = verdict
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
print(out)
