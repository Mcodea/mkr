"""Critères Q1-Q3 de `protocole-integrateurs-faible-SNR-F17.md` (figé). Usage : python analyze_f17.py f17.jsonl [sortie.json]
Q3 lit F16 (donnees-recourse/f16.jsonl.gz) restreint à SNR <= 50."""
import collections
import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from analyze_recourse import cp  # noqa: E402

rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
keys = collections.Counter((r["family"], r["length"], r["snr"], r["index"]) for r in rows)
ok = [r for r in rows if "crash" not in r]
integ = [r for r in ok if r.get("B1", {}).get("selected") == "Integrateur" and r["B1"].get("controller") and r["B1"].get("truth")]
inept = lambda r: (not r["B1"]["truth"]["stable"]) or r["B1"]["truth"]["ms"] > 2.0          # noqa: E731
prop = lambda k, n: dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)   # noqa: E731
res = dict(cases=len(rows), crashes=len(rows) - len(ok), duplicates=sum(v > 1 for v in keys.values()), policies=sorted({json.dumps(r.get("policies"), sort_keys=True) for r in ok}))
bad = [r for r in integ if inept(r)]
res["Q1"] = prop(len(bad), len(integ))
n = len(integ)
res["Q1_verdict"] = "not_evaluable" if (n < 367) else bool(res["Q1"]["ci"][1] <= 0.01)
strata = {}
for label, key in (("snr", lambda r: r["snr"]), ("length", lambda r: r["length"]), ("family", lambda r: r["family"]), ("family_length_snr", lambda r: f'{r["family"]}/L{r["length"]}/SNR{r["snr"]}')):
    groups = collections.defaultdict(list)
    for r in integ:
        groups[key(r)].append(r)
    strata[label] = {str(k): prop(sum(inept(r) for r in v), len(v)) for k, v in sorted(groups.items(), key=lambda kv: str(kv[0]))}
res["Q1_strata_descriptive"] = strata
with_diag = [r for r in integ if "diag" in r["B1"]]
d = lambda r: r["B1"]["diag"]                                                     # noqa: E731
res["Q2_coverage_all"] = dict(n=len(with_diag), gain=prop(sum(d(r)["gainInBox"] for r in with_diag), len(with_diag)), delay=prop(sum(d(r)["delayInBox"] for r in with_diag), len(with_diag)),
                              joint=prop(sum(d(r)["gainInBox"] and d(r)["delayInBox"] for r in with_diag), len(with_diag)),
                              delay_theta_only_I2=prop(sum(d(r)["delayThetaInBox"] for r in with_diag if r["family"] == "I2"), sum(r["family"] == "I2" for r in with_diag)))
badd = [r for r in bad if "diag" in r["B1"]]
res["Q2_inept"] = dict(n=len(bad), with_diagnostic=len(badd), outside_box=sum(not (d(r)["gainInBox"] and d(r)["delayInBox"]) for r in badd), inside_box=sum(d(r)["gainInBox"] and d(r)["delayInBox"] for r in badd),
                       cases=[dict(family=r["family"], length=r["length"], snr=r["snr"], index=r["index"], ms=r["B1"]["truth"]["ms"], stable=r["B1"]["truth"]["stable"], gainInBox=d(r)["gainInBox"], delayInBox=d(r)["delayInBox"],
                                   gainRatio=d(r)["gain"] / d(r)["trueGain"], delayRatio=d(r)["delay"] / d(r)["trueDelay"], halfDelayOverDelay=d(r)["halfDelay"] / d(r)["delay"]) for r in badd])
res["Q2_H1_dominant"] = (res["Q2_inept"]["outside_box"] > 0.5 * len(badd)) if badd else None
f16 = [json.loads(l) for l in gzip.open(HERE.parents[3] / "docs/science/lot4/donnees-recourse/f16.jsonl.gz", "rt")]
f16i = [r for r in f16 if r.get("B1", {}).get("selected") == "Integrateur" and r["B1"].get("controller") and r["B1"].get("truth") and r["snr"] <= 50]
k16 = sum(inept(r) for r in f16i)
sub17 = [r for r in integ if r["snr"] <= 50]
res["Q3_cumulative_snr_le_50"] = dict(F16=prop(k16, len(f16i)), F17=prop(len(bad), len(sub17)), cumulative=prop(k16 + len(bad), len(f16i) + len(sub17)))
out = json.dumps(res, indent=1, ensure_ascii=False, default=float)
print(out)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
