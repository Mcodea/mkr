"""Étude F5 du protocole `protocole-tolerance-declaree-F5.md` (figé avant ce code) : D0 / D10 / D20 / D30 sur P1 (contrôle) et P5. Indices 20000-20099 ; reprise automatique.
  python run_declared.py --out f5.jsonl"""
import argparse
import json
import math
import multiprocessing as mp
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import family_comparison  # noqa: E402
import recommend  # noqa: E402
import run_factorial as rf  # noqa: E402
import run_nonlinear as rnl  # noqa: E402
import run_orientation as ro  # noqa: E402
import trial_orientation  # noqa: E402
import validation_gate  # noqa: E402
from run_tailrule import ar1  # noqa: E402
from study import AMPLITUDE, BASELINE_ROWS  # noqa: E402

START, COUNT = 20000, 100
FAMILIES = ("P1", "P5")
LENGTHS, SNRS = (3, 5, 8), (20, 50, 200)
ARMS = (("D0", None), ("D10", 0.10), ("D20", 0.20), ("D30", 0.30))
ORDER = family_comparison.ORDER


def build(family, length, snr, index):
    rng = np.random.default_rng([sum(map(ord, family)), length, snr, index, 113])
    plant, info, ts, n_post, _ = ro.draw(family, length, rng)
    n = BASELINE_ROWS + n_post
    probe = np.zeros(n); probe[BASELINE_ROWS:] = AMPLITUDE
    sigma = abs(float(plant.simulate(probe, ts)[-1])) / snr
    ratio = float(10 ** rng.uniform(math.log10(0.5), math.log10(2)))
    sources = []
    for day, amplitude in ((1, AMPLITUDE), (2, -AMPLITUDE * ratio)):
        u = np.zeros(n); u[BASELINE_ROWS:] = amplitude
        pv = 50.0 + plant.simulate(u, ts) + ar1(n, 0.0, sigma, rng)
        sources.append(ro.csv_source(day, ts, u, pv))
    return plant, info, ts, sigma, sources[0], sources[1], max(60 * (info["tau"] + info["theta"]), 1.0)


def tune(report, family, ts, variation):
    """Réglage guidé tel que l'application l'appelle, avec la variation déclarée (en %) quand il y en a une."""
    errors = report.get("standardErrors")
    if family == "Integrateur" and report.get("uncertainty"):
        errors = report["uncertainty"]["equivalentStandardErrors"]
    if family == "Integrateur" and errors:           # l'intégrateur publie (gain, retard) : l'erreur de la constante de temps est nulle par construction (erratum-harnais-integrateur.md)
        floats = dict(gain=float(errors.get("gain", 0.0)), tauSeconds=0, delaySeconds=float(errors.get("delaySeconds", 0.0)))
    else:
        floats = {k: float(errors[k]) for k in ("gain", "tauSeconds", "delaySeconds")} if errors else None        # les trois erreurs-types attendues par le réglage (celle du second pôle, publiée par SOPDT, est ignorée comme dans l'application)
    payload = dict(family=family, gain=float(report["gain"]), tauSeconds=None if family == "Integrateur" else float(report["tauSeconds"]),
                   delaySeconds=float(report["delayIntervalSeconds"][1]), secondTauSeconds=float(report["secondTauSeconds"]) if family == "SOPDT" else None,
                   sampleSeconds=ts, standardErrors=floats, objective="balanced", derivativeFilterRatio=None,
                   processVariationPercent=None if variation is None else 100.0 * variation, optimise=False)
    try:
        plan = recommend.calculate(payload)
    except (ValueError, KeyError, TypeError) as error:
        return None, f"recommend_error:{error}", False
    if plan.get("decision") != "recommended":
        return None, "refused:" + ",".join(plan.get("reasons") or []), False
    return plan["recommendation"]["controller"], None, bool(plan.get("uncertaintyQuantified"))


def run_case(family, length, snr, index):
    plant, info, ts, sigma, source_t, source_v, horizon = build(family, length, snr, index)
    row = dict(family=family, length=length, snr=snr, index=index, kappa=getattr(plant, "kappa", 0.0))
    trials = dict(training=source_t, validation=source_v, mvTolerance=ro.MV_TOL, pvTolerance=3 * sigma)
    try:
        criteria = validation_gate.suggest(trials)
        noise = validation_gate.automatic_noise(trials)
    except ValueError as error:
        row["identification_error"] = str(error)
        return row
    limits = dict(maximumRmse=criteria["maximumRmse"], maximumResidualLagOne=criteria["maximumResidualLagOne"])
    reports = {}
    for name in ORDER:
        try:
            reports[name] = family_comparison._fit(name)(trials)
        except ValueError:
            pass
    try:
        plausible = trial_orientation.orient(dict(trial=source_t, mvTolerance=ro.MV_TOL))["families"]["plausible"]
    except ValueError:
        plausible = []
    candidates = [f for f in ORDER if f in plausible]
    for arm, variation in ARMS:
        causes = {f: validation_gate.reasons(reports[f], criteria, noise, variation) for f in candidates if f in reports}
        accepted = [f for f in candidates if f in causes and not causes[f]]
        selected = None
        if len(accepted) == 1:
            selected = accepted[0]
        elif len(accepted) > 1:
            payload = dict(trials=trials, families=candidates, **limits)
            if variation is not None:
                payload["variation"] = variation
            try:
                selected = family_comparison.compare(payload)["selected"]
            except ValueError:
                selected = None
        entry = dict(selected=selected)
        if selected is None:
            entry["outcome"] = "abstained"
        else:
            controller, reason, quantified = tune(reports[selected], selected, ts, variation)
            if controller is None:
                entry.update(outcome="tuning_refused", reason=reason)
            elif family == "P5":
                entry.update(outcome="recommended", uncertaintyQuantified=quantified, **rnl.truth_of(plant, ts, controller, horizon))
            else:
                entry.update(outcome="recommended", uncertaintyQuantified=quantified, **rf.evaluate(plant, ts, controller, horizon))
        row[arm] = entry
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
            try:
                r = json.loads(line); done.add((r["family"], r["length"], r["snr"], r["index"]))
            except (ValueError, KeyError):
                pass
    todo = [(f, L, s, i) for i in range(START, START + COUNT) for f in FAMILIES for L in LENGTHS for s in SNRS if (f, L, s, i) not in done]
    print(len(todo), "cas restants", flush=True)
    with mp.Pool(4) as pool, out.open("a", encoding="utf-8") as handle:
        for row in pool.imap_unordered(job, todo, chunksize=2):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()


if __name__ == "__main__":
    main()
