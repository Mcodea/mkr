"""Vérité COMPLÈTE d'un régulateur sur le procédé vrai (directive du 2026-11-30 : Kp, Ti, Td et filtre dérivé intégralement évalués ; stabilité EXACTE de la boucle échantillonnée).
Stabilité : valeurs propres de la boucle fermée (`engine/sampled_stability.py`, deux schémas d'intégrale, retard fractionnaire exact, procédés à pôle à l'origine permis) ; Ms vrai :
balayage fréquentiel du PID filtré avec le retard moyen du maintien (truth.true_ms). La simulation temporelle de durée finie n'est plus qu'un contrôle secondaire, jamais la décision.
Procédés non linéaires (Hammerstein P5) : la partie linéaire est évaluée (limite déclarée)."""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import sampled_stability  # noqa: E402
import truth  # noqa: E402


def full_behaviour(plant, ts, controller):
    kp, ti = controller["kp"], controller["tiSeconds"]
    td, tf = controller.get("tdSeconds", 0.0) or 0.0, controller.get("filterSeconds", 0.0) or 0.0
    if ti is None or not math.isfinite(ti) or ti <= 0 or not math.isfinite(kp):
        return dict(valid=False, exact_stable=False, ms=None)
    numerator = [plant.gain * c for c in plant.numerator]            # Plant : fonction de transfert = gain x N(s) / D(s)
    exact = sampled_stability.analyze(numerator, plant.denominator, plant.delay, ts, dict(kp=kp, tiSeconds=ti, tdSeconds=td, filterSeconds=tf))
    ms = float(truth.true_ms(plant, ts, kp, ti, td, tf))
    return dict(valid=True, exact_stable=bool(exact["stable"]), spectral_radius=exact["spectralRadius"], ms=ms, kp=kp, ti=ti, td=td, tf=tf)


def inept(behaviour, limit=2.0):
    """Inapte : non stable (exact) ou Ms vrai > limite. Une mesure invalide est inapte."""
    return (not behaviour.get("valid")) or (not behaviour["exact_stable"]) or behaviour["ms"] > limit
