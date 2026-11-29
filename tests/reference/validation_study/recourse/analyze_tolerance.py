"""Applique les critères C1-C5 du protocole `protocole-tolerance-automatique.md` (figé) à l'expérience run_tolerance. Usage : python analyze_tolerance.py tolerance.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

BOOT, SEED = 2000, 20261129
WHITE = ("P1", "P2", "P3", "P5", "P6", "P7")


def identified(a):
    return "error" not in a


def main(path, out=None):
    rows, crashed = [], 0
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if "crash" in r:
            crashed += 1
        else:
            rows.append(r)
    res = dict(cases=len(rows), crashed=crashed)
    # C1 : faux refus fit_baseline (familles à bruit blanc, SNR >= 20)
    sel = [r for r in rows if r["info"]["population"] in WHITE and r["snr"] >= 20]
    fb_n = sum(r["N"].get("error") == "fit_baseline" for r in sel)
    fb_r = sum(r["R"].get("error") == "fit_baseline" for r in sel)
    res["C1"] = dict(n=len(sel), refusals_N=fb_n, rate_N=fb_n / len(sel), upper_N=cp(fb_n, len(sel))[1], refusals_R=fb_r, rate_R=fb_r / len(sel), upper_R=cp(fb_r, len(sel))[1],
                     passed=cp(fb_n, len(sel))[1] <= 0.03)
    # C2 : cas nouvellement identifiés (N oui, R non) : réglages inaptes
    new = [r for r in rows if identified(r["N"]) and not identified(r["R"]) and "inept" in r["N"]]
    k = sum(r["N"]["inept"] for r in new)
    new_gate = [r for r in new if r["N"].get("gate_accepted")]
    kg = sum(r["N"]["inept"] for r in new_gate)
    res["C2"] = dict(newly_identified=len(new), inept=k, rate=k / len(new) if new else None, upper=cp(k, len(new))[1] if new else None,
                     gate_accepted=len(new_gate), gate_inept=kg, gate_upper=cp(kg, len(new_gate))[1] if new_gate else None,
                     by_error_of_R=dict(collections.Counter(r["R"]["error"] for r in new)),
                     passed=bool(new) and cp(k, len(new))[1] <= 0.05 and (len(new_gate) < 100 or cp(kg, len(new_gate))[1] <= 0.01))
    # C3 : P4, différence appariée du taux d'inaptes parmi les cas identifiés par les deux (N - R)
    p4 = [r for r in rows if r["info"]["population"] == "P4" and identified(r["N"]) and identified(r["R"]) and "inept" in r["N"] and "inept" in r["R"]]
    if p4:
        d = np.array([float(r["N"]["inept"]) - float(r["R"]["inept"]) for r in p4])
        rng = np.random.default_rng(SEED)
        boots = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(BOOT)]
        res["C3"] = dict(n=len(p4), diff=float(d.mean()), ci=[float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))], passed=float(np.percentile(boots, 97.5)) <= 0.01)
    else:
        res["C3"] = dict(n=0, passed=None)
    p4_all_n = [r for r in rows if r["info"]["population"] == "P4" and identified(r["N"]) and "inept" in r["N"]]
    res["C3"]["P4_inept_N"] = [sum(r["N"]["inept"] for r in p4_all_n), len(p4_all_n)]
    # C4 : cas identifiés par R mais refusés par N
    lost = [r for r in rows if identified(r["R"]) and not identified(r["N"])]
    res["C4"] = dict(lost=len(lost), rate=len(lost) / len(rows), upper=cp(len(lost), len(rows))[1], by_error=dict(collections.Counter(r["N"]["error"] for r in lost)),
                     passed=cp(len(lost), len(rows))[1] <= 0.03)
    # C5 (information) : refus de réponse, par SNR, et amplitude supplémentaire demandée
    by_snr = {}
    for snr in sorted({r["snr"] for r in rows}):
        s = [r for r in rows if r["snr"] == snr]
        factors = [r["suggestion"]["factor_needed"] for r in s if r.get("suggestion") and r["suggestion"]["factor_needed"]]
        by_snr[str(snr)] = dict(n=len(s), N_identified=sum(identified(r["N"]) for r in s), R_identified=sum(identified(r["R"]) for r in s),
                                N_response_refusals=sum(r["N"].get("error") == "fit_response" for r in s), N_baseline_refusals=sum(r["N"].get("error") == "fit_baseline" for r in s),
                                median_amplitude_factor_needed=float(np.median(factors)) if factors else None)
    res["C5_by_snr"] = by_snr
    # global
    res["identified"] = dict(N=sum(identified(r["N"]) for r in rows), R=sum(identified(r["R"]) for r in rows), total=len(rows))
    res["tolerance_over_sigma"] = dict(median=float(np.median([r["suggestion"]["ratio_to_sigma"] for r in rows if r.get("suggestion")])),
                                       p05=float(np.percentile([r["suggestion"]["ratio_to_sigma"] for r in rows if r.get("suggestion")], 5)),
                                       p95=float(np.percentile([r["suggestion"]["ratio_to_sigma"] for r in rows if r.get("suggestion")], 95)))
    flags = [res[k]["passed"] for k in ("C1", "C2", "C3", "C4")]
    res["adopt_as_default"] = all(f is True for f in flags)
    res["undetermined"] = any(f is None for f in flags)
    print(json.dumps(res, indent=1, default=float))
    if out:
        Path(out).write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:3])
