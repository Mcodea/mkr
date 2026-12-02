"""Critères S1-S3 de `protocole-aptitude-bruit-colore-F10.md` (figé). Usage : python analyze_fitness5.py f10.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
keys = collections.Counter((r["family"], r["phi"], r["snr"], r["index"]) for r in rows)
ok = [r for r in rows if "D0" in r]
rec = lambda r, a: r.get(a, {}).get("outcome") == "recommended"          # noqa: E731
inept = lambda r, a: rec(r, a) and bool(r[a]["inept"])                   # noqa: E731
safe = lambda r, a: rec(r, a) and not r[a]["inept"]                      # noqa: E731


def prop(k, n):
    return dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)


def boot(values, seed=20261202):
    d = np.asarray(values, float)
    g = np.random.default_rng(seed)
    b = [d[g.integers(0, len(d), len(d))].mean() for _ in range(2000)]
    return dict(n=int(len(d)), diff=float(d.mean()), ci=[float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))])


res = dict(cases=len(rows), crashes=sum("crash" in r for r in rows), duplicates=sum(v > 1 for v in keys.values()), identification_errors=sum("identification_error" in r for r in rows), analysable=len(ok))
for a in ("D0", "E2"):
    R = [r for r in ok if rec(r, a)]
    res[f"{a}_recommendations"] = len(R)
    res[f"{a}_inept"] = prop(sum(inept(r, a) for r in R), len(R))
apt = [r for r in ok if rec(r, "E2") and r["E2"].get("route") == "fit_for_control"]
res["E2_aptitude_route_inept"] = prop(sum(bool(r["E2"]["inept"]) for r in apt), len(apt))
res["coverage_E2_minus_D0"] = boot([float(safe(r, "E2")) - float(safe(r, "D0")) for r in ok])
res["inept_E2_minus_D0"] = boot([float(inept(r, "E2")) - float(inept(r, "D0")) for r in ok])
res["coverage_by_phi_family"] = {f"{p}|{f}": dict(n=len(s), D0=sum(safe(r, "D0") for r in s), E2=sum(safe(r, "E2") for r in s)) for p in (0.5, 0.9) for f in ("P1", "P2", "P3", "P5", "P6") for s in [[r for r in ok if r["phi"] == p and r["family"] == f]]}
res["routes_E2"] = dict(collections.Counter(str(r["E2"].get("route")) for r in ok if rec(r, "E2")))
res["selected_E2"] = dict(collections.Counter(str(r["E2"].get("selected")) for r in ok if rec(r, "E2")))
res["verdict"] = dict(S1_all=bool(res["E2_recommendations"]) and res["E2_inept"]["ci"][1] <= 0.01, S1_aptitude=bool(apt) and res["E2_aptitude_route_inept"]["ci"][1] <= 0.01,
                      S2_coverage=res["coverage_E2_minus_D0"]["ci"][0] >= -0.01, S2_inept=res["inept_E2_minus_D0"]["ci"][1] <= 0.005)
res["verdict"]["confirmed"] = all(res["verdict"].values())
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
print(out[-900:])
