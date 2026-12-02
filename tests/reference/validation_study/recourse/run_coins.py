"""Étude F14 du protocole `protocole-coins-domaine-incertitude-F14.md` (figé avant ce code) : le pire Ms sur un maillage intérieur dense de la boîte d'incertitude dépasse-t-il celui des coins ?
  python run_coins.py --out f14.jsonl [--workers 4]     (reprise : un cas = une ligne, clé unique)"""
import argparse
import itertools
import json
import multiprocessing as mp
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "engine"))

import recommend  # noqa: E402
from sampled_loop import worst_peak_sensitivity  # noqa: E402
from stability_margins import analyze  # noqa: E402

K, TAU1, TS = 2.0, 40.0, 1.0
RATIOS2 = (0.0, 0.1, 0.3, 0.6)
THETAS = (0.05, 0.1, 0.2, 0.5, 1.0, 2.0)
HALVES = (0.1, 0.2, 0.3, 0.4)
OBJECTIVES = ("robust", "balanced", "performance")
TOLERANCE = 1e-6
LIMITS = recommend.OBJECTIVES


def axes(h, points, offset):
    """Fractions relatives de la demi-largeur : `points` valeurs de -h à h (sommets inclus) ; `offset` : milieux de mailles (aucun sommet)."""
    if offset:
        edges = np.linspace(-h, h, points + 1)
        return (edges[:-1] + edges[1:]) / 2
    return np.linspace(-h, h, points)


def mesh(h, tau2, vary_second, points, offset):
    g = axes(h, points, offset)
    for rg, rt, rd, rq in itertools.product(g, g, g, g if vary_second else (0.0,)):
        t1 = TAU1 * (1 + rt)
        yield (K * (1 + rg), t1, 0.0 if tau2 is None else min(tau2 * (1 + rq), t1), rd)


def worst_of(controller, delay, tau2, plants):
    """(Ms continu max, Ms échantillonné max, paramètres du pire) comme le moteur le mesure (retard effectif + Ts/2 ; deux discrétisations)."""
    best = dict(ms=0.0, sampled=0.0, where=None)
    for gain, t1, t2, rd in plants:
        d = max(delay * (1 + rd), 0.0)
        taus = [t1] if not tau2 else [t1, t2]
        ms = analyze(gain, taus, d + TS / 2, controller["kp"], controller["tiSeconds"], controller["tdSeconds"], controller["filterSeconds"])["peakSensitivity"]
        sampled = worst_peak_sensitivity(gain, taus, d, TS, controller)[0]
        if ms > best["ms"]:
            best["ms"] = float(ms)
        if sampled > best["sampled"]:
            best.update(sampled=float(sampled), where=dict(gain=gain, tau1=t1, tau2=t2 if tau2 else None, delayRelative=rd))
    return best


def run_case(case):
    ratio2, theta_ratio, h, objective, arm = case
    key = f"{ratio2}|{theta_ratio}|{h}|{objective}|{arm}"
    tau2 = ratio2 * TAU1 if ratio2 else None
    delay = theta_ratio * TAU1
    row = dict(key=key, ratio2=ratio2, thetaRatio=theta_ratio, half=h, objective=objective, arm=arm)
    errors = dict(gain=0.0, tauSeconds=0.0, delaySeconds=0.0)
    if arm == "four":
        errors["secondTauSeconds"] = 0.0
    payload = dict(family="SOPDT" if tau2 else "FOPDT", gain=K, tauSeconds=TAU1, delaySeconds=delay, secondTauSeconds=tau2, sampleSeconds=TS,
                   standardErrors=errors, objective=objective, derivativeFilterRatio=None, processVariationPercent=100 * h, optimise=False)
    try:
        plan = recommend.calculate(payload)
    except (ValueError, KeyError, TypeError) as error:
        row.update(outcome="exception", reason=f"{type(error).__name__}:{error}")
        return row
    if plan.get("decision") != "recommended":
        row.update(outcome="refused", reason=",".join(plan.get("reasons") or []))
        return row
    chosen = plan["recommendation"]
    controller = chosen["controller"]
    four = arm == "four"
    row.update(outcome="recommended", limit=LIMITS[objective], controller=controller, engineMs=chosen["worstPeakSensitivity"], engineSampledMs=chosen["sampledWorstPeakSensitivity"])
    corners = [(K * (1 + a), TAU1 * (1 + b), tau2 if not tau2 else min(tau2 * (1 + (q if four else 0.0)), TAU1 * (1 + b)), d)
               for a, b, d, q in itertools.product((-h, h), (-h, h), (-h, h), (-h, h) if four else (0.0,))]
    corners.append((K, TAU1, tau2 or 0.0, 0.0))                                      # le nominal fait partie de l'ensemble jugé par le moteur
    row["corners"] = worst_of(controller, delay, tau2, corners)
    row["interior"] = worst_of(controller, delay, tau2, list(mesh(h, tau2, four, 9, False)))
    row["interiorOffset"] = worst_of(controller, delay, tau2, list(mesh(h, tau2, four, 8, True)))
    return row


def job(case):
    try:
        return run_case(case)
    except Exception as error:      # noqa: BLE001 - un plantage est enregistré, jamais masqué
        return dict(key="|".join(map(str, case)), crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--workers", type=int, default=4)
    options = parser.parse_args()
    out = Path(options.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            try:
                done.add(json.loads(line)["key"])
            except (ValueError, KeyError):
                pass
    cases = [(r, t, h, o, a) for r in RATIOS2 for t in THETAS for h in HALVES for o in OBJECTIVES for a in (("three",) if r == 0 else ("three", "four"))]
    todo = [c for c in cases if "|".join(map(str, c)) not in done]
    print(len(cases), "cas,", len(todo), "restants", flush=True)
    with mp.Pool(options.workers) as pool, out.open("a", encoding="utf-8") as handle:
        for row in pool.imap_unordered(job, todo, chunksize=1):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()


if __name__ == "__main__":
    main()
