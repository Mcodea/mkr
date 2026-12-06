"""F36a (suite, exploratoire) : décomposition de chaque cas inapte de F35 — erreur d'estimation / erreur structurelle / couverture de la boîte d'incertitude / sommets.
Pour chaque cas et chaque objectif : réglage du modèle identifié (M) ; réglage d'un modèle de référence M0 (même famille, ajusté sur les données sans bruit du même procédé et du même plan d'essai) avec la MÊME boîte ;
variation minimale v* qui rend le réglage de M admissible sur le procédé vrai ; couverture de la boîte à la bande de coupure de la boucle ; Ms maximal sur la boîte densément échantillonnée (intérieur compris).
Usage : python diag_f36a2.py <cles.json> <sortie.json>   (clés : [campagne, famille, L, SNR, indice])"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
import cf_f36a as cf  # noqa: E402
import run_f19 as f  # noqa: E402
import fitness  # noqa: E402
import recommend  # noqa: E402
import family_comparison  # noqa: E402
import validation_gate  # noqa: E402
import trial_orientation  # noqa: E402
import run_orientation as ro  # noqa: E402
import truth3  # noqa: E402
import sampled_stability  # noqa: E402,F401


def model_g(family, params, w):
    s = 1j * np.asarray(w)
    g = params["gain"] / (params["tau"] * s + 1.0)
    if family == "SOPDT":
        g = g / (params["tau2"] * s + 1.0)
    return g * np.exp(-params["delay"] * s)


def controller_response(c, w):
    s = 1j * np.asarray(w)
    kp, ti, td, tf = c["kp"], c["tiSeconds"], c.get("tdSeconds") or 0.0, c.get("filterSeconds") or 0.0
    return kp * (1.0 + 1.0 / (ti * s) + (td * s) / (tf * s + 1.0 if tf else 1.0))


def inept_for(plant, ts, controller):
    behaviour = truth3.full_behaviour(plant, ts, controller)
    return bool(truth3.inept(behaviour)), bool(behaviour["exact_stable"]), behaviour["ms"]


def tune(family, report, ts, variation, objective, errors_from=None):
    payload = fitness.guided_payload(family, report, ts, variation, objective)
    plan = recommend.calculate(payload)
    if plan.get("decision") != "recommended":
        return None, plan
    return plan["recommendation"], plan


def case(campaign, family, length, snr, index):
    f.adopt()
    plant, info, ts, sigma, source_t, source_v, horizon = f.bench.build(family, length, snr, cf.NOISE[campaign], index)
    trials = dict(training=source_t, validation=source_v, mvTolerance=ro.MV_TOL, pvTolerance=3 * sigma)
    criteria = validation_gate.suggest(trials)
    limits = dict(maximumRmse=criteria["maximumRmse"], maximumResidualLagOne=criteria["maximumResidualLagOne"])
    reports = {}
    for name in f.ORDER:
        try:
            reports[name] = family_comparison._fit(name)(trials)
        except ValueError:
            pass
    plausible = trial_orientation.orient(dict(trial=source_t, mvTolerance=ro.MV_TOL))["families"]["plausible"]
    candidates = [x for x in f.ORDER if x in plausible]
    selected = candidates[0] if len(candidates) == 1 else family_comparison.compare(dict(trials=trials, families=candidates, **limits))["selected"]
    report = reports[selected]
    swapped = family_comparison._fit(selected)(dict(trials, training=source_v, validation=source_t))
    # modèle de référence M0 : mêmes essais, bruit négligeable (SNR 5 000), même famille
    rng = np.random.default_rng([index, length, snr, 99, 3602])
    clean, _ = cf.trials_for(plant, info, ts, sigma, length, "V3", rng)
    report0 = family_comparison._fit(selected)(clean)
    out = dict(campaign=campaign, key=[family, length, snr, index], selected=selected, truth=info["population"],
               params=dict(M=dict(gain=report["gain"], tau=report["tauSeconds"], tau2=report.get("secondTauSeconds"), delayUpper=report["delayIntervalSeconds"][1], delayLower=report["delayIntervalSeconds"][0]),
                           M0=dict(gain=report0["gain"], tau=report0["tauSeconds"], tau2=report0.get("secondTauSeconds"), delayUpper=report0["delayIntervalSeconds"][1], delayLower=report0["delayIntervalSeconds"][0])),
               objectives={})
    for objective in recommend.OBJECTIVES:
        assessment = fitness.assess(selected, report, [], ts, objective=objective, swapped=swapped, estimate_compatible=True)
        variation = assessment.get("estimatedVariation")
        entry = dict(estimatedVariation=variation)
        out["objectives"][objective] = entry
        chosen, plan = tune(selected, report, ts, variation, objective)
        if chosen is None:
            entry["outcome"] = "refused"
            continue
        controller = chosen["controller"]
        inept, stable, ms = inept_for(plant, ts, controller)
        entry.update(outcome="recommended", inept=inept, stable=stable, ms=ms, limit=plan.get("peakSensitivityLimit"))
        # M0 avec la MÊME boîte (variation et erreurs-types de M) : erreur structurelle seule
        payload0 = fitness.guided_payload(selected, report0, ts, variation, objective)
        payload0["standardErrors"] = fitness.guided_payload(selected, report, ts, variation, objective)["standardErrors"]
        plan0 = recommend.calculate(payload0)
        if plan0.get("decision") == "recommended":
            i0, s0, m0 = inept_for(plant, ts, plan0["recommendation"]["controller"])
            entry["M0_sameBox"] = dict(inept=i0, stable=s0, ms=m0)
        else:
            entry["M0_sameBox"] = dict(outcome="refused")
        # variation minimale v* (par pas de 5 points puis affinée) rendant le réglage de M admissible sur le procédé vrai
        found = None
        for v in [x / 100.0 for x in range(int(round(100 * (variation or 0.05))), 51, 2)]:
            c2, _ = tune(selected, report, ts, max(v, 0.001), objective)
            if c2 is None:
                found = dict(vStar=None, reason="refused_beyond")
                break
            i2, s2, m2 = inept_for(plant, ts, c2["controller"])
            if not i2:
                found = dict(vStar=v, ms=m2)
                break
        entry["minimalVariation"] = found or dict(vStar=None, reason="not_found_up_to_0.5")
        # couverture de la boîte à la bande de coupure de la boucle : |G_vrai/G_M - 1| contre l'enveloppe des sommets de la boîte
        w = np.logspace(math.log10(0.02 / (info["tau"] + info["theta"])), math.log10(20.0 / (info["theta"] + 0.05 * info["tau"])), 600)
        gm = model_g(selected, dict(gain=report["gain"], tau=report["tauSeconds"], tau2=report.get("secondTauSeconds"), delay=report["delayIntervalSeconds"][1]), w)
        payload = fitness.guided_payload(selected, report, ts, variation, objective)
        plants, _q = recommend._corners(payload["gain"], payload["tauSeconds"], payload["delaySeconds"], payload["secondTauSeconds"], payload["standardErrors"], payload["processVariationPercent"])
        envelope = np.zeros_like(w)
        for name, k, t1, d, t2 in plants:
            gc = model_g(selected, dict(gain=k, tau=t1, tau2=t2, delay=d), w)
            envelope = np.maximum(envelope, np.abs(gc / gm - 1.0))
        true = np.abs(plant.frequency_response(w) / gm - 1.0)
        loop = np.abs(controller_response(controller, w) * gm)
        band = (loop > 0.3) & (loop < 3.0)                              # voisinage de la coupure (|L| autour de 1)
        entry["coverage"] = dict(
            worstRatioInCutoffBand=float(np.max(true[band] / np.maximum(envelope[band], 1e-6))) if band.any() else None,
            trueErrorMaxInBand=float(true[band].max()) if band.any() else None, boxEnvelopeMaxInBand=float(envelope[band].max()) if band.any() else None)
        # Ms maximal de la boîte densément échantillonnée (sommets + intérieur) évalué comme la conception : écart sommets / intérieur
        rng2 = np.random.default_rng(7)
        hg, ht, hd = recommend._half_widths(payload["gain"], payload["tauSeconds"], payload["delaySeconds"], payload["standardErrors"], payload["processVariationPercent"], payload["secondTauSeconds"])[:3]
        worst_vertex, worst_interior = 0.0, 0.0
        vertices = [p for p in plants]
        interior = []
        for _ in range(120):
            u = rng2.uniform(-1, 1, 3)
            interior.append(("i", payload["gain"] + u[0] * hg, max(payload["tauSeconds"] + u[1] * ht, 1e-6), max(payload["delaySeconds"] + u[2] * hd, 0.0), payload["secondTauSeconds"]))
        rows_v, wv = recommend._evaluate(controller, vertices, ts / 2)
        rows_i, wi = recommend._evaluate(controller, interior, ts / 2)
        entry["boxMs"] = dict(vertices=wv[1]["peakSensitivity"], interior=wi[1]["peakSensitivity"])
    return out


if __name__ == "__main__":
    keys = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    results = []
    for key in keys:
        try:
            results.append(case(*key))
        except Exception as error:
            results.append(dict(key=key, error=f"{type(error).__name__}: {error}"))
    Path(sys.argv[2]).write_text(json.dumps(results, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print(len(results), "cas")
