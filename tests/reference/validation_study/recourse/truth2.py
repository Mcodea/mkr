"""Mesures sur le procédé VRAI pour l'étude du wrapper de recours (protocole docs/science/lot4/protocole-echelle-de-recours.md §4). DONNÉES SYNTHÉTIQUES.
Indépendant de engine/ : réutilise uniquement `plants` et `truth` du dossier de l'étude. Sans effet sur les fichiers existants."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import truth  # noqa: E402
from plants import Stepper  # noqa: E402

FINE = 10                       # sous-pas du maintien d'ordre zéro (résolution du retard ts/10)
LIMIT_FACTOR = 2.0              # limites d'actionneur : |u| <= 2 |u_inf|, u_inf = consigne / gain statique
LOAD_FRACTION = 0.5             # perturbation de charge à l'entrée = 0,5 |u_inf|
SETTLING_BAND = 0.02
GRID_KC = np.geomspace(0.02, 20.0, 40)          # |K| kp
GRID_TI = np.geomspace(0.05, 4.0, 30)           # Ti / tau_echelle
W_POINTS = 1500


def time_scale(plant):
    return abs(plant.denominator[0] / max(plant.denominator[-1], 1e-12)) ** (1 / max(len(plant.denominator) - 1, 1)) if len(plant.denominator) > 2 else abs(plant.denominator[0])


def simulate(plant, ts, kp, ti, setpoint, load, limit=None, horizon=None):
    """Boucle PI échantillonnée (intégrale arrière, comme truth.closed_loop) sur le procédé vrai. Entrée du procédé = u + load.
    limit : |u| <= limit avec anti-emballement par recalcul de l'intégrale. Retourne y, u (tableaux)."""
    scale = abs(plant.denominator[0]) if len(plant.denominator) == 2 else time_scale(plant)
    horizon = horizon or max(60 * (scale + plant.delay), 15 * ti)
    n = int(max(200, min(horizon / ts, 60000)))
    stepper = Stepper(plant, ts, fine=FINE)
    integral = 0.0
    y = np.empty(n)
    u_log = np.empty(n)
    for k in range(n):
        measurement = stepper.output()
        y[k] = measurement
        error = setpoint - measurement
        if not math.isfinite(error) or abs(error) > 1e6:
            return y[:k + 1], u_log[:k + 1], False
        integral += kp * ts / ti * error
        raw = kp * error + integral
        u = raw if limit is None else min(max(raw, -limit), limit)
        if limit is not None and u != raw:
            integral += u - raw
        u_log[k] = u
        stepper.advance(u + load)
    return y, u_log, True


def metrics(plant, ts, kp, ti, limited):
    """Mesures d'un réglage PI sur le procédé vrai : consigne (IAE, ITAE, établissement 2 %, dépassement, effort), perturbation de charge (IAE), saturation."""
    gain = plant.gain
    u_inf = 1.0 / abs(gain)
    limit = LIMIT_FACTOR * u_inf if limited else None
    out = {}
    y, u, finite = simulate(plant, ts, kp, ti, 1.0, 0.0, limit)
    t = np.arange(len(y)) * ts
    tail = y[int(0.8 * len(y)):]
    stable = bool(finite and np.all(np.isfinite(y)) and abs(tail.mean() - 1.0) < 0.1 and np.max(np.abs(tail)) < 5.0)
    out["finite"] = bool(finite)
    out["time_stable"] = stable
    if stable:
        e = np.abs(1.0 - y)
        outside = np.nonzero(e > SETTLING_BAND)[0]
        out.update(iae=float(np.sum(e) * ts), itae=float(np.sum(t * e) * ts), settling=float(t[outside[-1]] if len(outside) else 0.0),
                   settled_in_horizon=bool(len(outside) == 0 or outside[-1] < len(y) - 1), overshoot=float(max(0.0, np.max(y) - 1.0)),
                   peak_u=float(np.max(np.abs(u)) / u_inf), tv_u=float(np.sum(np.abs(np.diff(u))) / u_inf),
                   saturation=float(np.mean(np.abs(u) >= (limit or math.inf) - 1e-12)) if limited else None)
        yl, ul, finite_l = simulate(plant, ts, kp, ti, 0.0, LOAD_FRACTION * u_inf, limit)
        if finite_l and np.all(np.isfinite(yl)):
            out["iae_load"] = float(np.sum(np.abs(yl)) * ts)
    return out


def behaviour(plant, ts, controller, sims=True):
    """Stabilité par les DEUX méthodes (simulation échantillonnée, critère de Nyquist), Ms vrai, et mesures (condition sans limite puis à actionneur limité)."""
    kp, ti = controller["kp"], controller["tiSeconds"]
    row = dict(kp=kp, ti=ti)
    if ti is None or not math.isfinite(ti) or ti <= 0 or not math.isfinite(kp):
        return dict(row, valid=False)
    nyq, zeros = truth.nyquist_stable(plant, ts, kp, ti)
    ms = truth.true_ms(plant, ts, kp, ti)
    row.update(valid=True, nyquist_stable=nyq, ms=float(ms), ki=abs(plant.gain * kp / ti))
    if sims:
        row["free"] = metrics(plant, ts, kp, ti, False)
        row["limited"] = metrics(plant, ts, kp, ti, True)
        row["time_stable"] = row["free"]["time_stable"]
    return row


def frontier(plant, ts):
    """Matrices Ms vrai, gain intégral |K kp/ti| et MASQUE DE STABILITÉ sur une grille normalisée (Kc = |K| kp, Ti/échelle) : sert à η = ki / ki_max(Ms) sur des boucles STABLES
    (Grimholt & Skogestad 2012/2018 ; Åström & Hägglund 2006 : ki mesure le rejet de perturbation de charge). Ms n'est pas une preuve de stabilité (une boucle instable de grand gain peut
    avoir un Ms faible) : le masque exige que le gain de boucle soit < 1 à chaque traversée de phase -180° (critère de Nyquist, procédé stable en boucle ouverte, PI), validé contre
    truth.nyquist_stable par test."""
    scale = abs(plant.denominator[0]) if len(plant.denominator) == 2 else time_scale(plant)
    kc, ti = np.meshgrid(GRID_KC, GRID_TI * (scale + plant.delay), indexing="ij")
    sign = 1.0 if plant.gain > 0 else -1.0
    kp = sign * kc / abs(plant.gain)
    w = np.logspace(-4, math.log10(math.pi / ts), W_POINTS)
    s = 1j * w
    g = plant.frequency_response(w) * np.exp(-1j * w * ts / 2)
    c = kp[..., None] * (1 + 1 / (ti[..., None] * s[None, None, :]))
    loop = c * g[None, None, :]
    ms = np.max(np.abs(1 / (1 + loop)), axis=-1)
    phase = np.unwrap(np.angle(loop), axis=-1)
    magnitude = np.abs(loop)
    cycle = np.floor((phase + math.pi) / (2 * math.pi))           # change d'entier = traversée d'une phase -180° (mod 360°)
    crossing = np.zeros(loop.shape, dtype=bool)
    crossing[..., 1:] = cycle[..., 1:] != cycle[..., :-1]
    worst_gain = np.max(np.where(crossing, magnitude, 0.0), axis=-1)
    stable = worst_gain < 0.999
    return ms, kc / ti, stable


def efficiency(ms_matrix, ki_matrix, stable_matrix, ki_x, ms_x):
    """η = ki_x / max(ki_x, ki_max) dans ]0, 1], ki_max = plus grand gain intégral de la grille STABLE au Ms <= ms_x. None si Ms indéfini."""
    if ms_x is None or not math.isfinite(ms_x) or ki_x <= 0:
        return None
    feasible = ki_matrix[(ms_matrix <= ms_x) & stable_matrix]
    best = max(ki_x, float(feasible.max())) if feasible.size else ki_x
    return float(ki_x / best)
