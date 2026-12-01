"""Étude F4 du protocole `protocole-non-linearite-F4.md` (figé avant ce code) : chaîne par défaut sur le procédé de Hammerstein P5. Indices 19000-19099 ; reprise automatique.
  python run_nonlinear.py --out f4.jsonl"""
import argparse
import dataclasses
import json
import math
import multiprocessing as mp
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import family_comparison  # noqa: E402
import run_factorial as rf  # noqa: E402
import run_factorial3 as r3  # noqa: E402
import run_orientation as ro  # noqa: E402
import trial_orientation  # noqa: E402
import truth  # noqa: E402
import truth3  # noqa: E402
import validation_gate  # noqa: E402
from run_tailrule import ar1  # noqa: E402
from study import AMPLITUDE, BASELINE_ROWS  # noqa: E402

START, COUNT = 19000, 100
LENGTHS, SNRS = (3, 5, 8), (20, 50, 200)
ORDER = family_comparison.ORDER


def build(length, snr, index):
    rng = np.random.default_rng([length, snr, index, 109])
    plant, info, ts, n_post, _ = ro.draw("P5", length, rng)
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


def truth_of(plant, ts, controller, horizon):
    """Inapte si instable (exact) ou Ms > 2,0 sur le procédé LINÉARISÉ au point de l'essai (gain incrémental K (1 + 2 kappa)), ou si la boucle non linéaire n'est pas bornée / revenue."""
    kappa = plant.kappa
    linear = dataclasses.replace(plant, kind="linear", kappa=0.0, gain=plant.gain * (1.0 + 2.0 * kappa))
    behaviour = truth3.full_behaviour(linear, ts, controller)
    row = dict(stable=bool(behaviour["exact_stable"]), ms=behaviour["ms"], controller=controller)
    # boucle non linéaire : échelon de consigne égal à la réponse (sécante) de l'essai d'estimation
    setpoint = plant.gain * (1.0 + kappa) * AMPLITUDE
    ok, _, y = truth.closed_loop(plant, ts, controller["kp"], controller["tiSeconds"], controller["tdSeconds"], controller["filterSeconds"], horizon, setpoint)
    row["nonlinear_loop_ok"] = bool(ok and np.all(np.isfinite(y)) and np.max(np.abs(y)) < 5 * abs(setpoint) and abs(y[-1] - setpoint) <= 0.1 * abs(setpoint))
    row["inept"] = bool((not behaviour["valid"]) or (not row["stable"]) or behaviour["ms"] > 2.0 or not row["nonlinear_loop_ok"])
    return row


def run_case(length, snr, index):
    plant, info, ts, sigma, source_t, source_v, horizon = build(length, snr, index)
    row = dict(length=length, snr=snr, index=index, kappa=plant.kappa)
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
        orient = trial_orientation.orient(dict(trial=source_t, mvTolerance=ro.MV_TOL))
        plausible = orient["families"]["plausible"]
        row["orientation"] = dict(category=orient["dynamics"]["category"], reason=orient["dynamics"]["reason"])
    except ValueError:
        plausible = []
    candidates = [f for f in ORDER if f in plausible]
    causes = {f: validation_gate.reasons(reports[f], criteria, noise) for f in candidates if f in reports}
    accepted = [f for f in candidates if f in causes and not causes[f]]
    row["rejections"] = causes
    selected = None
    if len(accepted) == 1:
        selected = accepted[0]
    elif len(accepted) > 1:
        try:
            selected = family_comparison.compare(dict(trials=trials, families=candidates, **limits))["selected"]
        except ValueError:
            selected = None
    row["selected"] = selected
    if selected is None:
        row["outcome"] = "abstained"
        return row
    controller, reason, quantified = r3.tune(reports[selected], selected, ts)
    if controller is None:
        row.update(outcome="tuning_refused", reason=reason)
        return row
    row.update(outcome="recommended", uncertaintyQuantified=quantified, **truth_of(plant, ts, controller, horizon))
    return row


def job(args):
    try:
        return run_case(*args)
    except Exception as error:
        return dict(length=args[0], snr=args[1], index=args[2], crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    options = parser.parse_args()
    out = Path(options.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line); done.add((r["length"], r["snr"], r["index"]))
            except (ValueError, KeyError):
                pass
    todo = [(L, s, i) for i in range(START, START + COUNT) for L in LENGTHS for s in SNRS if (L, s, i) not in done]
    print(len(todo), "cas restants", flush=True)
    with mp.Pool(4) as pool, out.open("a", encoding="utf-8") as handle:
        for row in pool.imap_unordered(job, todo, chunksize=2):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()


if __name__ == "__main__":
    main()
