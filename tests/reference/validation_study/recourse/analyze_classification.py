"""Applique les critères S1-S4 du protocole `protocole-classification-reponse.md` (figé). Usage : python analyze_classification.py classification.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402


def main(path, out=None):
    rows = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines()]
    crashed = [r for r in rows if "crash" in r]
    rows = [r for r in rows if "crash" not in r]
    res = dict(cases=len(rows), crashed=len(crashed))
    cells = collections.defaultdict(collections.Counter)
    for r in rows:
        cells[(r["truth"], r["family"], r["length"], r["snr"])][r["category"]] += 1
    res["cells"] = {f"{t}|{f}|L{l}|snr{s}": dict(c) for (t, f, l, s), c in sorted(cells.items())}
    def tally(pred_truth, pred_cat, filt):
        sel = [r for r in rows if r["truth"] == pred_truth and filt(r)]
        k = sum(r["category"] == pred_cat for r in sel)
        return dict(n=len(sel), k=k, rate=k / len(sel) if sel else None, ci=cp(k, len(sel)) if sel else None)
    res["S1_false_integrating_L>=5"] = tally("self_regulating", "integrating", lambda r: r["length"] >= 5)
    res["S2_integrating_recognised_L>=5_snr>=50"] = tally("integrating", "integrating", lambda r: r["length"] >= 5 and r["snr"] >= 50)
    res["S4_integrating_called_self_L>=5"] = tally("integrating", "self_regulating", lambda r: r["length"] >= 5)
    res["S3_undetermined_by_length_snr"] = {f"{t}|L{l}|snr{s}": round(sum(r["category"] == "undetermined" for r in rows if r["truth"] == t and r["length"] == l and r["snr"] == s) /
                                                                    max(1, sum(1 for r in rows if r["truth"] == t and r["length"] == l and r["snr"] == s)), 3)
                                            for t in ("self_regulating", "integrating") for l in (3, 5, 8) for s in (20, 50, 200, 1000)}
    res["errors_L3"] = {f"{a}->{b}": n for (a, b), n in collections.Counter((r["truth"], r["category"]) for r in rows if r["length"] == 3).items()}
    res["S1_by_family"] = {f: tally("self_regulating", "integrating", lambda r, f=f: r["length"] >= 5 and r["family"] == f) for f in ("P1", "P2", "P3", "P6")}
    s1, s2, s4 = res["S1_false_integrating_L>=5"], res["S2_integrating_recognised_L>=5_snr>=50"], res["S4_integrating_called_self_L>=5"]
    res["S1_passed"] = s1["ci"][1] <= 0.01
    res["S2_passed"] = s2["ci"][0] >= 0.90
    res["S4_passed"] = s4["ci"][1] <= 0.01
    res["adopt_as_hint"] = bool(res["S1_passed"] and res["S2_passed"] and res["S4_passed"])
    print(json.dumps({k: v for k, v in res.items() if k not in ("cells",)}, indent=1, default=float))
    if out:
        Path(out).write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:3])
