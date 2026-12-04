"""F26 (protocole-abstentions-bruit-colore-F26.md + addendum 1, figés avant ce code) : origine des abstentions de la porte en bruit coloré.
Chaque cas (famille, L, SNR, indice) est simulé en bruit BLANC et en AR(1) 0,9 sur la MÊME plante et les mêmes essais de base (seul le bruit change) ; chaîne de production de run_f19 inchangée ;
les motifs de rejet sont lus dans family_comparison.compare(...)["candidates"] (profil de bruit automatique). Infrastructure : contrat de run_f19 (--shard, --max-seconds, --workers, --keys, --list-keys).
Usage : python run_f26.py --out f26.jsonl"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402

import run_f19 as f  # noqa: E402

f.START, f.COUNT = 88000, 50
f.SNRS = (20, 50, 200)
NOISES = (("white", 0.0), ("ar09", 0.9))
bench, ro = f.bench, f.ro


def build26(family, length, snr, phi, index):
    """Plante et essais indépendants du bruit : la graine de la plante ne contient pas phi ; le bruit a sa propre graine."""
    rng = np.random.default_rng([sum(map(ord, family)), length, snr, index, 104])
    plant, info, ts, n_post, _ = ro.draw(family, length, rng)
    n = bench.BASELINE_ROWS + n_post
    probe = np.zeros(n); probe[bench.BASELINE_ROWS:] = bench.AMPLITUDE
    sigma = abs(float(plant.simulate(probe, ts)[-1])) / snr
    ratio = float(10 ** rng.uniform(math.log10(0.5), math.log10(2)))
    noise_rng = np.random.default_rng([sum(map(ord, family)), length, snr, index, 105])
    sources = []
    for day, amplitude in ((1, bench.AMPLITUDE), (2, -bench.AMPLITUDE * ratio)):
        u = np.zeros(n); u[bench.BASELINE_ROWS:] = amplitude
        pv = 50.0 + plant.simulate(u, ts) + bench.ar1(n, phi, sigma, noise_rng)
        sources.append(ro.csv_source(day, ts, u, pv))
    scale = info.get("tau", info.get("t0", 0.0)) if family != "I1" else 10 * info["theta"]
    return plant, info, ts, sigma, sources[0], sources[1], max(60 * (scale + info["theta"]), 1.0)


def one(family, length, snr, phi, index):
    plant, info, ts, sigma, source_t, source_v, horizon = build26(family, length, snr, phi, index)
    out = {}
    trials = dict(training=source_t, validation=source_v, mvTolerance=ro.MV_TOL, pvTolerance=3 * sigma)
    try:
        criteria = f.validation_gate.suggest(trials)
    except ValueError as error:
        return dict(identification_error=str(error))
    limits = dict(maximumRmse=criteria["maximumRmse"], maximumResidualLagOne=criteria["maximumResidualLagOne"])
    try:
        plausible = f.trial_orientation.orient(dict(trial=source_t, mvTolerance=ro.MV_TOL))["families"]["plausible"]
    except ValueError as error:
        return dict(orientation_error=str(error))
    candidates = [c for c in f.ORDER if c in plausible]
    out["candidates"] = candidates
    noise = f.validation_gate.automatic_noise(trials)
    out["noiseProfile"] = noise
    detail, selected = {}, None
    if len(candidates) == 1:
        name = candidates[0]
        try:
            report = f.family_comparison._fit(name)(trials)
            reasons = f.validation_gate.reasons(report, criteria, noise)
            detail[name] = dict(rejectionReasons=reasons, validationRmse=report["validation"]["rmse"], validationResidualLagOne=report["validation"]["residualLagOne"], samples=report["validation"]["samples"])
            selected = name if not reasons else None
        except ValueError as error:
            detail[name] = dict(rejectionReasons=["not_applicable:" + str(error)])
    elif candidates:
        try:
            comparison = f.family_comparison.compare(dict(trials=trials, families=candidates, **limits))
            selected = comparison["selected"]
            detail = {k: {x: v.get(x) for x in ("rejectionReasons", "validationRmse", "validationResidualLagOne", "samples")} for k, v in comparison["candidates"].items()}
        except ValueError as error:
            detail = dict(error=str(error))
    out["gate"] = detail
    out["criteria"] = limits
    out["selected"] = selected
    if selected is None:
        out["P0"] = dict(selected=None, outcome="abstained")
        return out
    report = f.family_comparison._fit(selected)(trials)
    controller, reason, quantified = bench.tune(report, selected, ts)
    if controller is None:
        out["P0"] = dict(selected=selected, outcome="tuning_refused", reason=reason)
    else:
        out["P0"] = dict(selected=selected, outcome="recommended", uncertaintyQuantified=quantified, **f.rf.evaluate(plant, ts, controller, horizon))
    swapped_trials = dict(trials, training=source_v, validation=source_t)
    try:
        swapped = f.family_comparison._fit(selected)(swapped_trials)
    except ValueError:
        swapped = {}
    out["P1"] = f.p1(selected, report, swapped, ts, plant, horizon)
    return out


def run_case(family, length, snr, index):
    row = dict(family=family, length=length, snr=snr, index=index)
    for name, phi in NOISES:
        row[name] = one(family, length, snr, phi, index)
    return row


f.run_case = run_case

if __name__ == "__main__":
    f.main()
