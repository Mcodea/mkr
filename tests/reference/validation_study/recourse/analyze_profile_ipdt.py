"""Critères R1-R3 de `protocole-profil-IPDT.md`. Usage : python analyze_profile_ipdt.py w8ipdt2.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402


def prop(k, n):
    return dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)


rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
crashes = sum("crash" in r for r in rows)
keys = collections.Counter((r["length"], r["snr"], r["index"]) for r in rows)
rows = [r for r in rows if "crash" not in r]
ident = [r for r in rows if r["identified"]]
res = dict(generated=len(rows), crashes=crashes, duplicates=sum(v > 1 for v in keys.values()), identified=len(ident), has_standard_errors=sum(r["has_standard_errors"] for r in ident))
reg = [r for r in ident if "region" in r]
res["R1_region_contains_truth"] = prop(sum(r["region"]["contains_truth"] for r in reg), len(reg))
for snr in (20, 50, 200):
    sub = [r for r in reg if r["snr"] == snr]
    res[f"R1_snr{snr}"] = prop(sum(r["region"]["contains_truth"] for r in sub), len(sub))
for p in ("P1", "P2"):
    recs = [r for r in ident if r[p]["outcome"] == "recommended"]
    res[f"{p}_recommendations"] = len(recs)
    res[f"{p}_inept"] = prop(sum(r[p]["inept"] for r in recs), len(recs))
    res[f"{p}_safe"] = sum(r[p]["outcome"] == "recommended" and not r[p]["inept"] for r in ident)
    for snr in (20, 50, 200):
        sub = [r for r in recs if r["snr"] == snr]
        res[f"{p}_inept_snr{snr}"] = prop(sum(r[p]["inept"] for r in sub), len(sub))
        res[f"{p}_recommended_snr{snr}"] = len(sub)
res["R3_ratio"] = res["P2_safe"] / max(res["P1_safe"], 1)
v = dict(R1=bool(reg) and res["R1_region_contains_truth"]["ci"][0] >= 0.92, R2=bool(res["P2_recommendations"]) and res["P2_inept"]["ci"][1] <= 0.01, R3=res["R3_ratio"] >= 1.20)
v["adopted"] = all(v.values())
res["verdict"] = v
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
print(out)
