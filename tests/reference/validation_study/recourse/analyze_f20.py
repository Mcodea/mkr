"""Critères S1-S4 de `protocole-integrateurs-structure-F20.md` (figé, addendum 1 inclus). Usage : python analyze_f20.py f20.jsonl [sortie.json]"""
import collections
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
keys = collections.Counter((r["family"], r["length"], r["snr"], r["index"]) for r in rows)
ok = [r for r in rows if "D0" in r]
rec = lambda r, a: r[a].get("outcome") == "recommended"                  # noqa: E731
inept = lambda r, a: rec(r, a) and bool(r[a]["inept"])                    # noqa: E731
robust = lambda r, a: rec(r, a) and bool(r[a].get("robust", True))        # noqa: E731
prop = lambda k, n: dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)   # noqa: E731
res = dict(cases=len(rows), crashes=sum("crash" in r for r in rows), duplicates=sum(v > 1 for v in keys.values()), analysable=len(ok), unanalysable_identification_error=sum("identification_error" in r for r in rows),
           policies=sorted({json.dumps(r.get("policies"), sort_keys=True) for r in rows}))
for arm in ("D0", "D1", "D2"):
    recs = [r for r in ok if robust(r, arm)]
    res[f"S1_{arm}"] = prop(sum(inept(r, arm) for r in recs), len(recs))
    res[f"S1_{arm}_verdict"] = "not_evaluable" if len(recs) < 367 else bool(res[f"S1_{arm}"]["ci"][1] <= 0.01)
    res[f"S2_{arm}_inept_not_D0"] = [dict(family=r["family"], length=r["length"], snr=r["snr"], index=r["index"]) for r in ok if inept(r, arm) and not inept(r, "D0")]
d0_ok = [r for r in ok if rec(r, "D0") and not inept(r, "D0")]
res["S3"] = {arm: dict(D0_safe_recommendations=len(d0_ok), false_refusals=sum(not rec(r, arm) for r in d0_ok), D0_inept=sum(inept(r, "D0") for r in ok), D0_inept_now_refused=sum(inept(r, "D0") and not rec(r, arm) for r in ok),
                       response_ratio_median=(statistics.median([r[arm]["responseSeconds"] / r["D0"]["responseSeconds"] for r in ok if rec(r, arm) and rec(r, "D0")]) if any(rec(r, arm) and rec(r, "D0") for r in ok) else None))
              for arm in ("D1", "D2")}
strata = {}
for label, key in (("family", lambda r: r["family"]), ("snr", lambda r: r["snr"]), ("length", lambda r: r["length"]), ("family_length_snr", lambda r: f'{r["family"]}/L{r["length"]}/SNR{r["snr"]}')):
    groups = collections.defaultdict(list)
    for r in ok:
        groups[str(key(r))].append(r)
    strata[label] = {k: {**{"cases": len(v)}, **{f"{a}_rec": sum(rec(r, a) for r in v) for a in ("D0", "D1", "D2")}, **{f"{a}_inept": sum(inept(r, a) for r in v) for a in ("D0", "D1", "D2")}} for k, v in sorted(groups.items())}
res["S3_S4_strata"] = strata
res["S3_D1_refusal_reasons"] = dict(collections.Counter(r["D1"].get("reason") for r in ok if r["D0"].get("selected") == "Integrateur" and rec(r, "D0") and not rec(r, "D1")))
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
print(out)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
