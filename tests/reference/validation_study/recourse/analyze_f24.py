"""Critères T1-T3 de `protocole-compromis-par-objectif-F24.md` (figé). Usage : python analyze_f24.py f24.jsonl [sortie.json]"""
import collections
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

OBJECTIVES = ("robust", "balanced", "performance")
rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
keys = collections.Counter((r["family"], r["length"], r["snr"], r["index"]) for r in rows)
ok = [r for r in rows if "P1" in r and r["P1"].get("byObjective")]
rec = lambda e: e.get("outcome") == "recommended"                         # noqa: E731
robust = lambda e: rec(e) and bool(e.get("robust"))                       # noqa: E731
prop = lambda k, n: dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)   # noqa: E731
res = dict(cases=len(rows), crashes=sum("crash" in r for r in rows), duplicates=sum(v > 1 for v in keys.values()), analysable=len(ok),
           unanalysable_identification_error=sum("identification_error" in r for r in rows), abstained=sum(1 for r in rows if "P1" in r and not r["P1"].get("byObjective")),
           policies=sorted({json.dumps(r.get("policies"), sort_keys=True) for r in rows}))
for o in OBJECTIVES:
    rob = [r for r in ok if robust(r["P1"]["byObjective"][o])]
    k = sum(bool(r["P1"]["byObjective"][o]["inept"]) for r in rob)
    p = prop(k, len(rob))
    res["T1_" + o] = dict(p, verdict="not_evaluable" if len(rob) < 367 and k == 0 else bool(p["ci"][1] <= 0.01) if rob else "not_evaluable",
                          inept_cases=[dict(family=r["family"], length=r["length"], snr=r["snr"], index=r["index"], selected=r["P1"]["selected"], ms=r["P1"]["byObjective"][o]["ms"]) for r in rob if r["P1"]["byObjective"][o]["inept"]])
    res["refusals_" + o] = sum(not rec(r["P1"]["byObjective"][o]) for r in ok)
    res["recommended_" + o] = sum(rec(r["P1"]["byObjective"][o]) for r in ok)


def ratio(a, b):
    xs = []
    for r in ok:
        ea, eb = r["P1"]["byObjective"][a], r["P1"]["byObjective"][b]
        if all(rec(e) and e.get("stable") and e.get("iae") for e in (ea, eb)):
            xs.append(ea["iae"] / eb["iae"])
    xs.sort()
    q = lambda p: xs[min(len(xs) - 1, int(p * len(xs)))] if xs else None   # noqa: E731
    return dict(n=len(xs), median=statistics.median(xs) if xs else None, p10=q(0.1), p90=q(0.9), max=xs[-1] if xs else None)


res["T3_iae_performance_over_balanced"] = ratio("performance", "balanced")
res["T3_iae_balanced_over_robust"] = ratio("balanced", "robust")
res["T3_iae_performance_over_robust"] = ratio("performance", "robust")
trip = [r for r in ok if all(rec(r["P1"]["byObjective"][o]) and r["P1"]["byObjective"][o].get("stable") and r["P1"]["byObjective"][o].get("iae") for o in OBJECTIVES)]
res["T3_order_respected"] = prop(sum(r["P1"]["byObjective"]["performance"]["iae"] <= r["P1"]["byObjective"]["balanced"]["iae"] <= r["P1"]["byObjective"]["robust"]["iae"] for r in trip), len(trip))
strata = collections.defaultdict(list)
for r in ok:
    strata[f"{r['family']}/L{r['length']}/SNR{r['snr']}"].append(r)
res["strata_inept"] = {k: {o: sum(robust(r["P1"]["byObjective"][o]) and bool(r["P1"]["byObjective"][o]["inept"]) for r in v) for o in OBJECTIVES} for k, v in sorted(strata.items())}
out = json.dumps(res, indent=1, ensure_ascii=False)
print(out)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
