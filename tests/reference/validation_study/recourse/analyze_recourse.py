"""Analyse de l'étude du wrapper de recours — applique le protocole figé v1.0 (docs/science/lot4/protocole-echelle-de-recours.md §3-§6) SANS le modifier.

  python analyze_recourse.py --calibration calibration.jsonl                        -> choisit M_adm (calibration seule)
  python analyze_recourse.py --calibration calibration.jsonl --validation validation.jsonl --out resultats.json --markdown rapport.md

La décision du wrapper pour une valeur M de `admissibleMs` est reconstruite exactement : premier candidat de [A, B] disponible, stable sur tout l'ensemble de modèles
compatibles et de Ms pire <= M ; sinon abstention (identique à `tuning_recourse.calculate`, vérifié par test d'équivalence)."""
import argparse
import collections
import json
import math
from pathlib import Path

import numpy as np
from scipy import stats

GRID = [round(1.5 + 0.1 * i, 1) for i in range(11)]
ALPHA_CAL = 0.025
LIMITS = (2.0, 1.7, 2.5, 3.0)
BOOT = 2000
SEED = 20261129
MIN_INEPT = 30


def cp(k, n, level=0.95):
    if n == 0:
        return (None, None)
    a = (1 - level) / 2
    low = 0.0 if k == 0 else float(stats.beta.ppf(a, k, n - k + 1))
    high = 1.0 if k == n else float(stats.beta.ppf(1 - a, k + 1, n - k))
    return (low, high)


def load(path):
    rows, skipped = [], collections.Counter()
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if "crash" in r:
            skipped["crash"] += 1
        elif "identification_error" in r:
            skipped["identification_error"] += 1
        elif "wrapper_error" in r:
            skipped["wrapper_error"] += 1
        else:
            rows.append(r)
    return rows, dict(skipped)


def metrics_of(row, name):
    m = row.get(name)
    if m and m.get("same_as_A"):
        m = row.get("A")
    return m


def inept(m, limit):
    """Réglage inapte : non stable par les DEUX méthodes (désaccord ou indécidable = inapte), ou Ms vrai > limite, ou mesure invalide."""
    if m is None or not m.get("valid"):
        return True
    return not (m.get("nyquist_stable") is True and m.get("time_stable") is True) or m["ms"] > limit


def decide(row, m_adm):
    """Retourne 'A', 'B' ou None (abstention)."""
    for name, cand in zip(("A", "B"), row["candidates"]):
        if cand.get("available") and cand.get("internallyStable") and cand.get("worstPeakSensitivity") is not None and cand["worstPeakSensitivity"] <= m_adm:
            return name
    return None


def calibrate(rows):
    table = []
    ident = [r for r in rows]
    for m in GRID:
        emitted = inepts = 0
        for r in ident:
            pick = decide(r, m)
            if pick:
                emitted += 1
                inepts += inept(metrics_of(r, pick), 2.0)
        low, high = cp(inepts, len(ident))
        table.append(dict(M=m, emitted=emitted, coverage=emitted / len(ident), inept=inepts, risk_all=inepts / len(ident), risk_all_cp_upper=high))
    ok = [t for t in table if t["risk_all_cp_upper"] is not None and t["risk_all_cp_upper"] <= ALPHA_CAL]
    chosen = max(ok, key=lambda t: t["M"])["M"] if ok else GRID[0]
    return chosen, table, len(ident)


def boot_ci(values_fn, n, rng):
    stats_ = []
    for _ in range(BOOT):
        idx = rng.integers(0, n, n)
        stats_.append(values_fn(idx))
    return (float(np.percentile(stats_, 2.5)), float(np.percentile(stats_, 97.5)))


def analyse(rows, m_adm, label):
    rng = np.random.default_rng(SEED)
    out = dict(label=label, cases=len(rows), M_adm=m_adm)
    arrays = {}
    for limit in LIMITS:
        a_emit = np.array([r["candidates"][0].get("available") and r.get("reference_controller") is not None for r in rows])
        a_inept = np.array([bool(a_emit[i]) and inept(metrics_of(r, "A"), limit) for i, r in enumerate(rows)])
        picks = [decide(r, m_adm) for r in rows]
        w_emit = np.array([p is not None for p in picks])
        w_inept = np.array([bool(p) and inept(metrics_of(r, p), limit) for p, r in zip(picks, rows)])
        arrays[limit] = (a_emit, a_inept, w_emit, w_inept, picks)
    a_emit, a_inept, w_emit, w_inept, picks = arrays[2.0]
    U = np.nonzero(a_emit)[0]
    out["U"] = int(len(U))
    out["identified"] = len(rows)
    out["gate_accepted_in_U"] = int(sum(rows[i].get("gate_accepted", False) for i in U))
    out["a_matches_reference_rate"] = float(np.mean([r.get("wrapper_a_matches_reference") is True for r in rows if r.get("reference_controller")]))

    def block(limit, subset=None):
        a_e, a_i, w_e, w_i, _ = arrays[limit]
        idx = np.nonzero(a_e)[0] if subset is None else np.array([i for i in np.nonzero(a_e)[0] if subset(rows[i])], dtype=int)
        n = len(idx)
        res = dict(limit=limit, n=int(n))
        if n == 0:
            return res
        ai, wi, we = a_i[idx], w_i[idx], w_e[idx]
        res["risk_A"] = float(ai.mean()); res["risk_A_ci"] = cp(int(ai.sum()), n)
        res["risk_W"] = float(wi.mean()); res["risk_W_ci"] = cp(int(wi.sum()), n)
        diff = lambda ix: float(wi[ix].mean() - ai[ix].mean())
        res["risk_diff"] = diff(np.arange(n)); res["risk_diff_ci"] = boot_ci(diff, n, rng)
        res["emitted_W"] = int(we.sum())
        res["risk_W_among_emitted"] = float(wi.sum() / max(we.sum(), 1)); res["risk_W_among_emitted_ci"] = cp(int(wi.sum()), int(we.sum()))
        n_inept_a = int(ai.sum())
        recovered = int((ai & we & ~wi).sum())
        res["inept_A"] = n_inept_a; res["recovered"] = recovered
        res["recovery"] = recovered / n_inept_a if n_inept_a else None
        res["recovery_ci"] = cp(recovered, n_inept_a) if n_inept_a else (None, None)
        res["abstained_on_inept_A"] = int((ai & ~we).sum())
        res["still_inept_on_inept_A"] = int((ai & we & wi).sum())
        res["regressions_inept"] = int((~ai & wi).sum())              # A apte -> wrapper inapte
        res["availability_losses"] = int((~ai & ~we).sum())           # A apte -> abstention
        absts = ~we
        res["abstentions"] = int(absts.sum())
        k = int((ai & absts).sum())
        res["abstention_precision"] = k / int(absts.sum()) if absts.sum() else None
        res["abstention_precision_ci"] = cp(k, int(absts.sum()))
        res["base_rate"] = float(ai.mean())
        return res

    out["primary"] = {str(limit): block(limit) for limit in LIMITS}
    # couverture sur TOUS les cas identifiés
    a_cov = np.array([r.get("reference_controller") is not None for r in rows])
    w_cov = np.array([p is not None for p in picks])
    cov_diff = lambda ix: float(w_cov[ix].mean() - a_cov[ix].mean())
    out["coverage"] = dict(A=float(a_cov.mean()), W=float(w_cov.mean()), diff=cov_diff(np.arange(len(rows))), diff_ci=boot_ci(cov_diff, len(rows), rng))
    out["steps"] = dict(collections.Counter(("abstained" if p is None else ("requested" if p == "A" else "more_robust")) for p in picks))
    # efficacité η et métriques sur les cas où A et W émettent tous deux un réglage APTE (limite primaire)
    both = [i for i in U if w_emit[i] and not a_inept[i] and not w_inept[i]]
    eta = lambda i, which: (metrics_of(rows[i], "A" if which == "A" else picks[i]) or {}).get("eta")
    pairs = [(eta(i, "A"), eta(i, "W")) for i in both if eta(i, "A") is not None and eta(i, "W") is not None]
    if pairs:
        ea, ew = np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs])
        med = lambda ix: float(np.median(ew[ix]) - np.median(ea[ix]))
        out["eta"] = dict(n=len(pairs), median_A=float(np.median(ea)), median_W=float(np.median(ew)), diff=med(np.arange(len(pairs))), diff_ci=boot_ci(med, len(pairs), rng))
    ratios = collections.defaultdict(list)
    for i in both:
        ma, mw = metrics_of(rows[i], "A"), metrics_of(rows[i], picks[i])
        for cond in ("free", "limited"):
            fa, fw = (ma or {}).get(cond, {}), (mw or {}).get(cond, {})
            for key in ("iae", "itae", "settling", "overshoot", "iae_load", "peak_u", "tv_u"):
                if fa.get(key) not in (None, 0) and fw.get(key) is not None:
                    ratios[(cond, key)].append(fw[key] / fa[key])
            if cond == "limited" and fw.get("saturation") is not None and fa.get("saturation") is not None:
                ratios[("limited", "saturation_diff")].append(fw["saturation"] - fa["saturation"])
    out["performance_ratios_W_over_A"] = {f"{c}.{k}": dict(n=len(v), median=float(np.median(v)), p10=float(np.percentile(v, 10)), p90=float(np.percentile(v, 90))) for (c, k), v in ratios.items()}
    # par famille et par SNR (sans moyenne qui masque)
    out["by_population"] = {p: block(2.0, lambda r, p=p: r["info"]["population"] == p) for p in sorted({r["info"]["population"] for r in rows})}
    out["by_snr"] = {str(s): block(2.0, lambda r, s=s: r["snr"] == s) for s in sorted({r["snr"] for r in rows})}
    cov_pop = {}
    for p in sorted({r["info"]["population"] for r in rows}):
        idx = [i for i, r in enumerate(rows) if r["info"]["population"] == p]
        cov_pop[p] = dict(n=len(idx), A=float(np.mean([a_cov[i] for i in idx])), W=float(np.mean([w_cov[i] for i in idx])))
    out["coverage_by_population"] = cov_pop
    out["gate_accepted"] = block(2.0, lambda r: r.get("gate_accepted"))
    out["gate_refused"] = block(2.0, lambda r: not r.get("gate_accepted"))
    out["time"] = dict(wrapper_seconds_median=float(np.median([r["wrapper_seconds"] for r in rows])), wrapper_seconds_max=float(max(r["wrapper_seconds"] for r in rows)))
    # limited actuator, stability under limits (secondary)
    lim_unstable_A = lim_unstable_W = 0
    for i in U:
        for who, which in (("A", "A"), ("W", picks[i])):
            if which is None:
                continue
            ml = (metrics_of(rows[i], which) or {}).get("limited", {})
            if not ml.get("time_stable", False) and not inept(metrics_of(rows[i], which), 2.0):
                if who == "A":
                    lim_unstable_A += 1
                else:
                    lim_unstable_W += 1
    out["limited_actuator_extra_unstable_among_apt"] = dict(A=lim_unstable_A, W=lim_unstable_W)
    return out


def verdict(res):
    """Critères H1-H7 du protocole §5, calculés tels quels."""
    primary = res["primary"]["2.0"]
    h = {}
    n_inept = primary.get("inept_A", 0)
    h["H1"] = dict(evaluable=n_inept >= MIN_INEPT, n_inept_A=n_inept, recovery=primary.get("recovery"), ci=primary.get("recovery_ci"),
                   passed=(n_inept >= MIN_INEPT and primary["recovery_ci"][0] >= 0.5) if n_inept >= MIN_INEPT else None)
    h["H2"] = dict(diff=primary.get("risk_diff"), ci=primary.get("risk_diff_ci"), passed=primary["risk_diff_ci"][1] <= 0.01)
    h["H3"] = dict(risk_all_upper=primary["risk_W_ci"][1], risk_emitted_upper=primary["risk_W_among_emitted_ci"][1], at_1_percent=primary["risk_W_ci"][1] <= 0.01,
                   passed=primary["risk_W_ci"][1] <= 0.05 and primary["risk_W_among_emitted_ci"][1] <= 0.05)
    cov = res["coverage"]
    precision_ok = primary["abstentions"] == 0 or (primary["abstention_precision_ci"][0] is not None and primary["abstention_precision_ci"][0] > primary["base_rate"])
    h["H4"] = dict(coverage_diff=cov["diff"], coverage_diff_ci=cov["diff_ci"], coverage_ok=cov["diff_ci"][0] >= -0.10, abstention_precision=primary.get("abstention_precision"),
                   abstention_precision_ci=primary.get("abstention_precision_ci"), base_rate=primary.get("base_rate"), precision_ok=precision_ok, passed=cov["diff_ci"][0] >= -0.10 and precision_ok)
    eta = res.get("eta")
    h["H5"] = dict(eta=eta, passed=bool(eta and eta["diff_ci"][0] >= -0.10))
    worse = {p: b.get("risk_diff") for p, b in res["by_population"].items() if b.get("n") and b["risk_diff"] > 0.01}
    h["H6"] = dict(families_worse=worse, passed=not worse)
    sens = {}
    for limit in ("1.7", "2.5", "3.0"):
        b = res["primary"][limit]
        n_i = b.get("inept_A", 0)
        sens[limit] = dict(n_inept_A=n_i, recovery_lower=(b["recovery_ci"][0] if n_i >= MIN_INEPT else None), diff_upper=b["risk_diff_ci"][1], risk_upper=b["risk_W_ci"][1],
                           passed=(n_i >= MIN_INEPT and b["recovery_ci"][0] >= 0.5 and b["risk_diff_ci"][1] <= 0.01 and b["risk_W_ci"][1] <= 0.05))
    h["H7"] = dict(per_limit=sens, passed=bool(h["H1"]["passed"] and h["H2"]["passed"] and h["H3"]["passed"] and sum(1 for s in sens.values() if s["passed"]) >= 2))
    flags = [h[k]["passed"] for k in ("H1", "H2", "H3", "H4", "H5", "H6", "H7")]
    h["integrate"] = all(f is True for f in flags)
    h["undetermined"] = any(f is None for f in flags)
    return h


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--calibration", required=True)
    parser.add_argument("--validation")
    parser.add_argument("--out")
    options = parser.parse_args()
    cal_rows, cal_skipped = load(options.calibration)
    m_adm, table, n_cal = calibrate(cal_rows)
    print(f"Calibration : {n_cal} cas identifiés ({cal_skipped}) -> M_adm = {m_adm}")
    for t in table:
        print(f"  M={t['M']}: couverture {t['coverage']:.4f} risque_tous {t['risk_all']:.4f} (CP sup {t['risk_all_cp_upper']:.4f}) inaptes {t['inept']}")
    result = dict(calibration=dict(M_adm=m_adm, table=table, cases=n_cal, skipped=cal_skipped))
    if options.validation:
        rows, skipped = load(options.validation)
        res = analyse(rows, m_adm, "validation")
        res["skipped"] = skipped
        res["verdict"] = verdict(res)
        result["validation"] = res
        print(json.dumps(res["verdict"], indent=1, default=float))
    if options.out:
        Path(options.out).write_text(json.dumps(result, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
