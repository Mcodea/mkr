"""Critères G1-G3 de `protocole-boucle-fermee-F7.md` (figé). Usage : python analyze_closedloop2.py f7.jsonl [sortie.json]"""
import collections
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

Z = 2.576


def prop(k, n):
    return dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)


def agree(r):
    e, i, b = r["estimate"], r["independent"], r["bootstrap"]
    return all(abs(e[k] - i[sd]) <= Z * math.sqrt(2) * b[sd] for k, sd in (("gain", "gain"), ("tau", "tauSeconds"), ("delay", "delaySeconds")))


rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
crashes = sum("crash" in r for r in rows)
keys = collections.Counter((r["family"], r["snr"], r["index"]) for r in rows)
rows = [r for r in rows if "crash" not in r]
ok = [r for r in rows if "outcome" in r]
res = dict(generated=len(rows), crashes=crashes, duplicates=sum(v > 1 for v in keys.values()), outcomes=dict(collections.Counter(r["outcome"] for r in ok)))
A = [r for r in ok if r["outcome"] == "accepted"]
G = [r for r in A if agree(r)]
res["acceptance_A"], res["acceptance_G"] = prop(len(A), len(ok)), prop(len(G), len(ok))
res["acceptance_G_by_snr"] = {s: prop(sum(1 for r in G if r["snr"] == s), sum(1 for r in ok if r["snr"] == s)) for s in (20, 50, 200)}
for name, subset in (("A", A), ("G", G)):
    p1 = [r for r in subset if r["family"] == "P1"]
    res[f"{name}_calibration_P1"] = {k: prop(sum(abs(r["estimate"][key] - r["truth"][key]) <= 2 * r["dispersion"][sd] for r in p1), len(p1)) for k, key, sd in (("gain", "gain", "gain"), ("tau", "tau", "tauSeconds"), ("delay", "delay", "delaySeconds"))}
    rec = [r for r in subset if r.get("tuning", {}).get("outcome") == "recommended"]
    res[f"{name}_inept"] = prop(sum(bool(r["tuning"]["inept"]) for r in rec), len(rec))
    res[f"{name}_inept_by_family"] = {f: prop(sum(bool(r["tuning"]["inept"]) for r in rec if r["family"] == f), sum(1 for r in rec if r["family"] == f)) for f in ("P1", "P2", "P3", "P6")}
v = dict(G1=all(c["ci"][0] >= 0.90 for c in res["G_calibration_P1"].values()) if res["G_calibration_P1"]["gain"]["n"] else False,
         G2=res["G_inept"]["n"] > 0 and res["G_inept"]["ci"][1] <= 0.01, G3=res["acceptance_G"]["rate"] >= 0.10)
v["adopted"] = all(v.values())
res["verdict"] = v
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
print(out)
