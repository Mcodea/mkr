"""Critères R1-R4 de `protocole-integrateurs-chaine-production-F18.md` (figé). Usage : python analyze_f18.py f18.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
keys = collections.Counter((r["family"], r["length"], r["snr"], r["index"]) for r in rows)
ok = [r for r in rows if "crash" not in r and "V" in r and "A1" in r]
rec = lambda r, a: r[a].get("outcome") == "recommended"                  # noqa: E731
inept = lambda r, a: rec(r, a) and bool(r[a]["inept"])                    # noqa: E731
prop = lambda k, n: dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)   # noqa: E731
res = dict(cases=len(rows), crashes=sum("crash" in r for r in rows), duplicates=sum(v > 1 for v in keys.values()), analysable=len(ok), unanalysable_identification_error=sum("identification_error" in r for r in rows),
           policies=sorted({json.dumps(r.get("policies"), sort_keys=True) for r in rows}))
integ = [r for r in ok if rec(r, "V") and r["V"]["selected"] in ("Integrateur", "IntegrateurInertie")]
res["R1"] = prop(sum(inept(r, "V") for r in integ), len(integ))
res["R1_verdict"] = "not_evaluable" if len(integ) < 367 else bool(res["R1"]["ci"][1] <= 0.01)
res["R1_selected_counts"] = dict(collections.Counter(r["V"]["selected"] for r in integ))
allrec = [r for r in ok if rec(r, "V")]
res["R2_all_recommendations"] = prop(sum(inept(r, "V") for r in allrec), len(allrec))
res["R1_A1_reference"] = prop(sum(inept(r, "A1") for r in ok if rec(r, "A1")), sum(rec(r, "A1") for r in ok))
res["R3_V_inept_not_A1"] = [dict(family=r["family"], length=r["length"], snr=r["snr"], index=r["index"], selected=r["V"]["selected"]) for r in ok if inept(r, "V") and not inept(r, "A1")]
strata = {}
for label, key in (("family", lambda r: r["family"]), ("snr", lambda r: r["snr"]), ("length", lambda r: r["length"]), ("family_length_snr", lambda r: f'{r["family"]}/L{r["length"]}/SNR{r["snr"]}')):
    groups = collections.defaultdict(list)
    for r in ok:
        groups[str(key(r))].append(r)
    strata[label] = {k: dict(cases=len(v), V_recommended=sum(rec(r, "V") for r in v), V_inept=sum(inept(r, "V") for r in v), V_refused=sum(r["V"].get("outcome") == "tuning_refused" for r in v), V_abstained=sum(r["V"].get("outcome") == "abstained" for r in v),
                         A1_recommended=sum(rec(r, "A1") for r in v), A1_inept=sum(inept(r, "A1") for r in v), A1_refused=sum(r["A1"].get("outcome") == "tuning_refused" for r in v)) for k, v in sorted(groups.items())}
res["R4_strata"] = strata
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
print(out)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
