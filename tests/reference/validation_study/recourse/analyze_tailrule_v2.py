"""Critères T1'-T5', T7 du protocole `protocole-regle-queue-integrateur-v2.md` (figé). Usage : python analyze_tailrule_v2.py w3v2.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402
from analyze_tailrule import RULES, paired, prop  # noqa: E402


def main():
    rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
    crashes = sum("crash" in r for r in rows)
    rows = [r for r in rows if "crash" not in r]
    res = dict(cases=len(rows), crashes=crashes, unreadable=sum(not r["readable"] for r in rows))
    ge = lambda x: (lambda v: v >= x)
    pick = lambda truth, **kw: [r for r in rows if r["truth"] == truth and all((v(r[k]) if callable(v) else r[k] == v) for k, v in kw.items())]
    t1 = pick("self_regulating_settled", noise="white", disturbance="none", length=ge(5), snr=ge(20))
    t3 = pick("self_regulating_settled", noise="ar09", disturbance="none", length=ge(5), snr=ge(20))
    t5 = pick("self_regulating_settled", disturbance="none", length=ge(5), snr=ge(20))
    t7 = pick("self_regulating_unsettled", disturbance="none", length=ge(3))
    t2 = {fam: [r for r in pick("integrating", noise="white", disturbance="none", length=ge(5), snr=ge(50)) if r["family"] == fam] for fam in ("I1", "I2")}
    t4 = pick("integrating", noise="white", disturbance="none", length=ge(5), snr=ge(50))
    for name in ("R0", "R1", "R2", "R3"):
        res[f"T1_false_admission_{name}"] = prop(sum(RULES[name](r) for r in t1), len(t1))
        res[f"T3_false_admission_ar09_{name}"] = prop(sum(RULES[name](r) for r in t3), len(t3))
        res[f"T7_unsettled_admission_{name}"] = prop(sum(RULES[name](r) for r in t7), len(t7))
        for fam, sub in t2.items():
            res[f"T2_detection_{fam}_{name}"] = prop(sum(RULES[name](r) for r in sub), len(sub))
    res["T4_detection_R3_minus_R0"] = paired(t4, "R3", "R0")
    res["T5_false_admission_R3_minus_R0"] = paired(t5, "R3", "R0")
    res["T7_unsettled_R3_minus_R0"] = paired(t7, "R3", "R0")
    for group, sel in (("confounded_drift", lambda r: r["truth"] == "confounded" and r["disturbance"].startswith("drift")),
                       ("confounded_load_step", lambda r: r["truth"] == "confounded" and r["disturbance"] == "load_step")):
        sub = [r for r in rows if sel(r)]
        res[f"T6_admission_{group}"] = {n: prop(sum(RULES[n](r) for r in sub), len(sub)) for n in ("R0", "R1", "R2", "R3")}
    for noise in ("white", "ar05", "ar09"):
        res[f"T6_detection_by_noise_{noise}"] = {fam: {n: prop(sum(RULES[n](r) for r in sub), len(sub)) for n in ("R0", "R1", "R2", "R3")}
                                                 for fam, sub in {f: [r for r in pick("integrating", noise=noise, disturbance="none", length=ge(5), snr=ge(50)) if r["family"] == f] for f in ("I1", "I2")}.items()}
    verdict = dict(T1=res["T1_false_admission_R3"]["ci"][1] <= 0.01, T2=all(res[f"T2_detection_{f}_R3"]["ci"][0] >= 0.90 for f in ("I1", "I2")),
                   T3=res["T3_false_admission_ar09_R3"]["ci"][1] <= 0.01, T4=res["T4_detection_R3_minus_R0"]["ci"][0] >= -0.01,
                   T5=res["T5_false_admission_R3_minus_R0"]["ci"][1] <= 0.01, T7=res["T7_unsettled_R3_minus_R0"]["ci"][1] <= 0.01)
    verdict["adopted"] = all(verdict.values())
    res["verdict"] = verdict
    out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(out, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
