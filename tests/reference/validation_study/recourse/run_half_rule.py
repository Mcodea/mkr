"""Étude du protocole `protocole-regle-de-la-moitie-IPDT.md` (figé avant ce code) : structures A (règle actuelle), B (toujours PID), C (toujours réduit). Déterministe.
  python run_half_rule.py [sortie.json]"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "engine"))

import legacy_policies  # noqa: E402

legacy_policies.use_historical()
import recommend as rec  # noqa: E402
import recommend_ipdt as ri  # noqa: E402
import sampled_stability as ss  # noqa: E402

THETA, H, K = 1.0, 0.1, 1.0
RATIOS = (0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0)
LIMIT = rec.OBJECTIVES["balanced"]
EFFECTIVE = THETA + H / 2


def controller(structure, tau, tauc):
    pid, _ = ri.simc(K, tau, EFFECTIVE, tauc)                      # règle actuelle : réduction si tau <= retard effectif
    if structure == "A":
        return pid
    reduced, _ = ri.simc(K, min(tau, EFFECTIVE), EFFECTIVE, tauc)  # forme réduite (tau <= retard effectif force la règle de la moitié)
    # C : toujours réduit avec le MÊME tau (inertie absorbée dans le retard) ; B : toujours PID série (tau_D = tau)
    if structure == "C":
        theta = EFFECTIVE + tau / 2
        return dict(structure="PI", kp=1 / (K * (tauc + theta)), tiSeconds=4 * (tauc + theta), tdSeconds=0.0, filterSeconds=0.0)
    kc, ti = 1 / (K * (tauc + EFFECTIVE)), 4 * (tauc + EFFECTIVE)
    ti_ideal = ti + tau
    td = ti * tau / ti_ideal
    return dict(structure="PID", kp=kc * ti_ideal / ti, tiSeconds=ti_ideal, tdSeconds=td, filterSeconds=td / rec.DEFAULT_FILTER_RATIO)


def fastest(structure, tau):
    for multiple in rec.MULTIPLES:
        tauc = multiple * EFFECTIVE
        c = controller(structure, tau, tauc)
        stable, worst = ri._judge(c, [("nominal", K, tau, THETA, None)], H, 3000)
        if stable and worst[0] <= LIMIT:
            perf = rec.closed_loop_performance(K, 1.0, None, EFFECTIVE, c, integrating=True, inertia=tau)
            return dict(multiple=multiple, tauc=tauc, controller=c, ms=worst[0], iaeLoad=perf["loadDisturbanceStep"]["iae"], iaeSetpoint=perf["setpointStep"]["iae"],
                        overshootPercent=perf["setpointStep"]["overshootPercent"], noiseGain=rec.noise_to_control_gain(K, 1.0, None, EFFECTIVE, c, H, integrating=True, inertia=tau))
    return None


def main():
    rows = []
    for ratio in RATIOS:
        tau = ratio * THETA
        row = dict(tauOverTheta=ratio, structures={s: fastest(s, tau) for s in "ABC"})
        a = row["structures"]["A"]
        row["dominatesA"] = [s for s in "BC" if (b := row["structures"][s]) is not None and a is not None and b["iaeLoad"] < a["iaeLoad"] and b["noiseGain"] <= a["noiseGain"]]
        rows.append(row)
    out = dict(rows=rows, aKeptEverywhere=all(not r["dominatesA"] for r in rows))
    text = json.dumps(out, indent=1, ensure_ascii=False, default=float)
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(text, encoding="utf-8")
    for r in rows:
        a = r["structures"]["A"]
        print(r["tauOverTheta"], {s: (None if v is None else (v["controller"]["structure"], round(v["multiple"], 2), round(v["ms"], 2), round(v["iaeLoad"], 2), round(v["noiseGain"], 2))) for s, v in r["structures"].items()}, "dominé par", r["dominatesA"])
    print("A conservée partout :", out["aKeptEverywhere"])


if __name__ == "__main__":
    main()
