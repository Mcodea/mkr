"""F20 (protocole-integrateurs-structure-F20.md, figé avant ce code) : bras D0 (production, comme P1 de F19), D1 (jugement sur l'ensemble de modèles : boîte de l'intégrateur ET sommets de la boîte IPDT de profil à 99 %)
et D2 (refus si l'ajustement IPDT porte `short_horizon`). Cellules de F19, indices 83000-83199, politiques adoptées enregistrées. Reprise JSONL.
Usage : python run_f20.py --out f20.jsonl [--max N]"""
import argparse
import json
import multiprocessing as mp
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import run_f19 as base  # noqa: E402  (politiques adoptées par adopt() dans chaque processus)
import fopdt  # noqa: E402
import family_comparison  # noqa: E402
import ipdt  # noqa: E402
import recommend as rec  # noqa: E402
import recommend_ipdt as ri  # noqa: E402
import run_factorial as rf  # noqa: E402
import run_orientation as ro  # noqa: E402
import trial_orientation  # noqa: E402
import validation_gate  # noqa: E402

START, COUNT = 83000, 200
FAMILIES, SNRS, LENGTHS = ("I1", "I2"), (20, 50), (2, 3, 5, 8)
LIMIT = rec.OBJECTIVES["balanced"]


def d1(d0, reports, ts, plant, horizon, source_t, sigma):
    """Jugement sur l'ensemble de modèles. `d0` : entrée D0 (recommandée, Integrateur)."""
    entry = dict(selected="Integrateur")
    int_report, ipdt_report = reports["Integrateur"], reports.get("IntegrateurInertie")
    if ipdt_report is None:
        entry.update(outcome="refused", reason="structure_unavailable")
        return entry
    step = fopdt.read_step(source_t, ro.MV_TOL, 3 * sigma)
    lag = ipdt_report["training"]["residualLagOne"]
    region = ipdt.profile_region(step, 0.99, fopdt.autocorrelation_inflation(lag)) if lag is not None else None
    if region is None:
        entry.update(outcome="refused", reason="profile_unavailable")
        return entry
    variation = d0.get("estimatedVariation")
    v = 0.0 if variation is None else float(variation)
    percent = None if variation is None else 100.0 * variation
    k_hat, tau_hat, theta_hat = float(ipdt_report["gain"]), float(ipdt_report["tauSeconds"]), float(ipdt_report["delayIntervalSeconds"][1])
    gain_half = max(rec.COVERAGE * region["gainStandardError"] / abs(k_hat), v) if k_hat else None
    if not gain_half or gain_half >= 1:
        entry.update(outcome="refused", reason="parameter_uncertainty_excludes_the_model")
        return entry
    tau_low, tau_high = region["tauIntervalSeconds"][0] * (1 - v), region["tauIntervalSeconds"][1] * (1 + v)
    theta_low, theta_high = max(region["delayIntervalSeconds"][0] - v * theta_hat, 0.0), region["delayIntervalSeconds"][1] + v * theta_hat
    plants_ipdt = [("nominal", k_hat, tau_hat, theta_hat, None)] + [(f"g{g},t{t},d{d}", k_hat * (1 + g * gain_half), (tau_high if t > 0 else tau_low), (theta_high if d > 0 else theta_low), None)
                                                                    for g in (-1, 1) for t in (-1, 1) for d in (-1, 1)]
    slope, delay = float(int_report["gain"]), float(int_report["delayIntervalSeconds"][1])
    errors = (int_report.get("uncertainty") or {}).get("equivalentStandardErrors") or {}
    fraction = 0.0 if percent is None else percent / 100.0
    hs, hd = max(rec.COVERAGE * errors.get("gain", 0.0), fraction * abs(slope)), max(rec.COVERAGE * errors.get("delaySeconds", 0.0), fraction * delay)
    effective = delay + ts / 2
    int_plants = [(slope, delay)] + [(slope + g * hs, max(delay + d * hd, 0.0)) for g in (-1, 1) for d in (-1, 1)]
    start = next((i for i, m in enumerate(rec.MULTIPLES) if abs(m * effective - d0["responseSeconds"]) <= 1e-9 * max(1.0, abs(d0["responseSeconds"]))), 0)
    for index in range(start, len(rec.MULTIPLES)):
        tauc = rec.MULTIPLES[index] * effective
        controller = dict(structure="PI", kp=1 / (slope * (tauc + effective)), tiSeconds=4 * (tauc + effective), tdSeconds=0.0, filterSeconds=0.0)
        ok_int = True
        for k, d in int_plants:
            gm, pm, peak = rec.loop_margins(k, d + ts / 2, controller["kp"], controller["tiSeconds"])
            if not (pm is not None and pm > 0 and (gm is None or gm > 1) and peak <= LIMIT):
                ok_int = False
                break
        if not ok_int:
            continue
        stable, worst = ri._judge(controller, plants_ipdt, ts, 1200)
        if stable and worst[0] <= LIMIT:
            stable, worst = ri._judge(controller, plants_ipdt, ts, 4000)
            if stable and worst[0] <= LIMIT:
                entry.update(outcome="recommended", responseSeconds=tauc, multiple=rec.MULTIPLES[index], shifted=index - start, worstIpdtPeak=worst[0], tauInterval=region["tauIntervalSeconds"],
                             **rf.evaluate(plant, ts, controller, horizon))
                return entry
    entry.update(outcome="refused", reason="no_tuning_meets_the_objective_on_the_uncertainty_set", tauInterval=region["tauIntervalSeconds"])
    return entry


def run_case(family, length, snr, index):
    plant, info, ts, sigma, source_t, source_v, horizon = base.bench.build(family, length, snr, "white", index)
    row = dict(family=family, length=length, snr=snr, index=index)
    trials = dict(training=source_t, validation=source_v, mvTolerance=ro.MV_TOL, pvTolerance=3 * sigma)
    try:
        criteria = validation_gate.suggest(trials)
    except ValueError as error:
        row["identification_error"] = str(error)
        return row
    limits = dict(maximumRmse=criteria["maximumRmse"], maximumResidualLagOne=criteria["maximumResidualLagOne"])
    reports, rejections = {}, {}
    for name in base.ORDER:
        try:
            reports[name] = family_comparison._fit(name)(trials)
            rejections[name] = validation_gate.reasons(reports[name], criteria)
        except ValueError as error:
            rejections[name] = ["not_applicable:" + str(error)]
    try:
        plausible = trial_orientation.orient(dict(trial=source_t, mvTolerance=ro.MV_TOL))["families"]["plausible"]
    except ValueError as error:
        row["orientation_error"] = str(error)
        return row
    candidates = [f for f in base.ORDER if f in plausible]
    selected = None
    if len(candidates) == 1:
        selected = candidates[0] if candidates[0] in reports and not rejections[candidates[0]] else None
    elif candidates:
        try:
            selected = family_comparison.compare(dict(trials=trials, families=candidates, **limits))["selected"]
        except ValueError:
            selected = None
    row["selected"] = selected
    if selected is None:
        row["D0"] = row["D1"] = row["D2"] = dict(selected=None, outcome="abstained")
        return row
    swapped_trials = dict(trials, training=source_v, validation=source_t)
    try:
        swapped = family_comparison._fit(selected)(swapped_trials)
    except ValueError:
        swapped = {}
    d0 = base.p1(selected, reports[selected], swapped, ts, plant, horizon)
    row["D0"] = d0
    if selected == "Integrateur" and d0.get("outcome") == "recommended":
        ipdt_report = reports.get("IntegrateurInertie")
        row["shortHorizon"] = None if ipdt_report is None else "short_horizon" in ipdt_report["warnings"]
        row["D1"] = d1(d0, reports, ts, plant, horizon, source_t, sigma)
        row["D2"] = dict(selected="Integrateur", outcome="refused", reason="ramp_not_established") if row["shortHorizon"] else d0
    else:
        row["D1"] = row["D2"] = d0
    return row


def job(args):
    base.adopt()
    try:
        row = run_case(*args)
    except Exception as error:
        return dict(family=args[0], length=args[1], snr=args[2], index=args[3], crash=f"{type(error).__name__}: {error}")
    row["policies"] = dict(coloredNoise=fopdt.COLORED_NOISE_POLICY, noiseAwareResiduals=validation_gate.NOISE_AWARE_RESIDUALS)
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--max", type=int, default=0)
    options = parser.parse_args()
    out = Path(options.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if "crash" not in r:
                done.add((r["family"], r["length"], r["snr"], r["index"]))
    todo = [(f, L, s, i) for i in range(START, START + COUNT) for f in FAMILIES for s in SNRS for L in LENGTHS if (f, L, s, i) not in done]
    if options.max:
        todo = todo[:options.max]
    print(len(todo), "cas", flush=True)
    with mp.Pool(4) as pool, out.open("a", encoding="utf-8") as handle:
        for n, row in enumerate(pool.imap_unordered(job, todo, chunksize=2), 1):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()
            if n % 200 == 0:
                print(n, flush=True)


if __name__ == "__main__":
    main()
