"""Critères C1-C4 de `protocole-second-pole-SOPDT-F13.md` (figé). Usage : python analyze_fitness11.py f13.jsonl [sortie.json]"""
import collections
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
keys = collections.Counter((r["family"], r["snr"], r["index"]) for r in rows)
ok = [r for r in rows if "D0" in r]
rec = lambda r, a: r[a].get("outcome") == "recommended"                  # noqa: E731
inept = lambda r, a: rec(r, a) and bool(r[a]["inept"])                    # noqa: E731
prop = lambda k, n: dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)   # noqa: E731
res = dict(cases=len(rows), crashes=sum("crash" in r for r in rows), duplicates=sum(v > 1 for v in keys.values()), analysable=len(ok),
           policies=sorted({json.dumps(r.get("policies"), sort_keys=True) for r in rows}))
sop = [r for r in ok if r["D0"].get("selected") == "SOPDT"]
sop_rec1 = [r for r in sop if rec(r, "D1")]
sop_rec0 = [r for r in sop if rec(r, "D0")]
res["SOPDT_selected"] = len(sop)
res["D0_inept_SOPDT"] = prop(sum(inept(r, "D0") for r in sop_rec0), len(sop_rec0))
res["D1_inept_SOPDT"] = prop(sum(inept(r, "D1") for r in sop_rec1), len(sop_rec1))
res["C2_D1_inept_not_D0"] = [dict(family=r["family"], snr=r["snr"], index=r["index"]) for r in sop if inept(r, "D1") and not inept(r, "D0")]
strata = {}
for name, sel in (("se_tau2_rel_ge_0.3", lambda r: (r.get("seTau2Relative") or 0) >= 0.3), ("se_tau2_rel_lt_0.3", lambda r: r.get("seTau2Relative") is not None and r["seTau2Relative"] < 0.3)):
    sub = [r for r in sop if sel(r)]
    r0, r1 = [r for r in sub if rec(r, "D0")], [r for r in sub if rec(r, "D1")]
    strata[name] = dict(cases=len(sub), D0_inept=prop(sum(inept(r, "D0") for r in r0), len(r0)), D1_inept=prop(sum(inept(r, "D1") for r in r1), len(r1)),
                        extra_refusals=sum(rec(r, "D0") and not rec(r, "D1") for r in sub))
res["C3_strata"] = strata
both = [r for r in sop if rec(r, "D0") and rec(r, "D1")]
res["C4_extra_refusals"] = dict(n=len(sop_rec0), refused_by_D1=sum(rec(r, "D0") and not rec(r, "D1") for r in sop), recommended_by_D1_only=sum(rec(r, "D1") and not rec(r, "D0") for r in sop))
res["C4_response_ratio_D1_over_D0"] = dict(n=len(both), median=statistics.median([r["D1"]["responseSeconds"] / r["D0"]["responseSeconds"] for r in both]) if both else None)
n1 = res["D1_inept_SOPDT"]["n"]
v = dict(C1=("not_evaluable" if n1 < 367 else res["D1_inept_SOPDT"]["ci"][1] <= 0.01), C2=len(res["C2_D1_inept_not_D0"]) == 0)
v["adopt_D1"] = v["C1"] is True and v["C2"] is True
res["verdict"] = v
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
print(out)
