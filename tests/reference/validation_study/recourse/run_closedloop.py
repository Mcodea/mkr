"""Étude F6 du protocole `protocole-boucle-fermee-F6.md` (figé avant ce code) : identification en boucle fermée sur simulations riches. Indices 21000-21059 ; reprise automatique.
  python run_closedloop.py --out f6.jsonl"""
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

import closed_loop  # noqa: E402
import recommend  # noqa: E402
import run_factorial as rf  # noqa: E402
import run_orientation as ro  # noqa: E402
from plants import Stepper  # noqa: E402
from study import AMPLITUDE  # noqa: E402

START, COUNT = 21000, 60
FAMILIES = ("P1", "P2", "P3", "P6")
SNRS = (20, 50, 200)
BASE = 10


def schedule(n_post, amplitude):
    """Consigne d'une fenêtre : calme (ligne de base), +A à 15 %, -A à 50 %, retour à 0 à 80 %."""
    sp = np.zeros(BASE + n_post)
    sp[BASE + int(0.15 * n_post):] = amplitude
    sp[BASE + int(0.50 * n_post):] = -amplitude
    sp[BASE + int(0.80 * n_post):] = 0.0
    return sp


def simulate(plant, info, ts, n_post, snr, rng):
    k = plant.gain
    amplitude = k * AMPLITUDE                                             # réponse en consigne de l'ordre de la réponse des essais en boucle ouverte
    sigma = abs(amplitude) / snr
    kp, ti = ro.loop_tuning("P1" if info["population"] != "I1" else "I1", plant, info)
    window = BASE + n_post
    gap = int(math.ceil(3 * (info["tau"] + info["theta"]) / ts))
    sp = np.concatenate((schedule(n_post, amplitude), np.zeros(gap), schedule(n_post, amplitude)))
    n = len(sp)
    load = np.zeros(n)
    for i in range(1, n):
        load[i] = 0.98 * load[i - 1] + rng.normal(0.0, 0.01 * AMPLITUDE)
    stepper = Stepper(plant, ts)
    integral = 0.0
    pv, mv = np.empty(n), np.empty(n)
    for i in range(n):
        y = stepper.output()
        measured = 50.0 + y + rng.normal(0.0, sigma)
        pv[i] = measured
        e = sp[i] - (measured - 50.0)
        integral += kp * ts / ti * e
        mv[i] = kp * e + integral
        stepper.advance(mv[i] + load[i])
        if not math.isfinite(y) or abs(y) > 1e6:
            raise ValueError("loop_diverged")
    start = datetime(2026, 3, 1, tzinfo=timezone.utc)
    lines = ["timestamp,sp,mv,pv"] + [f"{(start + timedelta(seconds=i * ts)).isoformat(timespec='microseconds')},{float(sp[i])!r},{float(mv[i])!r},{float(pv[i])!r}" for i in range(n)]
    source = dict(raw=base64.b64encode("\n".join(lines).encode()).decode(), delimiter=",", timeColumn="timestamp", spColumn="sp", mvColumn="mv", pvColumn="pv")
    return source, window, gap, sigma


def run_case(family, snr, index):
    rng = np.random.default_rng([sum(map(ord, family)), snr, index, 127])
    plant, info, ts, n_post, _ = ro.draw(family, 5, rng)
    row = dict(family=family, snr=snr, index=index, truth=dict(gain=plant.gain, tau=info["tau"], delay=info["theta"]))
    try:
        source, window, gap, sigma = simulate(plant, info, ts, n_post, snr, rng)
    except ValueError as error:
        row["simulation_error"] = str(error)
        return row
    payload = dict(source=source, training=dict(rowStart=0, rowEnd=window - 1), validation=dict(rowStart=window + gap, rowEnd=2 * window + gap - 1),
                   mvLower=-1e6, mvUpper=1e6, spTolerance=1e-9, pvTolerance=3 * sigma)
    try:
        result = closed_loop.identify(payload)
    except ValueError as error:
        row.update(outcome="refused_input", reason=str(error))
        return row
    accepted = bool(result["assessment"]["accepted"])
    row.update(accepted=accepted, reasons=result["assessment"]["reasons"], estimate=dict(gain=result["gain"], tau=result["tauSeconds"], delay=result["delaySeconds"]),
               dispersion=result["standardErrors"], independent=result["independentEstimate"], bootstrap=result["bootstrapSpread"], outcome="accepted" if accepted else "rejected_by_gate")
    if not accepted:
        return row
    horizon = max(60 * (info["tau"] + info["theta"]), 1.0)
    request = dict(family="FOPDT", gain=result["gain"], tauSeconds=result["tauSeconds"], delaySeconds=max(result["delaySeconds"], 1e-6), secondTauSeconds=None, sampleSeconds=ts,
                   standardErrors=dict(gain=result["standardErrors"]["gain"], tauSeconds=result["standardErrors"]["tauSeconds"], delaySeconds=result["standardErrors"]["delaySeconds"]),
                   objective="balanced", derivativeFilterRatio=None, processVariationPercent=None, optimise=False)
    try:
        plan = recommend.calculate(request)
    except (ValueError, KeyError, TypeError) as error:
        row["tuning"] = dict(outcome="error", reason=str(error))
        return row
    if plan.get("decision") != "recommended":
        row["tuning"] = dict(outcome="refused", reason=",".join(plan.get("reasons") or []))
        return row
    row["tuning"] = dict(outcome="recommended", **rf.evaluate(plant, ts, plan["recommendation"]["controller"], horizon))
    return row


def job(args):
    try:
        return run_case(*args)
    except Exception as error:
        return dict(family=args[0], snr=args[1], index=args[2], crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--f7", action="store_true", help="protocole F7 : indices 23000-23149")
    options = parser.parse_args()
    start, count = (23000, 150) if options.f7 else (START, COUNT)
    out = Path(options.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line); done.add((r["family"], r["snr"], r["index"]))
            except (ValueError, KeyError):
                pass
    todo = [(f, s, i) for i in range(start, start + count) for f in FAMILIES for s in SNRS if (f, s, i) not in done]
    print(len(todo), "cas restants", flush=True)
    with mp.Pool(4) as pool, out.open("a", encoding="utf-8") as handle:
        for row in pool.imap_unordered(job, todo, chunksize=2):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()


if __name__ == "__main__":
    main()
