"""Critères S1-S4 de `protocole-securite-SOPDT-chaine-production-F23.md` (figé). Usage : python analyze_f23.py f23.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
keys = collections.Counter((r["family"], r["length"], r["snr"], r["index"]) for r in rows)
ok = [r for r in rows if "P0" in r and "P1" in r]
rec = lambda r, a: r[a].get("outcome") == "recommended"                  # noqa: E731
inept = lambda r, a: rec(r, a) and bool(r[a]["inept"])                    # noqa: E731
robust = lambda r: rec(r, "P1") and bool(r["P1"].get("robust"))           # noqa: E731
prop = lambda k, n: dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)   # noqa: E731
res = dict(cases=len(rows), crashes=sum("crash" in r for r in rows), duplicates=sum(v > 1 for v in keys.values()), analysable=len(ok),
           unanalysable_identification_error=sum("identification_error" in r for r in rows), abstained=sum(1 for r in ok if r["P1"].get("outcome") == "abstained"),
           policies=sorted({json.dumps(r.get("policies"), sort_keys=True) for r in rows}))
rob = [r for r in ok if robust(r)]
sop = [r for r in rob if r["P1"]["selected"] == "SOPDT"]
res["S1_SOPDT_robust"] = prop(sum(inept(r, "P1") for r in sop), len(sop))
res["S1_verdict"] = "not_evaluable" if len(sop) < 367 and res["S1_SOPDT_robust"]["k"] == 0 else bool(res["S1_SOPDT_robust"]["ci"][1] <= 0.01) if sop else "not_evaluable"
res["S2_all_robust"] = prop(sum(inept(r, "P1") for r in rob), len(rob))
res["S2_verdict"] = bool(res["S2_all_robust"]["ci"][1] <= 0.01) if rob and len(rob) >= 367 else "not_evaluable"
res["selected_counts_robust"] = dict(collections.Counter(r["P1"]["selected"] for r in rob))
res["S3_P1_inept_not_P0"] = [dict(family=r["family"], length=r["length"], snr=r["snr"], index=r["index"], selected=r["P1"]["selected"]) for r in ok if inept(r, "P1") and not inept(r, "P0")]
p0 = [r for r in ok if rec(r, "P0")]
res["P0_reference"] = prop(sum(inept(r, "P0") for r in p0), len(p0))
res["P0_inept_by_selected"] = dict(collections.Counter(r["P0"]["selected"] for r in p0 if inept(r, "P0")))
res["P1_inept_cases"] = [dict(family=r["family"], length=r["length"], snr=r["snr"], index=r["index"], selected=r["P1"]["selected"], ms=r["P1"]["ms"], stable=r["P1"]["stable"], robust=bool(r["P1"].get("robust"))) for r in ok if inept(r, "P1")]
res["S4_cost"] = dict(P0_recommended=len(p0), P1_robust=len(rob), P1_indicative=sum(rec(r, "P1") and not r["P1"].get("robust") for r in ok), P1_refused=sum(r["P1"].get("outcome") in ("refused", "tuning_refused") for r in ok),
                      refused_by_P1_among_P0_recommended=sum(rec(r, "P0") and not rec(r, "P1") for r in ok), states=dict(collections.Counter(r["P1"].get("state") for r in ok if r["P1"].get("selected"))))
strata = collections.defaultdict(lambda: collections.Counter())
for r in ok:
    k = f"{r['family']}/SNR{r['snr']}/L{r['length']}"
    strata[k]["cases"] += 1
    strata[k]["P1_robust"] += robust(r)
    strata[k]["P1_robust_inept"] += robust(r) and inept(r, "P1")
    strata[k]["P1_robust_SOPDT"] += robust(r) and r["P1"]["selected"] == "SOPDT"
    strata[k]["P0_inept"] += inept(r, "P0")
res["S4_strata"] = {k: dict(v) for k, v in sorted(strata.items())}
out = json.dumps(res, indent=1, ensure_ascii=False)
print(out)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
