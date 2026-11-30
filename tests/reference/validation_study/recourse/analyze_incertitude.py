"""Critères V1-V3 du protocole `protocole-incertitude-integrateur.md`. Usage : python analyze_incertitude.py w8.jsonl [sortie.json]"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402


def prop(k, n):
    return dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)


def main():
    policies = ("U0", "U1", "U2", "U2b") if "--v2" in sys.argv else ("U0", "U1", "U2")
    sys.argv = [x for x in sys.argv if x != "--v2"]
    rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
    crashes = sum("crash" in r for r in rows)
    rows = [r for r in rows if "crash" not in r]
    ident = [r for r in rows if r["identified"]]
    res = dict(cases=len(rows), crashes=crashes, identified=len(ident), has_standard_errors=sum(r["has_standard_errors"] for r in ident))
    for key in (("profile", "") , ("profile99", "_99")):
        i1 = [r for r in ident if r["family"] == "I1" and key[0] in r]
        if not i1:
            continue
        res[f"V1_profile_coverage_I1{key[1]}"] = prop(sum(r[key[0]]["contains_truth"] for r in i1), len(i1))
        for snr in (20, 50, 200):
            sub = [r for r in i1 if r["snr"] == snr]
            res[f"V1_profile_coverage_I1{key[1]}_snr{snr}"] = prop(sum(r[key[0]]["contains_truth"] for r in sub), len(sub))
    safe = lambda r, u: r[u]["outcome"] == "recommended" and not r[u]["inept"]
    for u in policies:
        recs = [r for r in ident if r[u]["outcome"] == "recommended"]
        res[f"V2_inept_{u}"] = prop(sum(r[u]["inept"] for r in recs), len(recs))
        for snr in (20, 50, 200):
            sub = [r for r in recs if r["snr"] == snr]
            res[f"V2_inept_{u}_snr{snr}"] = prop(sum(r[u]["inept"] for r in sub), len(sub))
        res[f"V3_safe_recommendations_{u}"] = sum(safe(r, u) for r in ident)
        res[f"recommendations_{u}"] = len(recs)
    base = max(res["V3_safe_recommendations_U0"], 1)
    for u in policies[1:]:
        res[f"V3_ratio_{u}_over_U0"] = res[f"V3_safe_recommendations_{u}"] / base
    v = {}
    v["V1"] = res["V1_profile_coverage_I1"]["ci"][0] >= 0.92
    if "V1_profile_coverage_I1_99" in res:
        v["V1_99"] = res["V1_profile_coverage_I1_99"]["ci"][0] >= 0.92
    for u in policies[1:]:
        v[f"V2_{u}"] = res[f"V2_inept_{u}"]["ci"][1] <= 0.01
        v[f"V3_{u}"] = res[f"V3_ratio_{u}_over_U0"] >= 0.80
    if "U2b" in policies:
        adopted = "U2b" if (v["V1_99"] and v["V2_U2b"] and v["V3_U2b"]) else None
    else:
        adopted = "U2" if (v["V1"] and v["V2_U2"] and v["V3_U2"]) else ("U1" if v["V2_U1"] else None)
    res["verdict"] = v
    res["adopted_policy"] = adopted
    out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(out, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
