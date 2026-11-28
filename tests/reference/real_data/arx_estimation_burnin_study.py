"""Vérification de la correction F-ARX-3 (arx 1.2.0 : transitoire écarté du coût d'estimation de sortie) sur graines NEUVES 4000-4199, contre arx 1.1.0 (BURN_IN_ESTIMATION = False).
Protocole : docs/science/lot4/protocole-critere-arx-automatique.md (addendum 2). Usage : python -I arx_estimation_burnin_study.py ZIP_S03 SORTIE.json"""
import json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[2] / "engine"))
import arx, arx_criteria, arx_criteria_study as st, arx_gate_burnin_study as prev  # noqa: E402

SEEDS = range(4000, 4200)


def true_delay(pop, seed, sigma):
    rng = np.random.default_rng(seed * 7919 + int(sigma * 1000))
    rng.uniform(0.5, 2.0); rng.uniform(); return int(rng.integers(1, 9))


def run_version(flag):
    arx.BURN_IN_ESTIMATION = flag
    table = {}
    for pop in ("P1", "P2", "P3", "P4"):
        for sigma in st.SIGMAS:
            k_auto = k_fixed = right_delay = accepted_n = 0
            for seed in SEEDS:
                ut, yt, uv, yv = st.case(pop, seed, sigma)
                cands = st.candidates(ut, yt, uv, yv)
                ok = st.accepted(cands, 0.10 * float(np.ptp(yv))); k_fixed += ok; k_auto += st.accepted(cands, arx_criteria.maximum_rmse(yt, yv)[0])
                if ok and pop in ("P1", "P2"):
                    accepted_n += 1
                    r = arx.identify(dict(training=st.src(ut, yt), validation=st.src(uv, yv), mvTolerance=1e-3, maximumRmse=0.10 * float(np.ptp(yv)), loop="open"))
                    if r.get("selected") and r["selected"]["nk"] <= true_delay(pop, seed, sigma): right_delay += 1     # nk <= vrai retard : représentable avec nb = 2
            table[f"{pop}|{sigma}"] = dict(n=len(SEEDS), auto=st.cp(k_auto, len(SEEDS)), fixed10=st.cp(k_fixed, len(SEEDS)), accepted_with_delay_not_exceeding_true=right_delay, accepted=accepted_n)
    return table


def main(zip_s03, out):
    result = {}
    for name, flag in (("arx_1.1.0", False), ("arx_1.2.0", True)):
        result[name] = dict(table=run_version(flag), s03=prev.s03(zip_s03, 0.01))
    arx.BURN_IN_ESTIMATION = True
    Path(out).write_text(json.dumps(result, indent=1, sort_keys=True))
    for name, d in result.items():
        print(name, "S03:", [x["decision"] for x in d["s03"]])
        for key, e in d["table"].items(): print("  ", key, "auto %.3f" % e["auto"]["rate"], "fixe10 %.3f" % e["fixed10"]["rate"], "retard<=vrai %d/%d" % (e["accepted_with_delay_not_exceeding_true"], e["accepted"]))


if __name__ == "__main__":
    main(*sys.argv[1:3])
