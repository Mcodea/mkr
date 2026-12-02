"""[F11 partie A, politiques ADOPTÉES] Étude F9b du protocole `protocole-aptitude-estimee-F9b.md` (figé avant ce code, addendum 1) : D0 (chaîne actuelle, banc corrigé) contre E2 (aptitude estimée + variation entre essais). Indices 33000-33099, bras D0 / E2 / E3 ; reprise automatique.
  python run_fitness10.py --out f12.jsonl     (politiques ADOPTÉES du moteur)"""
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
import fitness  # noqa: E402
import recommend  # noqa: E402
import run_declared as rd  # noqa: E402
import run_factorial as rf  # noqa: E402
import run_nonlinear as rnl  # noqa: E402
import run_orientation as ro  # noqa: E402
import trial_orientation  # noqa: E402
import fopdt  # noqa: E402
import validation_gate  # noqa: E402

def adopt_policies():
    """Politiques ADOPTÉES du moteur (W9b), fixées explicitement : l'import de `run_factorial` installe les politiques historiques (erratum-politiques-banc.md)."""
    fopdt.COLORED_NOISE_POLICY = "effective_dof"
    validation_gate.NOISE_AWARE_RESIDUALS = True
    assert fopdt.COLORED_NOISE_POLICY == "effective_dof" and validation_gate.NOISE_AWARE_RESIDUALS is True


adopt_policies()

START, COUNT = 33000, 100
FAMILIES = ("P1", "P2", "P3", "P5", "P6")
SNRS = (20, 50, 200)
ORDER = family_comparison.ORDER


def evaluate(family, plant, ts, controller, horizon):
    return rnl.truth_of(plant, ts, controller, horizon) if family == "P5" else rf.evaluate(plant, ts, controller, horizon)


def tuned(family, plant, truth_family, report, ts, variation, horizon):
    try:
        plan = recommend.calculate(fitness.guided_payload(family, report, ts, variation))
    except (ValueError, KeyError, TypeError) as error:
        return dict(outcome="tuning_refused", reason=f"exception:{type(error).__name__}:{error}")
    if plan.get("decision") != "recommended":
        return dict(outcome="tuning_refused", reason=",".join(plan.get("reasons") or []))
    chosen = plan["recommendation"]
    return dict(outcome="recommended", responseSeconds=chosen["responseSeconds"], uncertaintyQuantified=bool(plan.get("uncertaintyQuantified")),
                **evaluate(truth_family, plant, ts, chosen["controller"], horizon))


def run_case_unchecked(family, snr, index):
    plant, info, ts, sigma, source_t, source_v, horizon = rd.build(family, 5, snr, index)
    row = dict(family=family, snr=snr, index=index, kappa=getattr(plant, "kappa", 0.0))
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
    candidates = [f for f in ORDER if f in plausible and f in reports]
    rejections = {f: validation_gate.reasons(reports[f], criteria, noise) for f in candidates}
    # D0 : chaîne actuelle
    accepted = [f for f in candidates if not rejections[f]]
    selected = None
    if len(accepted) == 1:
        selected = accepted[0]
    elif len(accepted) > 1:
        try:
            selected = family_comparison.compare(dict(trials=trials, families=[f for f in ORDER if f in plausible], **limits))["selected"]
        except ValueError:
            selected = None
    row["D0"] = dict(selected=selected, outcome="abstained") if selected is None else dict(selected=selected, **tuned(selected, plant, family, reports[selected], ts, None, horizon))
    # E2 : aptitude estimée + variation entre essais
    swapped_trials = dict(trials, training=source_v, validation=source_t)
    swapped = {}
    for f in candidates:
        try:
            swapped[f] = family_comparison._fit(f)(swapped_trials)
        except ValueError:
            swapped[f] = {}
    assessments = {f: fitness.assess(f, reports[f], rejections[f], ts, swapped=swapped[f]) for f in candidates}
    chosen = fitness.select(candidates, reports, assessments)
    row["assessments"] = {f: dict(state=a["state"], relativeError=a["relativeError"], estimatedVariation=a["estimatedVariation"], reason=a["reason"]) for f, a in assessments.items()}
    if chosen is None:
        row["E2"] = dict(selected=None, outcome="abstained")
    else:
        variation = assessments[chosen]["estimatedVariation"] if assessments[chosen]["state"] == "fit_for_control" else None
        row["E2"] = dict(selected=chosen, route=assessments[chosen]["state"], estimatedVariation=variation, **tuned(chosen, plant, family, reports[chosen], ts, variation, horizon))
    # E3 : la variation estimée s'applique aussi aux familles compatibles (protocole F12)
    assess3 = {f: fitness.assess(f, reports[f], rejections[f], ts, swapped=swapped[f], estimate_compatible=True) for f in candidates}
    chosen3 = fitness.select(candidates, reports, assess3)
    row["assessments3"] = {f: dict(state=a["state"], estimatedVariation=a["estimatedVariation"], reason=a["reason"]) for f, a in assess3.items()}
    if chosen3 is None:
        row["E3"] = dict(selected=None, outcome="abstained")
    else:
        variation3 = assess3[chosen3]["estimatedVariation"]
        row["E3"] = dict(selected=chosen3, route=assess3[chosen3]["state"], estimatedVariation=variation3, **tuned(chosen3, plant, family, reports[chosen3], ts, variation3, horizon))
    return row


def run_case(*args):
    adopt_policies()
    row = run_case_unchecked(*args)
    row["policies"] = dict(coloredNoise=fopdt.COLORED_NOISE_POLICY, noiseAwareResiduals=validation_gate.NOISE_AWARE_RESIDUALS)
    return row


def job(args):
    try:
        return run_case(*args)
    except Exception as error:
        return dict(family=args[0], snr=args[1], index=args[2], crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    options = parser.parse_args()
    out = Path(options.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line); done.add((r["family"], r["snr"], r["index"]))
            except (ValueError, KeyError):
                pass
    todo = [(f, s, i) for i in range(START, START + COUNT) for f in FAMILIES for s in SNRS if (f, s, i) not in done]
    print(len(todo), "cas restants", flush=True)
    with mp.Pool(4) as pool, out.open("a", encoding="utf-8") as handle:
        for row in pool.imap_unordered(job, todo, chunksize=2):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()


if __name__ == "__main__":
    main()
