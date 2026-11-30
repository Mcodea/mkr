"""Critères I1-I3 du protocole `protocole-incertitude-ipdt.md`. Usage : python analyze_incertitude_ipdt.py w8ipdt.jsonl [sortie.json]"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402


def prop(k, n):
    return dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)


rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
crashes = sum("crash" in r for r in rows)
ident = [r for r in rows if "crash" not in r and r["identified"]]
res = dict(cases=len(rows), crashes=crashes, identified=len(ident), has_standard_errors=sum(r["has_standard_errors"] for r in ident))
for p in ("P0", "P1"):
    recs = [r for r in ident if r[p]["outcome"] == "recommended"]
    res[f"I1_inept_{p}"] = prop(sum(r[p]["inept"] for r in recs), len(recs))
    res[f"safe_{p}"] = sum(r[p]["outcome"] == "recommended" and not r[p]["inept"] for r in ident)
    for snr in (20, 50, 200):
        sub = [r for r in recs if r["snr"] == snr]
        res[f"I1_inept_{p}_snr{snr}"] = prop(sum(r[p]["inept"] for r in sub), len(sub))
res["I2_ratio"] = res["safe_P1"] / max(res["safe_P0"], 1)
res["I3_without_standard_errors_by_snr"] = {s: prop(sum(not r["has_standard_errors"] for r in ident if r["snr"] == s), sum(1 for r in ident if r["snr"] == s)) for s in (20, 50, 200)}
res["verdict"] = dict(I1=res["I1_inept_P1"]["n"] > 0 and res["I1_inept_P1"]["ci"][1] <= 0.01, I2=res["I2_ratio"] >= 0.80)
res["adopted_policy"] = "P1" if all(res["verdict"].values()) else None
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
print(out)
