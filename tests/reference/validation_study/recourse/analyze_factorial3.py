"""Critères H1-H4 de `protocole-orientation-aide-F3.md` (figé). Usage : python analyze_factorial3.py f3.jsonl [sortie.json]"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

ARMS = ("A0", "A1", "N", "B", "V")
SELF, INTEGRATING = ("P1", "P2", "P3", "P6"), ("I1", "I2")


def prop(k, n):
    return dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)


def rec(r, a):
    return r.get(a, {}).get("outcome") == "recommended"


def inept(r, a):
    return rec(r, a) and bool(r[a]["inept"])


def safe(r, a):
    return rec(r, a) and not r[a]["inept"]


def boot(values, seed=20261130):
    d = np.asarray(values, float)
    if not len(d):
        return dict(n=0, diff=None, ci=[None, None])
    rng = np.random.default_rng(seed)
    b = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
    return dict(n=int(len(d)), diff=float(d.mean()), ci=[float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))])


rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
crashes = sum("crash" in r for r in rows)
rows = [r for r in rows if "crash" not in r]
for r in rows:
    r["exploitable"] = any(safe(r, a) for a in ARMS)
expl = [r for r in rows if r["exploitable"]]
res = dict(generated=len(rows), crashes=crashes, exploitable=len(expl), identification_errors=sum("identification_error" in r for r in rows))
res["arms"] = {a: dict(recommendations=sum(rec(r, a) for r in rows), inept=prop(sum(inept(r, a) for r in rows), sum(rec(r, a) for r in rows)),
                       coverage_exploitable=prop(sum(safe(r, a) for r in expl), len(expl)), unjustified_refusals=sum(not rec(r, a) for r in expl),
                       coverage_by_family={f: prop(sum(safe(r, a) for r in expl if r["family"] == f), sum(1 for r in expl if r["family"] == f)) for f in SELF + INTEGRATING},
                       coverage_by_noise={nz: prop(sum(safe(r, a) for r in expl if r["noise"] == nz), sum(1 for r in expl if r["noise"] == nz)) for nz in ("white", "ar09")}) for a in ARMS}
v = res["arms"]["V"]
res["H1_inept_V"] = v["inept"]
res["H2_coverage_V_minus_N"] = boot([float(safe(r, "V")) - float(safe(r, "N")) for r in expl])
res["H2_self_regulating_V_minus_A0"] = boot([float(safe(r, "V")) - float(safe(r, "A0")) for r in expl if r["family"] in SELF])
res["H4_unjustified_V_minus_B"] = boot([float(not rec(r, "V")) - float(not rec(r, "B")) for r in expl])


def orient_stats(policy):
    key = "orientation_" + policy
    out = {}
    pick = lambda **kw: [r for r in rows if key in r and all(r[k] == val if not callable(val) else val(r[k]) for k, val in kw.items())]
    ge = lambda x: (lambda q: q >= x)
    settled = lambda r: r["truth"] == "self_regulating"
    out["false_integrating_white"] = prop(sum(r[key]["category"] == "integrating" for r in pick(noise="white", length=ge(5), snr=ge(50)) if settled(r)),
                                          sum(1 for r in pick(noise="white", length=ge(5), snr=ge(50)) if settled(r)))
    out["false_integrating_ar09"] = prop(sum(r[key]["category"] == "integrating" for r in pick(noise="ar09", length=ge(5), snr=ge(50)) if settled(r)),
                                         sum(1 for r in pick(noise="ar09", length=ge(5), snr=ge(50)) if settled(r)))
    for f in INTEGRATING:
        sub = [r for r in pick(noise="white", length=ge(5), snr=ge(50)) if r["family"] == f]
        out[f"integrating_recognised_{f}"] = prop(sum(r[key]["category"] == "integrating" for r in sub), len(sub))
    ints = [r for r in pick(noise="white", length=ge(5), snr=ge(50)) if r["truth"] == "integrating"]
    out["false_self_regulating_on_integrators"] = prop(sum(r[key]["category"] == "self_regulating" for r in ints), len(ints))
    return out


res["H3_orientation_v2"], res["H3_orientation_v3"] = orient_stats("v2"), orient_stats("v3")
o = res["H3_orientation_v3"]
verdict = dict(H1=v["inept"]["ci"][1] <= 0.01 if v["recommendations"] else False, H2a=res["H2_coverage_V_minus_N"]["ci"][0] >= -0.02, H2b=res["H2_self_regulating_V_minus_A0"]["ci"][0] >= -0.05,
               H3=bool(o["false_integrating_white"]["ci"][1] <= 0.01 and o["integrating_recognised_I1"]["ci"][0] >= 0.85 and o["integrating_recognised_I2"]["ci"][0] >= 0.85
                       and o["false_self_regulating_on_integrators"]["ci"][1] <= 0.01 and o["false_integrating_ar09"]["ci"][1] <= 0.01),
               H4=res["H4_unjustified_V_minus_B"]["ci"][1] <= 0.0)
verdict["adopted"] = all(verdict.values())
res["verdict"] = verdict
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
print(out)
