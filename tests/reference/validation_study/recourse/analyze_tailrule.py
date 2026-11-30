"""Applique les critères T1-T6 du protocole `protocole-regle-queue-integrateur.md` (figé). Usage : python analyze_tailrule.py w3.jsonl [sortie.json]
Un essai illisible (read_step refuse) compte « non admis » pour TOUTES les règles (comparaison appariée)."""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

RULES = {"R0": lambda r: bool(r.get("r0_1.0")), "R0x0.3": lambda r: bool(r.get("r0_0.3")), "R0x3": lambda r: bool(r.get("r0_3.0")),
         "R1": lambda r: r.get("r1") == "admissible", "R3": lambda r: r.get("r3") == "admissible", "R1n": lambda r: r.get("r1n") == "admissible", "R2": lambda r: r.get("r2") == "integrating"}


def prop(k, n):
    return dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)


def paired(rows, a, b, seed=20261130):
    d = np.array([float(RULES[a](r)) - float(RULES[b](r)) for r in rows])
    rng = np.random.default_rng(seed)
    boots = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
    return dict(n=len(d), diff=float(d.mean()), ci=[float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))])


def main():
    rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
    crashes = sum("crash" in r for r in rows)
    rows = [r for r in rows if "crash" not in r]
    res = dict(cases=len(rows), crashes=crashes, unreadable=sum(not r["readable"] for r in rows))
    settled = lambda **kw: [r for r in rows if r["truth"] == "self_regulating_settled" and all(r[k] == v if not callable(v) else v(r[k]) for k, v in kw.items())]
    ints = lambda **kw: [r for r in rows if r["truth"] == "integrating" and all(r[k] == v if not callable(v) else v(r[k]) for k, v in kw.items())]
    ge = lambda x: (lambda v: v >= x)
    t1 = settled(noise="white", disturbance="none", length=ge(5), snr=ge(20))
    t2 = ints(noise="white", disturbance="none", length=ge(5), snr=ge(50))
    t3 = settled(noise="ar09", disturbance="none", length=ge(5), snr=ge(20))
    t5 = settled(disturbance="none", length=ge(5), snr=ge(20))
    for name in RULES:
        res[f"T1_false_admission_{name}"] = prop(sum(RULES[name](r) for r in t1), len(t1))
        res[f"T2_detection_{name}"] = prop(sum(RULES[name](r) for r in t2), len(t2))
        res[f"T3_false_admission_ar09_{name}"] = prop(sum(RULES[name](r) for r in t3), len(t3))
    res["T4_detection_R1_minus_R0"] = paired(t2, "R1", "R0")
    res["T5_false_admission_R1_minus_R0"] = paired(t5, "R1", "R0")
    res["T5_false_admission_R1_minus_R2"] = paired(t5, "R1", "R2")
    res["T4_detection_R1_minus_R2"] = paired(t2, "R1", "R2")
    # T6 : trois états par cellule, détection selon le bruit / la durée / le SNR, cas confondus et non établis
    states = collections.defaultdict(collections.Counter)
    for r in rows:
        if r["readable"]:
            states[f"{r['truth']}|{r['noise']}|{r['disturbance']}|L{r['length']}|snr{r['snr']}"][r["r1"]] += 1
    res["T6_states_by_cell"] = {k: dict(v) for k, v in sorted(states.items())}
    for group, sel in (("integrating", lambda r: r["truth"] == "integrating"), ("unsettled", lambda r: r["truth"] == "self_regulating_unsettled"),
                       ("confounded_drift", lambda r: r["truth"] == "confounded" and r["disturbance"].startswith("drift")),
                       ("confounded_load_step", lambda r: r["truth"] == "confounded" and r["disturbance"] == "load_step")):
        subset = [r for r in rows if sel(r)]
        res[f"T6_admission_{group}"] = {name: prop(sum(RULES[name](r) for r in subset), len(subset)) for name in RULES}
    for noise in ("white", "ar05", "ar09"):
        sub = ints(noise=noise, disturbance="none", length=ge(5), snr=ge(50))
        res[f"T6_detection_by_noise_{noise}"] = {name: prop(sum(RULES[name](r) for r in sub), len(sub)) for name in ("R0", "R1", "R1n", "R2")}
    verdict = dict(
        T1=res["T1_false_admission_R1"]["ci"][1] <= 0.01, T2=res["T2_detection_R1"]["ci"][0] >= 0.90, T3=res["T3_false_admission_ar09_R1"]["ci"][1] <= 0.01,
        T4=res["T4_detection_R1_minus_R0"]["ci"][0] >= -0.01, T5=res["T5_false_admission_R1_minus_R0"]["ci"][1] <= 0.01)
    verdict["adopted"] = all(verdict.values())
    res["verdict"] = verdict
    out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(out, encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if not k.startswith("T6_states")}, indent=1, ensure_ascii=False, default=float))


if __name__ == "__main__":
    main()
