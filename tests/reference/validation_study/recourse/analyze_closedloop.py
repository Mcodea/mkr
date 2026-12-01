"""Critères C1-C3 de `protocole-boucle-fermee-F6.md` (figé). Usage : python analyze_closedloop.py f6.jsonl [sortie.json]"""
import collections
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402


def prop(k, n):
    return dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)


rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
crashes = sum("crash" in r for r in rows)
keys = collections.Counter((r["family"], r["snr"], r["index"]) for r in rows)
rows = [r for r in rows if "crash" not in r]
res = dict(generated=len(rows), crashes=crashes, duplicates=sum(v > 1 for v in keys.values()), simulation_errors=sum("simulation_error" in r for r in rows))
ok = [r for r in rows if "outcome" in r]
res["outcomes"] = dict(collections.Counter(r["outcome"] for r in ok))
res["refusal_reasons"] = dict(collections.Counter(x for r in ok if r["outcome"] == "rejected_by_gate" for x in r["reasons"]))
res["input_refusals"] = dict(collections.Counter(r["reason"] for r in ok if r["outcome"] == "refused_input"))
acc = [r for r in ok if r["outcome"] == "accepted"]
res["acceptance_by_family_snr"] = {f"{f}|{s}": prop(sum(1 for r in acc if r["family"] == f and r["snr"] == s), sum(1 for r in ok if r["family"] == f and r["snr"] == s)) for f in ("P1", "P2", "P3", "P6") for s in (20, 50, 200)}
rec = [r for r in acc if r.get("tuning", {}).get("outcome") == "recommended"]
res["tuning_outcomes"] = dict(collections.Counter(r.get("tuning", {}).get("outcome") for r in acc))
res["C1_inept"] = prop(sum(bool(r["tuning"]["inept"]) for r in rec), len(rec))
res["C1_inept_by_family"] = {f: prop(sum(bool(r["tuning"]["inept"]) for r in rec if r["family"] == f), sum(1 for r in rec if r["family"] == f)) for f in ("P1", "P2", "P3", "P6")}
p1 = [r for r in acc if r["family"] == "P1"]
cal = {}
for name, key, sd in (("gain", "gain", "gain"), ("tau", "tau", "tauSeconds"), ("delay", "delay", "delaySeconds")):
    cal[name] = prop(sum(abs(r["estimate"][key] - r["truth"][key]) <= 2 * r["dispersion"][sd] for r in p1), len(p1))
res["C2_coverage_P1"] = cal
res["C3_median_relative_error_P1"] = {name: statistics.median([(r["estimate"][name] - r["truth"][name]) / abs(r["truth"][name]) for r in p1]) if p1 else None for name in ("gain", "tau", "delay")}
v = dict(C1=bool(rec) and res["C1_inept"]["ci"][1] <= 0.01, C2=bool(p1) and all(c["ci"][0] >= 0.90 for c in cal.values()))
res["verdict"] = v
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
print(out)
