"""Critères E3a/E3b de `protocole-integration-porte-bartlett-F28.md` (figé). Usage : python analyze_f28.py f28b.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
keys = collections.Counter((r["family"], r["length"], r["snr"], r["index"]) for r in rows)
NOISES = ("white", "ar09")
ok = [r for r in rows if "crash" not in r and all("P0" in r.get(n, {}) for n in NOISES)]
prop = lambda k, n: dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)   # noqa: E731
res = dict(cases=len(rows), crashes=sum("crash" in r for r in rows), duplicates=sum(v > 1 for v in keys.values()), analysable=len(ok), unanalysable=len(rows) - sum("crash" in r for r in rows) - len(ok),
           policies=sorted({json.dumps(r.get("policies"), sort_keys=True) for r in rows}), gateVersions=sorted({r.get("gateVersion") for r in rows}))
robust = lambda r, n: r[n].get("P1", {}).get("outcome") == "recommended" and bool(r[n]["P1"].get("robust"))   # noqa: E731
for tag, n in (("E3a", "ar09"), ("E3b", "white")):
    rb = [r for r in ok if robust(r, n)]
    s = prop(sum(bool(r[n]["P1"]["inept"]) for r in rb), len(rb))
    s["verdict"] = "not_evaluable" if len(rb) < 367 else bool(s["ci"][1] <= 0.01)
    res[tag] = s
res["abstention"] = {n: prop(sum(r[n]["P0"]["outcome"] == "abstained" for r in ok), len(ok)) for n in NOISES}
res["P0_recommendations_inept"] = {n: prop(sum(bool(r[n]["P0"].get("inept")) for r in ok if r[n]["P0"]["outcome"] == "recommended"), sum(r[n]["P0"]["outcome"] == "recommended" for r in ok)) for n in NOISES}
text = json.dumps(res, indent=1, default=float)
print(text)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(text, encoding="utf-8")
