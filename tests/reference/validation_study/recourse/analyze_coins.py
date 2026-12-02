"""Critères C1-C3 de `protocole-coins-domaine-incertitude-F14.md` (figé). Usage : python analyze_coins.py f14.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

TOL = 1e-6
rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
keys = collections.Counter(r["key"] for r in rows)
rec = [r for r in rows if r.get("outcome") == "recommended"]
res = dict(cases=len(rows), crashes=sum("crash" in r for r in rows), duplicates=sum(v > 1 for v in keys.values()), recommended=len(rec),
           refused=sum(r.get("outcome") == "refused" for r in rows), exceptions=sum(r.get("outcome") == "exception" for r in rows))
worst = lambda r, m: max(r[m]["ms"], r[m]["sampled"])               # noqa: E731
over, gaps, inside = [], [], []
for r in rec:
    inter = max(worst(r, "interior"), worst(r, "interiorOffset"))
    corner = worst(r, "corners")
    gap = inter - corner
    gaps.append(gap)
    if inter > r["limit"] + TOL:
        over.append(dict(key=r["key"], limit=r["limit"], interior=inter, corners=corner))
    if gap > 1e-9:
        loc = r["interior"]["where"] if worst(r, "interior") >= worst(r, "interiorOffset") else r["interiorOffset"]["where"]
        inside.append(dict(key=r["key"], gap=gap, where=loc))
res["C1_over_limit_inside_box"] = dict(count=len(over), cases=over[:50])
res["C2_max_gap_interior_minus_corners"] = max(gaps) if gaps else None
res["C2_cases_interior_above_corners"] = len(inside)
res["C3_locations"] = inside[:50]
res["consistency_engine_vs_corners"] = max((abs(r["corners"]["ms"] - r["engineMs"]) for r in rec), default=None)
res["verdict"] = dict(C1_zero=len(over) == 0, corners_sufficient_on_grid=(len(over) == 0 and not inside), complete=(res["cases"] == 504 and res["crashes"] == 0 and res["duplicates"] == 0))
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
print(out)
