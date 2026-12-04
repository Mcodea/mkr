"""Mesures M1-M4 de `protocole-compromis-robustesse-performance-F22.md` (figé). Usage : python analyze_f22.py f21.jsonl.gz [sortie.json]"""
import collections
import gzip
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

rows = [json.loads(l) for l in gzip.open(sys.argv[1], "rt", encoding="utf-8")]
ok = [r for r in rows if "P0" in r and "P1" in r]
pairs = [r for r in ok if all(r[a].get("outcome") == "recommended" and r[a].get("stable") and r[a].get("iae") for a in ("P0", "P1"))]


def q(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, int(p * len(values)))] if values else None


def summary(items):
    ratios = [r["P1"]["iae"] / r["P0"]["iae"] for r in items]
    n = len(ratios)
    prop = lambda k: dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)   # noqa: E731
    return dict(n=n, median=statistics.median(ratios) if n else None, p10=q(ratios, 0.1), p90=q(ratios, 0.9), max=max(ratios) if ratios else None,
                gt2=prop(sum(x > 2 for x in ratios)), gt5=prop(sum(x > 5 for x in ratios)), faster=prop(sum(x < 1 for x in ratios)))


res = dict(cases=len(rows), analysable=len(ok), paired_stable=len(pairs), M1_all=summary(pairs))
res["M2_P0_safe"] = summary([r for r in pairs if not r["P0"]["inept"]])
res["M2_P0_inept"] = summary([r for r in pairs if r["P0"]["inept"]])
strata = collections.defaultdict(list)
for r in pairs:
    strata[f"{r['family']}/L{r['length']}/SNR{r['snr']}"].append(r)
res["M1_strata"] = {k: summary(v) for k, v in sorted(strata.items())}
res["M1_P0_safe_strata"] = {k: summary([r for r in v if not r["P0"]["inept"]]) for k, v in sorted(strata.items())}
resp = [r["P1"]["responseSeconds"] for r in pairs if r["P1"].get("responseSeconds")]
res["M4_P1_responseSeconds"] = dict(n=len(resp), median=statistics.median(resp), p10=q(resp, 0.1), p90=q(resp, 0.9))
out = json.dumps(res, indent=1, ensure_ascii=False)
print(out)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
