"""Classe les échecs d'identification de la validation du wrapper (descriptif, données DÉJÀ produites ; aucune règle du moteur modifiée) :
  fit_baseline : la ligne de base dépasse la tolérance de mesure (3 sigma, choix de l'étude).   fit_response : la réponse n'excède pas 4 x la tolérance.
Pour chaque cas la vérité synthétique permet de savoir si le refus est dû (a) à une excursion de bruit blanc stationnaire (artefact du choix de la tolérance), (b) à une ligne de base
réellement non stationnaire (bruit coloré / dérive : refus justifié), (c) à une réponse insuffisante devant le bruit (qualité des données) ; un défaut numérique serait un code
fit_solver (aucun observé). Usage : python analyze_identification_failures.py validation.jsonl sortie.json"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import evaluate  # noqa: E402
from study import AMPLITUDE, BASELINE_ROWS  # noqa: E402


def grubbs_critical(n, alpha=0.01):
    """Valeur critique bilatérale du test de Grubbs (Grubbs 1969, Technometrics 11:1-21) : max|x - moyenne| / s sous bruit gaussien indépendant, n échantillons."""
    t = stats.t.ppf(1 - alpha / (2 * n), n - 2)
    return (n - 1) / math.sqrt(n) * math.sqrt(t * t / (n - 2 + t * t))


def trial_stats(pv, u):
    base = pv[:BASELINE_ROWS]
    mean, s = float(base.mean()), float(base.std(ddof=1))
    return dict(base_dev=float(np.max(np.abs(base - mean))), s=s, mean=mean, response_peak=float(np.max(np.abs(pv[BASELINE_ROWS:] - mean))))


def main(path, out):
    rows = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines()]
    g = grubbs_critical(BASELINE_ROWS)
    summary = {}
    detail = []
    for r in rows:
        code = r.get("identification_error")
        if not code:
            continue
        c = evaluate.build_case(r["info"]["population"], r["snr"], r["index"])
        sigma, tol = c["sigma"], 3 * c["sigma"]
        t, v = trial_stats(c["pv_t"], c["u_t"]), trial_stats(c["pv_v"], c["u_v"])
        row = dict(population=r["info"]["population"], snr=r["snr"], code=code)
        if code == "fit_baseline":
            exceed = [x["base_dev"] > tol for x in (t, v)]
            # sous la règle de Grubbs (bilatérale 1 % par essai) calculée avec l'écart type de la ligne de base de l'essai lui-même
            grubbs_pass = [x["base_dev"] <= g * x["s"] for x in (t, v)]
            row["exceeds_3sigma_true"] = exceed
            row["would_pass_grubbs_1pct"] = bool(all(grubbs_pass))
            row["class"] = "white_noise_excursion_beyond_3sigma_tolerance" if (r["info"]["population"] != "P4" and all(grubbs_pass)) else \
                ("genuine_non_stationary_baseline_or_coloured_noise" if not all(grubbs_pass) else "coloured_noise_or_drift_but_within_grubbs")
        else:
            k_t, k_v = t["response_peak"] / sigma, v["response_peak"] / sigma
            row["response_peak_over_sigma"] = [k_t, k_v]
            row["class"] = "response_below_4_tolerances" if min(k_t, k_v) <= 12 else "response_above_12_sigma_but_refused"
        detail.append(row)
    classes = {}
    for d in detail:
        key = (d["code"], d["class"])
        classes[key] = classes.get(key, 0) + 1
    # taux attendu de refus fit_baseline sous bruit blanc : 1 - (1 - P(|z| > 3))^(2 N) ~ approximé par simulation exacte de la statistique (écart à la moyenne de l'essai)
    rng = np.random.default_rng(1)
    z = rng.standard_normal((200000, 2, BASELINE_ROWS))
    expected = float(np.mean(np.any(np.max(np.abs(z - z.mean(axis=2, keepdims=True)), axis=2) > 3.0, axis=1)))
    result = dict(total_failures=len(detail), classes={f"{a}|{b}": n for (a, b), n in sorted(classes.items())}, expected_white_noise_fit_baseline_rate_two_trials_3sigma=expected,
                  grubbs_critical_n20_1pct=g, detail=detail)
    Path(out).write_text(json.dumps(result, default=float), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "detail"}, indent=1))
    by = {}
    for d in detail:
        by.setdefault((d["population"], d["class"]), 0)
        by[(d["population"], d["class"])] += 1
    for k, n in sorted(by.items()): print(k, n)


if __name__ == "__main__":
    main(*sys.argv[1:3])
