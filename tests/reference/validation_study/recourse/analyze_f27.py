"""Critères S1-S3, C1-C2 de `protocole-porte-residus-bruit-colore-F27.md` (figé). Usage : python analyze_f27.py f27.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

ARMS = [f"{n}_{a}" for n in ("white", "ar09") for a in ("G1", "G2")]
rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
keys = collections.Counter((r["family"], r["length"], r["snr"], r["index"]) for r in rows)
ok = [r for r in rows if "crash" not in r and all("P0" in r.get(a, {}) for a in ARMS)]
prop = lambda k, n: dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)   # noqa: E731
res = dict(cases=len(rows), crashes=sum("crash" in r for r in rows), duplicates=sum(v > 1 for v in keys.values()), analysable=len(ok), unanalysable=len(rows) - sum("crash" in r for r in rows) - len(ok),
           policies=sorted({json.dumps(r.get("policies"), sort_keys=True) for r in rows}))
abst = lambda r, a: r[a]["P0"]["outcome"] == "abstained"                                          # noqa: E731
robust = lambda r, a: r[a].get("P1", {}).get("outcome") == "recommended" and bool(r[a]["P1"].get("robust"))   # noqa: E731
inept = lambda r, a: bool(r[a]["P1"]["inept"])                                                    # noqa: E731
res["C1"] = {a: prop(sum(abst(r, a) for r in ok), len(ok)) for a in ARMS}
for n in ("white", "ar09"):
    b, c = sum(abst(r, f"{n}_G1") and not abst(r, f"{n}_G2") for r in ok), sum(abst(r, f"{n}_G2") and not abst(r, f"{n}_G1") for r in ok)
    from math import comb
    m, kk = b + c, min(b, c)
    p = min(1.0, 2 * sum(comb(m, i) for i in range(kk + 1)) / 2 ** m) if m else 1.0      # McNemar exact bilatéral
    res["C1"][f"{n}_pairs"] = dict(abstained_G1_only=b, abstained_G2_only=c, mcnemar_exact_p=p)
for tag, a in (("S1", "ar09_G2"), ("S2", "white_G2")):
    rb = [r for r in ok if robust(r, a)]
    s = prop(sum(inept(r, a) for r in rb), len(rb))
    s["verdict"] = "not_evaluable" if len(rb) < 367 else bool(s["ci"][1] <= 0.01)
    res[tag] = s
res["reference_G1"] = {a: prop(sum(inept(r, a) for r in ok if robust(r, a)), sum(robust(r, a) for r in ok)) for a in ("ar09_G1", "white_G1")}
res["S3_regressions"] = [dict(family=r["family"], length=r["length"], snr=r["snr"], index=r["index"], noise=n) for r in ok for n in ("white", "ar09") if robust(r, f"{n}_G1") and not inept(r, f"{n}_G1") and robust(r, f"{n}_G2") and inept(r, f"{n}_G2")]
res["C2_added_by_G2"] = {n: dict(added=sum(robust(r, f"{n}_G2") and not robust(r, f"{n}_G1") for r in ok), added_inept=sum(robust(r, f"{n}_G2") and not robust(r, f"{n}_G1") and inept(r, f"{n}_G2") for r in ok)) for n in ("white", "ar09")}
res["inept_all_G2_recommendations"] = {n: prop(sum(r[f"{n}_G2"]["P0"].get("inept", False) for r in ok if r[f"{n}_G2"]["P0"]["outcome"] == "recommended"), sum(r[f"{n}_G2"]["P0"]["outcome"] == "recommended" for r in ok)) for n in ("white", "ar09")}
text = json.dumps(res, indent=1, default=float)
print(text)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(text, encoding="utf-8")
