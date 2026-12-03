"""Étude factorielle F2 du protocole `protocole-etude-factorielle-F2.md` (figé avant ce code) : orientation (O) x extension des familles (E) x comparaison automatique (C), plus les chemins A0 et A1.
  python run_factorial.py --out f2.jsonl    Indices 10000-10059 ; reprise automatique."""
import argparse
import json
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
import truth3  # noqa: E402
import validation_gate  # noqa: E402
from study import AMPLITUDE  # noqa: E402

START, COUNT = 10000, 60
FAMILIES = ("P1", "P2", "P3", "P6", "I1", "I2")
LENGTHS = (3, 5, 8)
SNRS = (20, 50, 200)
ORDER = family_comparison.ORDER
MV_TOL = ro.MV_TOL


def build(family, length, snr, index):
    rng = np.random.default_rng([sum(map(ord, family)), length, snr, index, 101])
    plant, info, ts, n_post, _ = ro.draw(family, length, rng)
    n = study.BASELINE_ROWS + n_post
    u = np.zeros(n); u[study.BASELINE_ROWS:] = AMPLITUDE
    sigma = abs(float(plant.simulate(u, ts)[-1])) / snr
    ratio = float(10 ** rng.uniform(math.log10(0.5), math.log10(2)))
    source_t, *_ = study.make_trial(plant, ts, n_post, AMPLITUDE, sigma, rng, day=1)
    source_v, *_ = study.make_trial(plant, ts, n_post, -AMPLITUDE * ratio, sigma, rng, day=2)
    scale = info.get("tau", info.get("t0", 0.0)) if family != "I1" else 10 * info["theta"]
    horizon = max(60 * (scale + info["theta"]), 1.0)
    return plant, info, ts, sigma, source_t, source_v, horizon


def tune(report, family, ts):
    """Réglage guidé tel que l'application l'appelle (objectif « balanced », retard prudent, erreurs types publiées). Retourne (contrôleur | None, raison)."""
    errors = report.get("standardErrors")
    if family == "Integrateur" and errors:           # l'intégrateur publie (gain, retard) : l'erreur de la constante de temps est nulle par construction (erratum-harnais-integrateur.md)
        floats = dict(gain=float(errors.get("gain", 0.0)), tauSeconds=0, delaySeconds=float(errors.get("delaySeconds", 0.0)))
    else:
        floats = {k: float(errors[k]) for k in ("gain", "tauSeconds", "delaySeconds")} if errors else None        # les trois erreurs-types attendues par le réglage (celle du second pôle, publiée par SOPDT, est ignorée comme dans l'application)
    payload = dict(family=family, gain=float(report["gain"]), tauSeconds=None if family == "Integrateur" else float(report["tauSeconds"]),
                   delaySeconds=float(report["delayIntervalSeconds"][1]), secondTauSeconds=float(report["secondTauSeconds"]) if family == "SOPDT" else None,
                   sampleSeconds=ts, standardErrors=floats, objective="balanced", derivativeFilterRatio=None, processVariationPercent=None, optimise=False)
    try:
        plan = recommend.calculate(payload)
    except (ValueError, KeyError, TypeError) as error:
        return None, f"recommend_error:{error}", False
    if plan.get("decision") != "recommended":
        return None, "refused:" + ",".join(plan.get("reasons") or []), False
    return plan["recommendation"]["controller"], None, bool(plan.get("uncertaintyQuantified"))


def evaluate(plant, ts, controller, horizon):
    behaviour = truth3.full_behaviour(plant, ts, controller)
    row = dict(stable=bool(behaviour["exact_stable"]), ms=behaviour["ms"], inept=bool(truth3.inept(behaviour)), controller=controller)
    if row["stable"]:
        stable, itae, y = truth.closed_loop(plant, ts, controller["kp"], controller["tiSeconds"], controller["tdSeconds"], controller["filterSeconds"], horizon)
        row["iae"] = float(np.sum(np.abs(1.0 - y)) * ts) if stable else None
    return row


def run_case(family, length, snr, index):
    plant, info, ts, sigma, source_t, source_v, horizon = build(family, length, snr, index)
    row = dict(family=family, length=length, snr=snr, index=index, truth="integrating" if family in ro.INTEGRATING else "self_regulating")
    trials = dict(training=source_t, validation=source_v, mvTolerance=MV_TOL, pvTolerance=3 * sigma)
    try:
        criteria = validation_gate.suggest(trials)
    except ValueError as error:
        row["identification_error"] = str(error)
        return row
    limits = dict(maximumRmse=criteria["maximumRmse"], maximumResidualLagOne=criteria["maximumResidualLagOne"])
    reports, rejections = {}, {}
    for name in ORDER:
        try:
            reports[name] = family_comparison._fit(name)(trials)
            rejections[name] = validation_gate.reasons(reports[name], criteria)
        except ValueError as error:
            rejections[name] = ["not_applicable:" + str(error)]

    def conclude(selected):
        entry = dict(selected=selected, controller=None)
        if selected is None:
            entry["outcome"] = "abstained"
            return entry
        controller, reason, quantified = tune(reports[selected], selected, ts)
        if controller is None:
            entry.update(outcome="tuning_refused", reason=reason)
            return entry
        entry.update(outcome="recommended", uncertaintyQuantified=quantified, **evaluate(plant, ts, controller, horizon))
        return entry

    # A0 : chemin actuel FOPDT / SOPDT
    try:
        a0 = model_comparison.compare(dict(trials=trials, **limits))
        row["A0"] = conclude(a0["selected"] if a0["selected"] in reports else None)
    except ValueError as error:
        row["A0"] = dict(selected=None, outcome="error", reason=str(error))
    # A1 : l'utilisateur déclare « intégrateur » (porte de validation puis réglage)
    row["A1"] = conclude("Integrateur" if "Integrateur" in reports and not rejections["Integrateur"] else None)
    # Orientation (une seule fois)
    try:
        orient = trial_orientation.orient(dict(trial=source_t, mvTolerance=MV_TOL, policy="v2"))
        plausible = list(orient["families"]["plausible"])
        row["orientation"] = dict(mode=orient["acquisition"]["mode"], category=orient["dynamics"]["category"], reason=orient["dynamics"]["reason"], plausible=plausible)
    except ValueError as error:
        plausible = []
        row["orientation"] = dict(error=str(error))
    # Chaîne O x E x C
    for o in (0, 1):
        for e in (0, 1):
            for c in (0, 1):
                allowed = ["Integrateur", "FOPDT", "SOPDT"] + (["IntegrateurInertie"] if e else [])
                if o:
                    wanted = set(plausible) | ({"IntegrateurInertie"} if e and "Integrateur" in plausible else set())
                    candidates = [f for f in ORDER if f in wanted and f in allowed]
                else:
                    candidates = [f for f in ORDER if f in allowed]
                key = f"O{o}E{e}C{c}"
                if not candidates:
                    row[key] = dict(selected=None, outcome="abstained", cause="no_plausible_family")
                    continue
                accepted = [f for f in candidates if f in reports and not rejections[f]]
                if c == 0 or len(candidates) == 1:
                    selected = accepted[0] if accepted else None            # première famille acceptée, ordre de nombre de paramètres croissant
                else:
                    try:
                        selected = family_comparison.compare(dict(trials=trials, families=candidates, **limits))["selected"]
                    except ValueError:
                        selected = None
                row[key] = conclude(selected)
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
        for n, row in enumerate(pool.imap_unordered(job, todo, chunksize=2), 1):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()
            if n % 300 == 0:
                print(n, flush=True)


if __name__ == "__main__":
    main()
