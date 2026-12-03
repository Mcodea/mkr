"""Critères R1-R4 de `protocole-integrateurs-variation-estimee-F19.md` (figé). Usage : python analyze_f19.py f19.jsonl [sortie.json]"""
import collections
import json
import statistics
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
res = dict(cases=len(rows), crashes=sum("crash" in r for r in rows), duplicates=sum(v > 1 for v in keys.values()), analysable=len(ok), unanalysable_identification_error=sum("identification_error" in r for r in rows),
           policies=sorted({json.dumps(r.get("policies"), sort_keys=True) for r in rows}))
rob = [r for r in ok if robust(r)]
res["R1"] = prop(sum(inept(r, "P1") for r in rob), len(rob))
res["R1_verdict"] = "not_evaluable" if len(rob) < 367 else bool(res["R1"]["ci"][1] <= 0.01)
res["R1_selected_counts"] = dict(collections.Counter(r["P1"]["selected"] for r in rob))
p0 = [r for r in ok if rec(r, "P0")]
res["P0_reference"] = prop(sum(inept(r, "P0") for r in p0), len(p0))
res["R2_P1_inept_not_P0"] = [dict(family=r["family"], length=r["length"], snr=r["snr"], index=r["index"], selected=r["P1"]["selected"]) for r in ok if inept(r, "P1") and not inept(r, "P0")]
both = [r for r in ok if rec(r, "P0") and rec(r, "P1")]
res["R3_cost"] = dict(P0_recommended=len(p0), P1_robust=len(rob), P1_indicative=sum(rec(r, "P1") and not r["P1"].get("robust") for r in ok), P1_refused=sum(r["P1"].get("outcome") in ("refused", "tuning_refused") for r in ok),
                      refused_by_P1_among_P0_recommended=sum(rec(r, "P0") and not rec(r, "P1") for r in ok), states=dict(collections.Counter(r["P1"].get("state") for r in ok if r["P1"].get("selected"))),
                      response_ratio_P1_over_P0_median=statistics.median([r["P1"]["responseSeconds"] / r["P0"]["responseSeconds"] for r in both if r["P0"].get("responseSeconds")]) if both and all("responseSeconds" in r["P0"] for r in both[:1]) else None)
res["R4_P0_inept_fate"] = dict(collections.Counter(("robust_inept" if inept(r, "P1") and robust(r) else "robust_ok" if robust(r) else "indicative" if rec(r, "P1") else "refused") for r in ok if inept(r, "P0")))
strata = {}
for label, key in (("family", lambda r: r["family"]), ("snr", lambda r: r["snr"]), ("length", lambda r: r["length"]), ("family_length_snr", lambda r: f'{r["family"]}/L{r["length"]}/SNR{r["snr"]}')):
    groups = collections.defaultdict(list)
    for r in ok:
        groups[str(key(r))].append(r)
    strata[label] = {k: dict(cases=len(v), P0_recommended=sum(rec(r, "P0") for r in v), P0_inept=sum(inept(r, "P0") for r in v), P1_robust=sum(robust(r) for r in v), P1_robust_inept=sum(robust(r) and inept(r, "P1") for r in v),
                             P1_refused=sum(r["P1"].get("outcome") in ("refused", "tuning_refused") for r in v)) for k, v in sorted(groups.items())}
res["R4_strata"] = strata
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
print(out)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
