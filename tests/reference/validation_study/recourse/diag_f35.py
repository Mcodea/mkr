"""Diagnostic individuel des cas inaptes de F35 (protocole d'instruction F36, descriptif, aucune décision). Reconstitue chaque cas avec la chaîne de production de run_f19 (mêmes graines)
et expose : vérité du procédé, modèle retenu, incertitude estimée (boîte), couverture de la boîte, réglage par objectif, comportement sur le procédé VRAI et sur le modèle/la boîte.
Usage : python diag_f35.py <f35a|f35b> <clés.json> <sortie.json>"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
import run_f24  # noqa: E402,F401
import run_f19 as f  # noqa: E402
import run_f31_common  # noqa: E402
import fitness  # noqa: E402
import recommend  # noqa: E402
import family_comparison  # noqa: E402
import trial_orientation  # noqa: E402
import validation_gate  # noqa: E402
import run_orientation as ro  # noqa: E402
import run_factorial as rf  # noqa: E402

NOISE = {"f35a": "white", "f35b": "ar09"}


def true_frequency(plant, w):
    return plant.frequency_response(w)


def model_frequency(family, report, w, delay):
    s = 1j * np.asarray(w)
    g = report["gain"]
    if family == "FOPDT":
        return g / (report["tauSeconds"] * s + 1) * np.exp(-delay * s)
    return g / ((report["tauSeconds"] * s + 1) * (report["secondTauSeconds"] * s + 1)) * np.exp(-delay * s)


def case(campaign, family, length, snr, index):
    f.adopt()
    run_f31_common.install("marriott_pope"); f.adopt()
    plant, info, ts, sigma, source_t, source_v, horizon = f.bench.build(family, length, snr, NOISE[campaign], index)
    trials = dict(training=source_t, validation=source_v, mvTolerance=ro.MV_TOL, pvTolerance=3 * sigma)
    criteria = validation_gate.suggest(trials)
    limits = dict(maximumRmse=criteria["maximumRmse"], maximumResidualLagOne=criteria["maximumResidualLagOne"])
    reports, rejections = {}, {}
    for name in f.ORDER:
        try:
            reports[name] = family_comparison._fit(name)(trials)
            rejections[name] = validation_gate.reasons(reports[name], criteria)
        except ValueError as error:
            rejections[name] = ["not_applicable:" + str(error)]
    plausible = trial_orientation.orient(dict(trial=source_t, mvTolerance=ro.MV_TOL))["families"]["plausible"]
    candidates = [x for x in f.ORDER if x in plausible]
    selected = candidates[0] if len(candidates) == 1 else family_comparison.compare(dict(trials=trials, families=candidates, **limits))["selected"]
    report = reports[selected]
    swapped = family_comparison._fit(selected)(dict(trials, training=source_v, validation=source_t))
    epsilon = fitness.relative_error(report)
    between = fitness.inter_trial_variation(report, swapped)
    noise = validation_gate.noise_profile(trials)
    out = dict(campaign=campaign, key=[family, length, snr, index], selected=selected, ts=ts, sigma=sigma,
               truth={k: (float(v) if isinstance(v, (int, float, np.floating)) else v) for k, v in info.items()},
               plantDelay=plant.delay, plantGain=plant.gain,
               trialSamples=dict(post=int(round(length * (info["tau"] + info["theta"]) / ts)), tsOverTheta=ts / info["theta"], tauOverTheta=info["tau"] / info["theta"]),
               noiseProfile=noise, rejections={k: v for k, v in rejections.items()})
    out["identified"] = {k: report.get(k) for k in ("gain", "tauSeconds", "secondTauSeconds", "delayIntervalSeconds", "standardErrors")}
    out["identifiedSwapped"] = {k: swapped.get(k) for k in ("gain", "tauSeconds", "secondTauSeconds", "delayIntervalSeconds")}
    out["variation"] = dict(epsilon=epsilon, between=between, estimated=max(epsilon, between or 0.0, fitness.MINIMUM_VARIATION))
    # erreur du modèle identifié par rapport au procédé vrai, en fréquence, sur la bande utile (jusqu'à 3 / (tau_eff)) : erreur relative maximale |G_true / G_model - 1|
    delay = report["delayIntervalSeconds"][1]
    w = np.logspace(math.log10(0.05 / info["tau"]), math.log10(3.0 / max(info["theta"], 0.1 * info["tau"] / 10)), 400)
    ratio = np.abs(true_frequency(plant, w) / model_frequency(selected, report, w, delay) - 1.0)
    out["frequencyRelativeError"] = dict(maxOverBand=float(ratio.max()), atCrossoverBand=float(ratio[(w > 0.2 / (info["tau"] + info["theta"])) & (w < 1.5 / (info["theta"] + 0.1 * info["tau"]))].max()))
    out["objectives"] = {}
    for objective in recommend.OBJECTIVES:
        assessment = fitness.assess(selected, report, [], ts, objective=objective, swapped=swapped, estimate_compatible=True)
        entry = dict(state=assessment["state"], estimatedVariation=assessment.get("estimatedVariation"))
        payload = fitness.guided_payload(selected, report, ts, assessment.get("estimatedVariation"), objective)
        plan = recommend.calculate(payload)
        if plan.get("decision") == "recommended":
            chosen = plan["recommendation"]
            entry.update(controller=chosen["controller"], responseSeconds=chosen["responseSeconds"], limit=plan.get("peakSensitivityLimit"),
                         designWorstMs=chosen.get("worstPeakSensitivity"), sampledWorstMs=chosen.get("sampledWorstPeakSensitivity"), worstCase=chosen.get("worstCase"),
                         notes=plan.get("notes"), **{k: v for k, v in rf.evaluate(plant, ts, chosen["controller"], horizon).items() if k in ("stable", "ms", "inept")})
            nominal = chosen.get("nominalMargins") or {}
            entry["nominalMs"] = nominal.get("peakSensitivity")
        out["objectives"][objective] = entry
    return out


if __name__ == "__main__":
    campaign, keys_path, out_path = sys.argv[1:4]
    keys = json.loads(Path(keys_path).read_text(encoding="utf-8"))
    results = []
    for key in keys:
        try:
            results.append(case(campaign, *key))
        except Exception as error:      # un cas non reconstituable est consigné, jamais ignoré
            results.append(dict(campaign=campaign, key=key, error=f"{type(error).__name__}: {error}"))
    Path(out_path).write_text(json.dumps(results, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print(len(results), "cas")
