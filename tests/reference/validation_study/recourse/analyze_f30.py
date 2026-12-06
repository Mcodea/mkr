"""Critères B1-B4 (analyse de F26 réutilisée) de `protocole-motifs-abstention-residuels-F30.md` (figé ; critères B1–B4, motifs de F26 étendus). Usage : python analyze_f30.py f30.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
keys = collections.Counter((r["family"], r["length"], r["snr"], r["index"]) for r in rows)
ok = [r for r in rows if "crash" not in r and all("P0" in r.get(n, {}) for n in ("white", "ar09"))]
prop = lambda k, n: dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)   # noqa: E731
res = dict(cases=len(rows), crashes=sum("crash" in r for r in rows), duplicates=sum(v > 1 for v in keys.values()), analysable=len(ok),
           unanalysable=len(rows) - sum("crash" in r for r in rows) - len(ok),
           policies=sorted({json.dumps(r.get("policies"), sort_keys=True) for r in rows}))
abst = lambda r, n: r[n]["P0"]["outcome"] == "abstained"   # noqa: E731
res["A1"] = dict(white=prop(sum(abst(r, "white") for r in ok), len(ok)), ar09=prop(sum(abst(r, "ar09") for r in ok), len(ok)),
                 abstained_ar09_not_white=sum(abst(r, "ar09") and not abst(r, "white") for r in ok), abstained_white_not_ar09=sum(abst(r, "white") and not abst(r, "ar09") for r in ok))
ar_abs = [r for r in ok if abst(r, "ar09")]
reasons_of = lambda r: {fam: set(g.get("rejectionReasons") or []) for fam, g in r["ar09"]["gate"].items() if isinstance(g, dict) and "rejectionReasons" in g}   # noqa: E731
with_res = [r for r in ar_abs if any("validation_residuals" in s for s in reasons_of(r).values())]
with_rmse = [r for r in ar_abs if any("validation_rmse" in s for s in reasons_of(r).values())]
only_other = [r for r in ar_abs if not any(("validation_residuals" in s or "validation_rmse" in s) for s in reasons_of(r).values())]
def accepted_without(r, motif):
    return any(s and not (s - {motif}) for s in reasons_of(r).values())
res["A2"] = dict(ar09_abstentions=len(ar_abs), with_validation_residuals=len(with_res), with_validation_rmse=len(with_rmse), with_both=sum(r in with_res and r in with_rmse for r in ar_abs),
                 neither=len(only_other), accepted_without_validation_residuals=sum(accepted_without(r, "validation_residuals") for r in ar_abs),
                 accepted_without_validation_rmse=sum(accepted_without(r, "validation_rmse") for r in ar_abs),
                 motif_counts=dict(collections.Counter(m for r in ar_abs for s in reasons_of(r).values() for m in s)),
                 residuals_share=len(with_res) / len(ar_abs) if ar_abs else None)
ratios = []
for r in ok:
    if abst(r, "ar09") and not abst(r, "white"):
        lim = r["ar09"]["criteria"]["maximumResidualLagOne"]
        vals = [g["validationResidualLagOne"] / lim for g in r["ar09"]["gate"].values() if isinstance(g, dict) and g.get("validationResidualLagOne") is not None]
        if vals:
            ratios.append(min(vals))
res["A3"] = dict(n=len(ratios), median=float(np.median(ratios)) if ratios else None, p10_p90=[float(np.percentile(ratios, 10)), float(np.percentile(ratios, 90))] if ratios else None)
rec = lambda r, a: r["ar09"].get(a, {}).get("outcome") == "recommended"      # noqa: E731
inept = lambda r, a: rec(r, a) and bool(r["ar09"][a]["inept"])               # noqa: E731
p0 = [r for r in ok if rec(r, "P0")]
rob = [r for r in ok if rec(r, "P1") and r["ar09"]["P1"].get("robust")]
res["A4"] = dict(P0_recommended=prop(sum(inept(r, "P0") for r in p0), len(p0)), P1_robust=prop(sum(inept(r, "P1") for r in rob), len(rob)))
# B2 (protocole F30) : pour CHAQUE motif, part des abstentions AR(1) où il est le seul bloquant (le retirer laisserait une famille acceptée).
all_motifs = sorted({m for r in ar_abs for s_ in reasons_of(r).values() for m in s_})
res["B2_sole_blocker"] = {m: dict(count=sum(accepted_without(r, m) for r in ar_abs), share=(sum(accepted_without(r, m) for r in ar_abs) / len(ar_abs)) if ar_abs else None) for m in all_motifs}
res["B2_dominant_sole_blocker_over_50pc"] = [m for m, v in res["B2_sole_blocker"].items() if v["share"] is not None and v["share"] > 0.5]
# B3 : cellules (famille, SNR, L) à abstention AR(1) >= 90 %.
cells = collections.defaultdict(lambda: [0, 0])
for r in ok:
    c = cells[(r["family"], r["snr"], r["length"])]
    c[1] += 1
    c[0] += abst(r, "ar09")
res["B3_cells_abstention_ge_90pc"] = [dict(family=k[0], snr=k[1], length=k[2], abstained=v[0], n=v[1]) for k, v in sorted(cells.items()) if v[1] and v[0] / v[1] >= 0.9]
res["B3_cells_total"] = len(cells)
res["strata_ar09_abstention"] = {key: {str(v): prop(sum(abst(r, "ar09") for r in ok if r[key] == v), sum(r[key] == v for r in ok)) for v in sorted({r[key] for r in ok})} for key in ("family", "snr", "length")}
text = json.dumps(res, indent=1, default=float)
print(text)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(text, encoding="utf-8")
