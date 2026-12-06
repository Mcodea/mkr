"""Analyse pré-enregistrée de F36b-1 (protocole-correction-incertitude-F36b.md, §2 critères S/R/P, §3 diagnostics D1-D3). Usage : python analyze_f36b.py f36b.jsonl [sortie.json]
Sélection/verdicts : voir le protocole ; ce script ne décide que des chiffres, la règle de sélection est appliquée par `select_f36b.py` sur les deux jeux de développement."""
import collections
import json
import sys
from pathlib import Path

from scipy.stats import fisher_exact

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_recourse import cp  # noqa: E402

OBJECTIVES = ("robust", "balanced", "performance")
ARMS = ("BASE", "A", "B", "C", "AB", "AC")
LOWER = {"performance": ("balanced", "robust"), "balanced": ("robust",), "robust": ()}
rec = lambda e: e.get("outcome") == "recommended"                  # noqa: E731
unstable = lambda e: rec(e) and not e.get("stable")                # noqa: E731
prop = lambda k, n: dict(k=k, n=n, rate=k / n if n else None, ci=cp(k, n) if n else None)   # noqa: E731


def analyse(rows):
    keys = collections.Counter((r["family"], r["length"], r["snr"], r["index"]) for r in rows)
    ok = [r for r in rows if "P1" in r and r["P1"].get("arms")]
    res = dict(cases=len(rows), crashes=sum("crash" in r for r in rows), duplicates=sum(v > 1 for v in keys.values()), analysable=len(ok),
               abstained=sum(1 for r in rows if "P1" in r and not r["P1"].get("arms")), identification_errors=sum("identification_error" in r for r in rows),
               policies=sorted({json.dumps(r.get("policies"), sort_keys=True) for r in rows}))
    for arm in ARMS:
        out = {}
        for o in OBJECTIVES:
            recs = [r for r in ok if rec(r["P1"]["arms"][arm][o])]
            inept = [r for r in recs if r["P1"]["arms"][arm][o].get("inept")]
            k_unstable = sum(unstable(r["P1"]["arms"][arm][o]) for r in recs)
            major = sum(unstable(r["P1"]["arms"][arm][o]) or (r["P1"]["arms"][arm][o].get("ms") or 0) > 2.5 for r in recs)
            base_safe = [r for r in ok if rec(r["P1"]["arms"]["BASE"][o]) and not r["P1"]["arms"]["BASE"][o].get("inept")]
            lost = [r for r in base_safe if not rec(r["P1"]["arms"][arm][o])]
            alt_rec = alt_inept = alt_unstable = 0
            for r in lost:
                for lower in LOWER[o]:
                    e = r["P1"]["arms"][arm][lower]
                    if rec(e):
                        alt_rec += 1
                        alt_inept += bool(e.get("inept"))
                        alt_unstable += unstable(e)
                        break
            base_inept = [r for r in ok if rec(r["P1"]["arms"]["BASE"][o]) and r["P1"]["arms"]["BASE"][o].get("inept")]
            out[o] = dict(recommended=len(recs), S_unstable=k_unstable, R_inept=prop(len(inept), len(recs)), major_loss_or_unstable=major,
                          R_verdict="not_evaluable" if len(recs) < 367 and not inept else bool(cp(len(inept), len(recs))[1] <= 0.01) if recs else "not_evaluable",
                          P_lost_of_base_safe=prop(len(lost), len(base_safe)), P_alternative_recommended=alt_rec, P_alternative_inept=alt_inept, P_alternative_unstable=alt_unstable,
                          D3_base_inept_not_recommended=prop(sum(not rec(r["P1"]["arms"][arm][o]) for r in base_inept), len(base_inept)),
                          D3_base_inept_still_inept=sum(rec(r["P1"]["arms"][arm][o]) and bool(r["P1"]["arms"][arm][o].get("inept")) for r in base_inept),
                          abstain_reasons=dict(collections.Counter(r["P1"]["arms"][arm][o].get("reason") for r in ok if r["P1"]["arms"][arm][o].get("outcome") == "abstained")))
        res[arm] = out
    # D1 : couverture du vrai retard
    d1 = collections.defaultdict(lambda: collections.Counter())
    for r in ok:
        d = r["P1"]["diag"]
        theta = d["info"].get("theta")
        if theta is None:
            continue
        lo, hi = d["delayInterval"]
        key = f"{r['P1']['selected']}/{r['family']}"
        d1[key]["n"] += 1
        d1[key]["onset_covers"] += lo <= theta <= hi
        prof = d.get("profile")
        if prof:
            d1[key]["profile_n"] += 1
            d1[key]["profile_covers"] += prof["low"] <= theta <= prof["high"] + (hi - lo)
            d1[key]["profile_unbounded_high"] += bool(prof.get("unboundedHigh"))
    res["D1_delay_coverage"] = {k: dict(v, onset_rate=v["onset_covers"] / v["n"], profile_rate=(v["profile_covers"] / v["profile_n"]) if v["profile_n"] else None) for k, v in sorted(d1.items())}
    # D2 : SOPDT sur la borne tau2~tau x sous-estimation du retard x inapte (BASE, un objectif au moins)
    table = collections.Counter()
    for r in ok:
        d = r["P1"]["diag"]
        if r["P1"]["selected"] != "SOPDT" or d["info"].get("theta") in (None, 0):
            continue
        under = d["delayInterval"][1] < 0.7 * d["info"]["theta"]
        bad = any(rec(r["P1"]["arms"]["BASE"][o]) and r["P1"]["arms"]["BASE"][o].get("inept") for o in OBJECTIVES)
        table[(bool(d.get("boundaryTau2")), bool(under), bool(bad))] += 1
    def fisher(a_idx):
        cells = {}
        for boundary in (True, False):
            for target in (True, False):
                cells[(boundary, target)] = sum(v for (b, u, bad), v in table.items() if b == boundary and (u, bad)[a_idx] == target)
        return dict(table={f"boundary={b},target={t}": v for (b, t), v in cells.items()}, fisher_p=fisher_exact([[cells[(True, True)], cells[(True, False)]], [cells[(False, True)], cells[(False, False)]]])[1])
    res["D2_boundary_vs_underestimated_delay"] = fisher(0)
    res["D2_boundary_vs_inept"] = fisher(1)
    res["D2_cells(boundary,underestimated,inept)"] = {str(k): v for k, v in sorted(table.items())}
    return res


if __name__ == "__main__":
    rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
    out = json.dumps(analyse(rows), indent=1, ensure_ascii=False, default=float)
    print(out)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(out, encoding="utf-8")
