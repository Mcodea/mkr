"""Applique les critères D1-D5 (E1) et A1-A4 (E2) du protocole `protocole-orientation-identification.md` (figé, addenda 1-2). Usage : python analyze_orientation.py e1.jsonl e2.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402


def load(path):
    rows = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines()]
    return [r for r in rows if "crash" not in r], sum("crash" in r for r in rows)


def prop(k, n):
    return dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)


def e1(rows):
    res = {}
    dangerous = [r for r in rows if r["truth"] == "integrating" or (r["truth"] == "self_regulating" and r["settled"] is False)]
    res["D1_false_self_regulating_v2"] = prop(sum(r["v2"] == "self_regulating" for r in dangerous), len(dangerous))
    res["D5_false_self_regulating_v1"] = prop(sum(r["v1"] == "self_regulating" for r in dangerous), len(dangerous))
    res["D5_false_self_by_snr"] = {str(s): dict(v1=sum(r["v1"] == "self_regulating" for r in dangerous if r["snr"] == s), v2=sum(r["v2"] == "self_regulating" for r in dangerous if r["snr"] == s),
                                               n=sum(1 for r in dangerous if r["snr"] == s)) for s in sorted({r["snr"] for r in rows})}
    res["D1_split"] = dict(integrating_called_self_v2=sum(r["v2"] == "self_regulating" for r in dangerous if r["truth"] == "integrating"),
                           unsettled_called_self_v2=sum(r["v2"] == "self_regulating" for r in dangerous if r["truth"] == "self_regulating"),
                           n_integrating=sum(1 for r in dangerous if r["truth"] == "integrating"), n_unsettled=sum(1 for r in dangerous if r["truth"] == "self_regulating"))
    selfs = [r for r in rows if r["truth"] == "self_regulating" and r["length"] >= 5]
    res["D2_false_integrating_v2_L>=5"] = prop(sum(r["v2"] == "integrating" for r in selfs), len(selfs))
    ints = [r for r in rows if r["truth"] == "integrating" and r["length"] >= 5 and r["snr"] >= 50]
    res["D3_integrating_recognised_v2_L>=5_snr>=50"] = prop(sum(r["v2"] == "integrating" for r in ints), len(ints))
    settled = [r for r in rows if r["truth"] == "self_regulating" and r["settled"] and r["length"] >= 8 and r["snr"] >= 200]
    a, b = np.array([r["v2"] == "self_regulating" for r in settled], float), np.array([r["v1"] == "self_regulating" for r in settled], float)
    d = a - b
    rng = np.random.default_rng(20261129)
    boots = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
    res["D4_settled_self_recognised_L>=8_snr>=200"] = dict(n=len(settled), v2=float(a.mean()), v1=float(b.mean()), diff=float(d.mean()), ci=[float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))])
    for s in (50, 200, 1000):
        sel = [r for r in rows if r["truth"] == "self_regulating" and r["settled"] and r["length"] >= 8 and r["snr"] == s]
        res[f"D5_settled_self_recognised_L>=8_snr{s}"] = dict(n=len(sel), v1=float(np.mean([r["v1"] == "self_regulating" for r in sel])), v2=float(np.mean([r["v2"] == "self_regulating" for r in sel])))
    cells = collections.defaultdict(collections.Counter)
    for r in rows:
        cells[f"{r['truth']}|L{r['length']}|snr{r['snr']}"][r["v2"]] += 1
    res["D5_v2_categories_by_cell"] = {k: dict(v) for k, v in sorted(cells.items())}
    res["D5_v2_reasons_undetermined"] = dict(collections.Counter(r["v2_reason"] for r in rows if r["v2"] == "undetermined"))
    res["mode_in_E1"] = dict(collections.Counter(r["mode"] for r in rows))
    res["D1_passed"] = res["D1_false_self_regulating_v2"]["ci"][1] <= 0.01
    res["D2_passed"] = res["D2_false_integrating_v2_L>=5"]["ci"][1] <= 0.01
    res["D3_passed"] = res["D3_integrating_recognised_v2_L>=5_snr>=50"]["ci"][0] >= 0.90
    res["D4_passed"] = res["D4_settled_self_recognised_L>=8_snr>=200"]["ci"][0] >= 0.0
    return res


def e2(rows):
    res = {}
    by = collections.defaultdict(list)
    skipped = collections.Counter()
    for r in rows:
        if "skipped" in r:
            skipped[(r["variant"], r["skipped"])] += 1
        else:
            by[r["variant"]].append(r)
    res["skipped"] = {f"{a}|{b}": n for (a, b), n in skipped.items()}
    o = by["open"]
    res["A1_false_closed_on_open"] = prop(sum(r["mode"] == "closed_loop" for r in o), len(o))
    c = by["closed"]
    res["A2_closed_recognised"] = prop(sum(r["mode"] == "closed_loop" for r in c), len(c))
    m, a = by["open_manual"], by["closed_auto"]
    res["A3_declared_manual_open"] = prop(sum(r["mode"] == "open_loop" and r["proof"] == "declared" for r in m), len(m))
    res["A3_declared_auto_closed"] = prop(sum(r["mode"] == "closed_loop" and r["proof"] == "declared" for r in a), len(a))
    s = by["closed_saturated"]
    res["A4_saturated_closed_taken_for_open"] = prop(sum(r["mode"] == "open_loop" for r in s), len(s))
    res["A2_by_family"] = {f: prop(sum(r["mode"] == "closed_loop" for r in c if r["family"] == f), sum(1 for r in c if r["family"] == f)) for f in sorted({r["family"] for r in c})}
    res["A1_passed"] = res["A1_false_closed_on_open"]["ci"][1] <= 0.01
    res["A2_passed"] = res["A2_closed_recognised"]["ci"][0] >= 0.95
    res["A3_passed"] = res["A3_declared_manual_open"]["k"] == res["A3_declared_manual_open"]["n"] and res["A3_declared_auto_closed"]["k"] == res["A3_declared_auto_closed"]["n"]
    return res


def main(p1, p2, out=None):
    r1, c1 = load(p1)
    r2, c2 = load(p2)
    res = dict(E1=dict(cases=len(r1), crashed=c1, **e1(r1)), E2=dict(cases=len(r2), crashed=c2, **e2(r2)))
    res["adopt_dynamics_v2"] = bool(res["E1"]["D1_passed"] and res["E1"]["D2_passed"] and res["E1"]["D3_passed"] and res["E1"]["D4_passed"])
    res["adopt_acquisition"] = bool(res["E2"]["A1_passed"] and res["E2"]["A2_passed"] and res["E2"]["A3_passed"])
    print(json.dumps({k: v for k, v in res.items()}, indent=1, default=float)[:9000])
    if out:
        Path(out).write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:4])
