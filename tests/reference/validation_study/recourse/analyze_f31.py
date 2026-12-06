"""Critères K-C, K-S1, K-S2, K-S3, K-N de `protocole-correction-biais-profil-bruit-F31.md` (figé). Usage : python analyze_f31.py f31a.jsonl f31b.jsonl [sortie.json]
f31a = K0 (estimateur historique), f31b = K1 (Marriott-Pope) sur les MÊMES clés ; comparaison appariée sur les cas analysables dans les deux bras."""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

KEY = ("family", "length", "snr", "index")
load = lambda p: [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines()]   # noqa: E731
A, B = load(sys.argv[1]), load(sys.argv[2])
ka, kb = (collections.Counter(tuple(r[k] for k in KEY) for r in rows) for rows in (A, B))
da = {tuple(r[k] for k in KEY): r for r in A if "crash" not in r}
db = {tuple(r[k] for k in KEY): r for r in B if "crash" not in r}
NOISES = ("white", "ar09")
ok = lambda r: all("P0" in r.get(n, {}) for n in NOISES)   # noqa: E731
common = sorted(k for k in da if k in db and ok(da[k]) and ok(db[k]))
prop = lambda k, n: dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)   # noqa: E731
rec = lambda r, n, a="P0": r[n].get(a, {}).get("outcome") == "recommended"                  # noqa: E731
inept = lambda r, n, a: rec(r, n, a) and bool(r[n][a]["inept"])                              # noqa: E731
robust = lambda r, n: rec(r, n, "P1") and bool(r[n]["P1"].get("robust"))                     # noqa: E731
res = dict(cases_a=len(A), cases_b=len(B), duplicates_a=sum(v > 1 for v in ka.values()), duplicates_b=sum(v > 1 for v in kb.values()),
           crashes=sum("crash" in r for r in A + B), same_keys=set(ka) == set(kb), analysable_both=len(common),
           policies_a=sorted({json.dumps(r.get("policies"), sort_keys=True) for r in A}), policies_b=sorted({json.dumps(r.get("policies"), sort_keys=True) for r in B}))
bound_ok = lambda p: p["n"] >= 367 and p["k"] == 0 and p["ci"][1] <= 0.01   # noqa: E731
for n in NOISES:
    a_rows, b_rows = [da[k] for k in common], [db[k] for k in common]
    cov_a, cov_b = sum(rec(r, n) for r in a_rows), sum(rec(r, n) for r in b_rows)
    res[n] = dict(
        coverage_K0=prop(cov_a, len(common)), coverage_K1=prop(cov_b, len(common)), coverage_gain_points=100.0 * (cov_b - cov_a) / len(common) if common else None,
        P0_inept_K0=prop(sum(inept(r, n, "P0") for r in a_rows), sum(rec(r, n) for r in a_rows)), P0_inept_K1=prop(sum(inept(r, n, "P0") for r in b_rows), cov_b),
        P1_robust_inept_K0=prop(sum(inept(r, n, "P1") and robust(r, n) for r in a_rows), sum(robust(r, n) for r in a_rows)),
        P1_robust_inept_K1=prop(sum(inept(r, n, "P1") and robust(r, n) for r in b_rows), sum(robust(r, n) for r in b_rows)))
    new = [k for k in common if rec(db[k], n) and not rec(da[k], n)]
    lost = [k for k in common if rec(da[k], n) and not rec(db[k], n)]
    res[n]["newly_accepted"] = dict(count=len(new), P0_inept=sum(inept(db[k], n, "P0") for k in new), P1_robust=sum(robust(db[k], n) for k in new),
                                    P1_robust_inept=sum(inept(db[k], n, "P1") and robust(db[k], n) for k in new),
                                    inept_keys=[list(k) for k in new if inept(db[k], n, "P0") or (inept(db[k], n, "P1") and robust(db[k], n))])
    res[n]["lost_recommendations"] = dict(count=len(lost), keys=[list(k) for k in lost][:50])
    profile = [db[k][n].get("noiseProfile", {}).get("lagOne") for k in common if db[k][n].get("noiseProfile")]
    profile_a = [da[k][n].get("noiseProfile", {}).get("lagOne") for k in common if da[k][n].get("noiseProfile")]
    res[n]["noise_profile_lag_one"] = dict(K0_median=sorted(profile_a)[len(profile_a) // 2] if profile_a else None, K1_median=sorted(profile)[len(profile) // 2] if profile else None,
                                           K1_at_clamp_0_999=sum(v >= 0.999 for v in profile), K1_n=len(profile))
c, s1, s2 = res["ar09"], res["ar09"]["P1_robust_inept_K1"], res["white"]["P1_robust_inept_K1"]
res["criteria"] = dict(
    KC_gain_at_least_10_points=bool(c["coverage_gain_points"] is not None and c["coverage_gain_points"] >= 10.0),
    KS1_ar09_P1_robust_safety_bound_ok=bound_ok(s1), KS2_white_P1_robust_safety_bound_ok=bound_ok(s2),
    KS3_newly_accepted_inept=res["ar09"]["newly_accepted"]["P1_robust_inept"] + res["white"]["newly_accepted"]["P1_robust_inept"],
    KN_lost_recommendations=res["ar09"]["lost_recommendations"]["count"] + res["white"]["lost_recommendations"]["count"])
res["criteria"]["ADOPTION"] = bool(res["criteria"]["KC_gain_at_least_10_points"] and res["criteria"]["KS1_ar09_P1_robust_safety_bound_ok"] and res["criteria"]["KS2_white_P1_robust_safety_bound_ok"])
text = json.dumps(res, indent=1, default=float)
print(text)
if len(sys.argv) > 3:
    Path(sys.argv[3]).write_text(text, encoding="utf-8")
