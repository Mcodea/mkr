"""Applique les critères G1-G5 du protocole `protocole-comparaison-familles.md` (figé). Usage : python analyze_families.py families.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

LIMITS = (2.0, 1.7, 2.5, 3.0)


def emitted(s):
    return bool(s) and s.get("controller") is not None and s.get("truth") is not None


def inept(s, limit):
    if not emitted(s):
        return False
    t = s["truth"]
    return (not t["stable"]) or t["ms"] is None or t["ms"] > limit


def prop(k, n):
    return dict(k=int(k), n=int(n), rate=k / n if n else None, ci=cp(int(k), int(n)) if n else None)


def boot(d, rng, n=2000):
    d = np.asarray(d, float)
    b = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(n)]
    return float(d.mean()), [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


def main(path, out=None):
    rows, crashed = [], 0
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if "crash" in r:
            crashed += 1
        elif "identification_error" not in r and "B0" in r and "B1" in r:
            rows.append(r)
    rng = np.random.default_rng(20261130)
    res = dict(cases=len(rows), crashed=crashed)
    for limit in LIMITS:
        i0 = np.array([inept(r["B0"], limit) for r in rows]); i1 = np.array([inept(r["B1"], limit) for r in rows])
        e0 = np.array([emitted(r["B0"]) for r in rows]); e1 = np.array([emitted(r["B1"]) for r in rows])
        diff, ci = boot(i1.astype(float) - i0.astype(float), rng)
        block = dict(emitted_B0=prop(e0.sum(), len(rows)), emitted_B1=prop(e1.sum(), len(rows)), inept_B0=prop(i0.sum(), len(rows)), inept_B1=prop(i1.sum(), len(rows)),
                     inept_among_emitted_B0=prop(i0.sum(), e0.sum()), inept_among_emitted_B1=prop(i1.sum(), e1.sum()), G2_diff=diff, G2_ci=ci)
        cov, covci = boot(e1.astype(float) - e0.astype(float), rng)
        block["coverage_diff"], block["coverage_diff_ci"] = cov, covci
        abst = e0 & ~e1
        block["G5_abstained_on_B0_emitted"] = prop(i0[abst].sum(), abst.sum())
        block["G5_base_rate_B0"] = float(i0.sum() / max(e0.sum(), 1))
        res[str(limit)] = block
    primary = res["2.0"]
    ints = [r for r in rows if r["truth"] == "integrating" and r["length"] >= 5 and r["snr"] >= 50]
    res["G3_integrator_selected_B1"] = prop(sum(r["B1"].get("selected") == "Integrateur" for r in ints), len(ints))
    res["G3_B0_inept_on_these"] = prop(sum(inept(r["B0"], 2.0) for r in ints), len(ints))
    res["G3_B0_emitted_on_these"] = prop(sum(emitted(r["B0"]) for r in ints), len(ints))
    res["G3_B1_inept_on_these"] = prop(sum(inept(r["B1"], 2.0) for r in ints), len(ints))
    selfs = [r for r in rows if r["truth"] == "self_regulating" and r["length"] >= 5]
    res["G4_false_integrator_B1"] = prop(sum(r["B1"].get("selected") == "Integrateur" for r in selfs), len(selfs))
    cells = collections.defaultdict(collections.Counter)
    for r in rows:
        cells[f"{r['truth']}|L{r['length']}|snr{r['snr']}"][str(r["B1"].get("selected")) + ("*" if emitted(r["B1"]) else "")] += 1
    res["B1_selected_by_cell"] = {k: dict(v) for k, v in sorted(cells.items())}
    by_truth = {}
    for t in ("self_regulating", "integrating"):
        sel = [r for r in rows if r["truth"] == t]
        by_truth[t] = dict(n=len(sel), B0_emitted=prop(sum(emitted(r["B0"]) for r in sel), len(sel)), B1_emitted=prop(sum(emitted(r["B1"]) for r in sel), len(sel)),
                           B0_inept=prop(sum(inept(r["B0"], 2.0) for r in sel), sum(emitted(r["B0"]) for r in sel)), B1_inept=prop(sum(inept(r["B1"], 2.0) for r in sel), sum(emitted(r["B1"]) for r in sel)))
    res["by_truth"] = by_truth
    res["G1_passed"] = primary["inept_among_emitted_B1"]["ci"][1] <= 0.05
    res["G2_passed"] = primary["G2_ci"][1] <= 0.01
    res["G3_passed"] = res["G3_integrator_selected_B1"]["ci"][0] >= 0.80
    res["G4_passed"] = res["G4_false_integrator_B1"]["ci"][1] <= 0.01
    g5 = primary["G5_abstained_on_B0_emitted"]
    res["G5_passed"] = g5["n"] == 0 or (g5["ci"][0] is not None and g5["ci"][0] > primary["G5_base_rate_B0"])
    res["adopt"] = all(res[k] for k in ("G1_passed", "G2_passed", "G3_passed", "G4_passed", "G5_passed"))
    print(json.dumps({k: v for k, v in res.items() if k not in ("B1_selected_by_cell",)}, indent=1, default=float))
    if out:
        Path(out).write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:3])
