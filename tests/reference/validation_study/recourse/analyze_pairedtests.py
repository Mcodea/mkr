"""Critères K1-K4 du protocole `protocole-test-comparaison-modeles.md` (figé). Usage : python analyze_pairedtests.py w4.jsonl [sortie.json]"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

TESTS = ("F", "DM", "CW")


def prop(k, n):
    return dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)


def main():
    rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
    crashes = sum("crash" in r for r in rows)
    rows = [r for r in rows if "crash" not in r]
    fitted = [r for r in rows if r["fitted"]]
    res = dict(cases=len(rows), crashes=crashes, fitted=len(fitted), not_fitted=collections.Counter(r["error"] for r in rows if not r["fitted"]))
    h0 = lambda **kw: [r for r in fitted if r["family"] == "P1" and all(r[k] == v for k, v in kw.items())]
    for t in TESTS:
        for noise in ("white", "ar05", "ar09"):
            sub = h0(noise=noise)
            res[f"K1K2_size_{t}_{noise}"] = prop(sum(r[t] for r in sub), len(sub))
    material = [r for r in fitted if r["family"] in ("P2", "P3") and r["noise"] == "white" and r["snr"] >= 200 and r["material_error"] > 0.01]
    res["K3_material_cases"] = len(material)
    for t in TESTS:
        res[f"K3_power_{t}"] = prop(sum(r[t] for r in material), len(material))
    rng = np.random.default_rng(20261130)
    for t in ("DM", "CW"):
        d = np.array([float(r[t]) - float(r["F"]) for r in material])
        boots = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)] if len(d) else [0]
        res[f"K3_power_{t}_minus_F"] = dict(n=len(d), diff=float(d.mean()) if len(d) else None, ci=[float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))])
    for fam in ("P2", "P3"):
        for noise in ("white", "ar05", "ar09"):
            for snr in (50, 200, 1000):
                sub = [r for r in fitted if r["family"] == fam and r["noise"] == noise and r["snr"] == snr]
                res[f"K4_{fam}_{noise}_snr{snr}"] = dict(n=len(sub), material=sum(r["material_error"] > 0.01 for r in sub), **{t: sum(r[t] for r in sub) for t in TESTS})
    ok = lambda name: res[name]["ci"][1] <= 0.08
    sizes = {t: dict(K1=all(ok(f"K1K2_size_{t}_white") for _ in [0]), K2=ok(f"K1K2_size_{t}_ar09")) for t in TESTS}
    res["size_verdict"] = sizes
    keep_F = sizes["F"]["K1"] and sizes["F"]["K2"]
    chosen = "F"
    if not keep_F:
        for t in ("CW", "DM"):
            if sizes[t]["K1"] and sizes[t]["K2"] and res[f"K3_power_{t}_minus_F"]["ci"][0] >= -0.05:
                chosen = t
                break
    res["decision"] = dict(F_satisfies_K1_K2=keep_F, replacement=chosen)
    out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(out, encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if not k.startswith("K4")}, indent=1, ensure_ascii=False, default=float))


if __name__ == "__main__":
    main()
