"""Étude F1 du protocole `protocole-comparaison-familles.md` (figé) : B0 = compare_models (FOPDT/SOPDT) puis réglage ; B1 = orientation -> compare_families -> réglage.
Procédés : P1, P2, P3, P6 (autorégulants), I1, I2 (intégrateurs, définis dans run_classification/run_orientation) ; L in {2,3,5,8} ; SNR in {20,50,200,1000} ; indices 7000-7049.
Vérité : stabilité par simulation temporelle échantillonnée + Ms vrai (le critère de Nyquist de l'étude suppose un procédé stable en boucle ouverte : non utilisé).
Usage : python run_families.py --out families.jsonl"""
import argparse
import json
import os
import math
import multiprocessing as mp
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import legacy_policies  # noqa: E402
legacy_policies.use_historical()          # ces études ont été pré-enregistrées avec les politiques historiques ; W9b adopté après

import family_comparison  # noqa: E402
import model_comparison  # noqa: E402
import recommend  # noqa: E402
import run_orientation as ro  # noqa: E402
import study  # noqa: E402
import trial_orientation  # noqa: E402
import truth  # noqa: E402
import truth2  # noqa: E402
import validation_gate  # noqa: E402
from study import AMPLITUDE  # noqa: E402

FAMILIES = ("P1", "P2", "P3", "P6", "I1", "I2")
INTEGRATING = ("I1", "I2")
LENGTHS = (2, 3, 5, 8)
SNRS = (20, 50, 200, 1000)
START, COUNT = 7000, 50
MV_TOL = 1e-3 * AMPLITUDE


def tune(report, family, ts):
    errors = report.get("standardErrors")
    if family == "Integrateur" and os.environ.get("MKR_F16_PROFILE") == "1" and report.get("uncertainty"):      # F16 : incertitude de profil publiée par le moteur (chemin de production), bras « profil »
        errors = report["uncertainty"]["equivalentStandardErrors"]
    floats = ({k: float(errors.get(k, 0.0)) for k in ("gain", "delaySeconds")} | dict(tauSeconds=0.0) if family == "Integrateur" else {k: float(errors[k]) for k in ("gain", "tauSeconds", "delaySeconds")}) if errors else None        # les trois erreurs-types attendues par le réglage (celle du second pôle, publiée par SOPDT, est ignorée comme dans l'application)
    payload = dict(family=family, gain=float(report["gain"]), tauSeconds=None if family == "Integrateur" else float(report["tauSeconds"]), delaySeconds=float(report["delayIntervalSeconds"][1]),
                   secondTauSeconds=float(report["secondTauSeconds"]) if family == "SOPDT" else None, sampleSeconds=ts, standardErrors=floats, objective="balanced",
                   derivativeFilterRatio=None, processVariationPercent=None, optimise=False)
    if family == "Integrateur" and floats is not None:
        payload["standardErrors"] = dict(gain=floats.get("gain", 0.0), tauSeconds=0, delaySeconds=floats.get("delaySeconds", 0.0))
    try:
        plan = recommend.calculate(payload)
    except (ValueError, KeyError, TypeError):
        return None
    return plan["recommendation"]["controller"] if plan.get("decision") == "recommended" else None


def behaviour(plant, ts, controller, horizon):
    kp, ti = controller["kp"], controller["tiSeconds"]
    if ti is None or not math.isfinite(ti) or ti <= 0 or not math.isfinite(kp):
        return dict(stable=False, ms=None)
    y, u, finite = truth2.simulate(plant, ts, kp, ti, 1.0, 0.0, None, horizon)
    tail = y[int(0.8 * len(y)):]
    stable = bool(finite and np.all(np.isfinite(y)) and abs(tail.mean() - 1.0) < 0.1 and np.max(np.abs(tail)) < 5.0)
    return dict(stable=stable, ms=float(truth.true_ms(plant, ts, kp, ti)))


def build(family, length, snr, index):
    rng = np.random.default_rng([sum(map(ord, family)), length, snr, index, 71])
    plant, info, ts, n_post, _ = ro.draw(family, length, rng)
    n = study.BASELINE_ROWS + n_post
    u = np.zeros(n); u[study.BASELINE_ROWS:] = AMPLITUDE
    sigma = abs(float(plant.simulate(u, ts)[-1])) / snr
    ratio = float(10 ** rng.uniform(math.log10(0.5), math.log10(2)))
    source_t, *_ = study.make_trial(plant, ts, n_post, AMPLITUDE, sigma, rng, day=1)
    source_v, *_ = study.make_trial(plant, ts, n_post, -AMPLITUDE * ratio, sigma, rng, day=2)
    scale = info.get("tau", info.get("t0", 0.0)) if family not in ("I1",) else 10 * info["theta"]
    horizon = max(60 * (scale + info["theta"]), 1.0)
    return plant, info, ts, sigma, source_t, source_v, horizon


def run_case(family, length, snr, index):
    plant, info, ts, sigma, source_t, source_v, horizon = build(family, length, snr, index)
    row = dict(family=family, length=length, snr=snr, index=index, truth="integrating" if family in INTEGRATING else "self_regulating")
    trials = dict(training=source_t, validation=source_v, mvTolerance=MV_TOL, pvTolerance=3 * sigma)
    try:
        criteria = validation_gate.suggest(trials)
    except ValueError as error:
        row["identification_error"] = str(error)
        return row
    limits = dict(maximumRmse=criteria["maximumRmse"], maximumResidualLagOne=criteria["maximumResidualLagOne"])

    def finish(name, selected, report):
        entry = dict(selected=selected, controller=None)
        if selected and report:
            controller = tune(report, selected, ts)
            entry["controller"] = controller
            if controller:
                kp_ti_horizon = max(horizon, 40 * controller["tiSeconds"])
                entry["truth"] = behaviour(plant, ts, controller, kp_ti_horizon)
        row[name] = entry

    # B0 : stratégie actuelle (FOPDT / SOPDT seulement)
    try:
        b0 = model_comparison.compare(dict(trials=trials, **limits))
        report = None
        if b0["selected"]:
            module = __import__("fopdt" if b0["selected"] == "FOPDT" else "sopdt")
            report = module.identify(trials)
        finish("B0", b0["selected"], report)
        row["B0"]["decision"] = b0["decision"]
    except ValueError as error:
        row["B0"] = dict(selected=None, controller=None, error=str(error))
    # B1 : orientation -> comparaison des familles plausibles -> réglage
    try:
        orient = trial_orientation.orient(dict(trial=source_t, mvTolerance=MV_TOL, policy="v2"))
        plausible = orient["families"]["plausible"]
        row["orientation"] = dict(mode=orient["acquisition"]["mode"], category=orient["dynamics"]["category"], reason=orient["dynamics"]["reason"], plausible=plausible)
        if len(plausible) >= 2:
            cmp = family_comparison.compare(dict(trials=trials, families=plausible, **limits))
            finish("B1", cmp["selected"], cmp["report"])
            row["B1"]["decision"] = cmp["decision"]
        else:
            row["B1"] = dict(selected=None, controller=None, abstained=True)
    except ValueError as error:
        row["B1"] = dict(selected=None, controller=None, error=str(error))
    return row


def job(args):
    try:
        return run_case(*args)
    except Exception as error:
        return dict(family=args[0], length=args[1], snr=args[2], index=args[3], crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    options = parser.parse_args()
    out = Path(options.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done.add((r["family"], r["length"], r["snr"], r["index"]))
    todo = [(f, L, s, i) for i in range(START, START + COUNT) for f in FAMILIES for L in LENGTHS for s in SNRS if (f, L, s, i) not in done]
    print(len(todo), "cas", flush=True)
    with mp.Pool(4) as pool, out.open("a", encoding="utf-8") as handle:
        for n, row in enumerate(pool.imap_unordered(job, todo, chunksize=4), 1):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()
            if n % 400 == 0:
                print(n, flush=True)


if __name__ == "__main__":
    main()
