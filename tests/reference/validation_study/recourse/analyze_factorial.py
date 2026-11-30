"""Critères G1-G4 et effets isolés de `protocole-etude-factorielle-F2.md` (figé). Usage : python analyze_factorial.py f2.jsonl [sortie.json]"""
import itertools
import json
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

CONFIGS = [f"O{o}E{e}C{c}" for o in (0, 1) for e in (0, 1) for c in (0, 1)]
ARMS = ["A0", "A1"] + CONFIGS
SELF, INTEGRATING = ("P1", "P2", "P3", "P6"), ("I1", "I2")


def prop(k, n):
    return dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)


def recommended(row, arm):
    return row.get(arm, {}).get("outcome") == "recommended"


def inept(row, arm):
    return recommended(row, arm) and bool(row[arm]["inept"])


def safe(row, arm):
    return recommended(row, arm) and not row[arm]["inept"]


def boot(values, seed=20261130):
    d = np.asarray(values, float)
    if not len(d):
        return dict(n=0, diff=None, ci=[None, None])
    rng = np.random.default_rng(seed)
    b = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
    return dict(n=int(len(d)), diff=float(d.mean()), ci=[float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))])


def main():
    rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
    crashes = sum("crash" in r for r in rows)
    rows = [r for r in rows if "crash" not in r]
    for r in rows:
        r["exploitable"] = any(safe(r, a) for a in ARMS)
    exploitable = [r for r in rows if r["exploitable"]]
    res = dict(generated=len(rows), crashes=crashes, identification_errors=sum("identification_error" in r for r in rows), exploitable=len(exploitable))
    res["exploitable_by_truth"] = {t: dict(generated=sum(r["truth"] == t for r in rows), exploitable=sum(r["truth"] == t for r in exploitable)) for t in ("self_regulating", "integrating")}
    res["exploitable_by_family"] = {f: dict(generated=sum(r["family"] == f for r in rows), exploitable=sum(r["family"] == f for r in exploitable)) for f in SELF + INTEGRATING}
    arms = {}
    for a in ARMS:
        recs = [r for r in rows if recommended(r, a)]
        arms[a] = dict(
            recommendations=len(recs), inept_among_recommendations=prop(sum(inept(r, a) for r in recs), len(recs)),
            coverage_exploitable=prop(sum(safe(r, a) for r in exploitable), len(exploitable)), coverage_generated=prop(sum(safe(r, a) for r in rows), len(rows)),
            unjustified_refusals=sum((not recommended(r, a)) for r in exploitable),
            refusal_causes={k: sum(1 for r in exploitable if not recommended(r, a) and (r.get(a, {}).get("outcome", "none") + ":" + str(r.get(a, {}).get("cause", r.get(a, {}).get("reason", ""))).split(":")[0] == k)) for k in ("abstained", "tuning_refused", "error")},
            uncertainty_quantified=prop(sum(bool(r[a].get("uncertaintyQuantified")) for r in recs), len(recs)),
            coverage_by_family={f: prop(sum(safe(r, a) for r in exploitable if r["family"] == f), sum(1 for r in exploitable if r["family"] == f)) for f in SELF + INTEGRATING})
        ratios = [r[a]["iae"] / r["A0"]["iae"] for r in rows if safe(r, a) and safe(r, "A0") and r[a].get("iae") and r["A0"].get("iae")]
        arms[a]["iae_ratio_vs_A0"] = dict(n=len(ratios), median=statistics.median(ratios) if ratios else None)
    res["arms"] = arms
    # critères G1-G4
    verdict = {}
    for x in CONFIGS:
        g1 = arms[x]["inept_among_recommendations"]["ci"][1] <= 0.01 if arms[x]["recommendations"] else False
        g2d = boot([float(inept(r, x)) - float(inept(r, "A0")) for r in rows])
        g2 = g2d["ci"][1] is not None and g2d["ci"][1] <= 0.005
        g3 = {f: prop(sum(safe(r, x) for r in exploitable if r["family"] == f and r["length"] >= 5 and r["snr"] >= 50), sum(1 for r in exploitable if r["family"] == f and r["length"] >= 5 and r["snr"] >= 50)) for f in INTEGRATING}
        g3ok = all(v["n"] and v["ci"][0] >= 0.80 for v in g3.values())
        g4d = boot([float(safe(r, x)) - float(safe(r, "A0")) for r in exploitable if r["family"] in SELF])
        g4 = g4d["ci"][0] is not None and g4d["ci"][0] >= -0.05
        verdict[x] = dict(G1=g1, G2=g2, G2_detail=g2d, G3=g3ok, G3_detail=g3, G4=g4, G4_detail=g4d, adoptable=bool(g1 and g2 and g3ok and g4))
    res["verdict"] = verdict
    adoptable = [x for x in CONFIGS if verdict[x]["adoptable"]]
    best = None
    if adoptable:
        top = max(arms[x]["coverage_exploitable"]["rate"] for x in adoptable)
        near = [x for x in adoptable if arms[x]['coverage_exploitable']['ci'][1] >= top]          # IC recouvrant la meilleure couverture ponctuelle
        best = min(near or adoptable, key=lambda x: (sum(c == "1" for c in x[1::2]), x))
    res["selected_configuration"] = best
    # effets isolés (contrastes appariés, autres facteurs fixés puis regroupés)
    effects = {}
    for name, pos in (("O", 1), ("E", 3), ("C", 5)):
        pairs = []
        for combo in itertools.product((0, 1), repeat=2):
            others = [k for k in (0, 1, 2) if k != pos // 2]
            def key(level):
                v = [0, 0, 0]; v[pos // 2] = level; v[others[0]], v[others[1]] = combo
                return f"O{v[0]}E{v[1]}C{v[2]}"
            pairs.append((key(1), key(0)))
        effects[name] = dict(
            coverage_exploitable=boot([float(safe(r, on)) - float(safe(r, off)) for r in exploitable for on, off in pairs]),
            inept_all_generated=boot([float(inept(r, on)) - float(inept(r, off)) for r in rows for on, off in pairs]),
            coverage_integrating=boot([float(safe(r, on)) - float(safe(r, off)) for r in exploitable if r["truth"] == "integrating" for on, off in pairs]),
            coverage_self_regulating=boot([float(safe(r, on)) - float(safe(r, off)) for r in exploitable if r["truth"] == "self_regulating" for on, off in pairs]))
    res["effects"] = effects
    out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(out, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
