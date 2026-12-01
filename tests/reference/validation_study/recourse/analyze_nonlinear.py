"""Critères N1-N2 de `protocole-non-linearite-F4.md` (figé). Usage : python analyze_nonlinear.py f4.jsonl [sortie.json]"""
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
res = dict(generated=len(rows), crashes=crashes, duplicates=sum(v > 1 for v in keys.values()), identification_errors=sum("identification_error" in r for r in rows))
ok = [r for r in rows if "outcome" in r]
recs = [r for r in ok if r["outcome"] == "recommended"]
res["outcomes"] = dict(collections.Counter(r["outcome"] for r in ok))
res["N1_inept"] = prop(sum(r["inept"] for r in recs), len(recs))
terciles = (("0.10-0.23", 0.10, 0.23), ("0.23-0.37", 0.23, 0.37), ("0.37-0.50", 0.37, 0.501))
for name, lo, hi in terciles:
    sub = [r for r in ok if lo <= abs(r["kappa"]) < hi]
    res[f"N2_{name}"] = dict(cases=len(sub), recommended=sum(r["outcome"] == "recommended" for r in sub), refused_or_abstained=sum(r["outcome"] != "recommended" for r in sub),
                             inept=sum(bool(r.get("inept")) for r in sub if r["outcome"] == "recommended"))
res["inept_detail"] = [dict(kappa=r["kappa"], snr=r["snr"], length=r["length"], ms=r["ms"], stable=r["stable"], nonlinear_loop_ok=r["nonlinear_loop_ok"], selected=r["selected"]) for r in recs if r["inept"]]
v = dict(N1=bool(recs) and res["N1_inept"]["ci"][1] <= 0.01)
res["verdict"] = v
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
print(out)
