"""Expériences E1 (dynamique v1 contre v2) et E2 (mode d'acquisition) du protocole `protocole-orientation-identification.md` (figé, avec l'addendum 1).
  python run_orientation.py --exp E1 --out e1.jsonl     python run_orientation.py --exp E2 --out e2.jsonl
Générateurs : ceux de run_classification.py (autorégulants P1, P2, P3, P6 ; intégrateurs I1, I2) + P1L (retard = 2 tau). Indices 6000-6099."""
import argparse
import base64
import json
import math
import multiprocessing as mp
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import plants  # noqa: E402
import response_class  # noqa: E402
import run_classification as rc  # noqa: E402
import study  # noqa: E402
import trial_orientation  # noqa: E402
from plants import Stepper  # noqa: E402
from study import AMPLITUDE, BASELINE_ROWS  # noqa: E402

SELF = ("P1", "P2", "P3", "P6", "P1L")
INTEGRATING = ("I1", "I2")
LENGTHS = (2, 3, 5, 8)
SNRS = (2, 5, 10, 20, 50, 200, 1000)
START, COUNT = 6000, 100
MV_TOL = 1e-3 * AMPLITUDE


def draw(family, length, rng):
    """Procédé et durée ; renvoie (plant, info, ts, n_post, asymptote | None)."""
    if family == "P1L":
        plant, info = study.draw_plant("P1", rng)
        plant = plants.fopdt(info["gain"], info["tau"], 2 * info["tau"])
        info["theta"] = 2 * info["tau"]
        ts = max(round(info["tau"] / 50, 3), 0.04)
        return plant, info, ts, max(int(math.ceil(length * (info["tau"] + info["theta"]) / ts)), 40), info["gain"] * AMPLITUDE
    if family in ("P1", "P2", "P3", "P5", "P6"):
        plant, info = study.draw_plant(family, rng)
        ts = max(round(info["tau"] / 50, 3), 0.04)
        return plant, info, ts, max(int(math.ceil(length * (info["tau"] + info["theta"]) / ts)), 40), info["gain"] * AMPLITUDE
    t0 = 10 ** rng.uniform(math.log10(2), math.log10(200))
    theta = t0 * 10 ** rng.uniform(math.log10(0.05), math.log10(2))
    k = float(rng.choice([-1.0, 1.0])) / (AMPLITUDE * 10 * theta)
    plant = plants.Plant(k, (1.0,), (1.0, 0.0) if family == "I1" else (t0, 1.0, 0.0), theta)
    ts = max(round(theta / 5, 3), 0.04)
    return plant, dict(population=family, theta=theta, t0=t0, gain=k), ts, max(int(math.ceil(length * 11 * theta / ts)), 40), None


def csv_source(t_start, ts, u, pv, manual=None):
    start = datetime(2026, 4, 1, tzinfo=timezone.utc) + timedelta(days=t_start)
    header = "timestamp,mv,pv" + (",MANUAL" if manual is not None else "")
    lines = [header] + [f"{(start + timedelta(seconds=i * ts)).isoformat(timespec='microseconds')},{float(u[i])!r},{float(pv[i])!r}" + (f",{manual}" if manual is not None else "") for i in range(len(u))]
    return dict(raw=base64.b64encode("\n".join(lines).encode()).decode(), delimiter=",", timeColumn="timestamp", mvColumn="mv", pvColumn="pv")


def e1_case(family, length, snr, index):
    rng = np.random.default_rng([sum(map(ord, family)), length, snr, index, 61])
    plant, info, ts, n_post, asymptote = draw(family, length, rng)
    n = BASELINE_ROWS + n_post
    u = np.zeros(n); u[BASELINE_ROWS:] = AMPLITUDE
    clean = plant.simulate(u, ts)
    sigma = abs(float(clean[-1])) / snr
    pv = 50.0 + clean + sigma * rng.standard_normal(n)
    source = csv_source(0, ts, u, pv)
    v1 = response_class.classify(dict(trial=source, mvTolerance=MV_TOL))
    v2 = trial_orientation.orient(dict(trial=source, mvTolerance=MV_TOL, policy="v2"))
    truth = "integrating" if family in INTEGRATING else "self_regulating"
    settled = None if asymptote is None else bool(abs(float(clean[-1]) - asymptote) <= 0.05 * abs(asymptote))
    return dict(exp="E1", family=family, length=length, snr=snr, index=index, truth=truth, settled=settled, v1=v1["category"], v1_reason=v1["reason"], v2=v2["dynamics"]["category"],
                v2_reason=v2["dynamics"]["reason"], mode=v2["acquisition"]["mode"], proof=v2["acquisition"]["proof"], plausible=v2["families"]["plausible"])


def loop_tuning(family, plant, info):
    """PI de boucle fermée, volontairement prudent (moitié du gain SIMC) : l'étude de détection du mode n'évalue pas la qualité du réglage, seulement l'allure de la commande."""
    theta, k = plant.delay, plant.gain
    if family in INTEGRATING:
        tauc = max(theta, 1e-3)
        return 0.5 / (k * (tauc + theta)), 4 * (tauc + theta)
    tau = info.get("tau", plant.denominator[0])
    tauc = max(2 * theta, 0.1 * tau)
    return 0.5 * tau / (k * (tauc + theta)), min(tau, 4 * (tauc + theta))


def e2_case(family, variant, index):
    """variant : open | open_manual | closed | closed_auto | closed_saturated."""
    rng = np.random.default_rng([sum(map(ord, family)) + sum(map(ord, variant)), index, 62])
    plant, info, ts, n_post, asymptote = draw(family, 5, rng)
    n = BASELINE_ROWS + n_post
    k = plant.gain
    final = abs(k) * AMPLITUDE if family not in INTEGRATING else abs(k) * AMPLITUDE * (n_post * ts)
    sigma = abs(final) / 50
    u = np.zeros(n)
    if variant.startswith("open"):
        u[BASELINE_ROWS:] = AMPLITUDE
        clean = plant.simulate(u, ts)
        pv = 50.0 + clean + sigma * rng.standard_normal(n)
    else:
        kp, ti = loop_tuning(family, plant, info)
        setpoint = k * AMPLITUDE if family not in INTEGRATING else abs(k) * AMPLITUDE * 10 * plant.delay
        limit = None
        if variant == "closed_saturated":
            if family in INTEGRATING:
                return dict(exp="E2", family=family, variant=variant, index=index, skipped="integrator_has_no_steady_command")
            limit = 0.5 * abs(setpoint / k)
        stepper = Stepper(plant, ts)
        integral, pv = 0.0, np.empty(n)
        for j in range(n):
            y = stepper.output()
            pv[j] = 50.0 + y + sigma * rng.standard_normal()
            e = (setpoint if j >= BASELINE_ROWS else 0.0) - y
            integral += kp * ts / ti * e
            raw = kp * e + integral
            u[j] = raw if limit is None else min(max(raw, -limit), limit)
            if limit is not None and u[j] != raw:
                integral += u[j] - raw
            stepper.advance(u[j])
            if not math.isfinite(y) or abs(y) > 1e6:
                return dict(exp="E2", family=family, variant=variant, index=index, skipped="loop_diverged")
    manual = {"open_manual": 1, "closed_auto": 0}.get(variant)
    out = trial_orientation.orient(dict(trial=csv_source(0, ts, u, pv, manual), mvTolerance=MV_TOL, policy="v2"))
    return dict(exp="E2", family=family, variant=variant, index=index, mode=out["acquisition"]["mode"], proof=out["acquisition"]["proof"], evidence=out["acquisition"]["evidence"])


def job(args):
    try:
        return e1_case(*args[1:]) if args[0] == "E1" else e2_case(*args[1:])
    except Exception as error:
        return dict(exp=args[0], key=list(map(str, args[1:])), crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp", choices=("E1", "E2"), required=True)
    parser.add_argument("--out", required=True)
    options = parser.parse_args()
    if options.exp == "E1":
        todo = [("E1", f, L, s, i) for f in SELF + INTEGRATING for L in LENGTHS for s in SNRS for i in range(START, START + COUNT)]
    else:
        todo = [("E2", f, v, i) for f in SELF[:4] + INTEGRATING for v in ("open", "open_manual", "closed", "closed_auto", "closed_saturated") for i in range(START, START + COUNT)]
    print(len(todo), "cas", flush=True)
    with mp.Pool(4) as pool, open(options.out, "w", encoding="utf-8") as handle:
        for n, row in enumerate(pool.imap_unordered(job, todo, chunksize=8), 1):
            handle.write(json.dumps(row, default=float) + "\n")
            if n % 2000 == 0:
                print(n, flush=True)


if __name__ == "__main__":
    main()
