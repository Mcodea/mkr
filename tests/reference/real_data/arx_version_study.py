"""Vérification de arx 1.3.2 (production) contre arx 1.1.0 (output_error_fit_seeded) sur graines NEUVES 6000-6199 (addendum 4 / 4b du protocole). Usage : python -I arx_version_study.py ZIP_S03 SORTIE.json"""
import json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[2] / "engine"))
import arx, arx_criteria, arx_criteria_study as st, arx_gate_burnin_study as prev  # noqa: E402

SEEDS = range(6000, 6200)
PRODUCTION = arx.output_error_fit


def run_version(fn):
    arx.output_error_fit = fn
    table = {}
    for pop in ("P1", "P2", "P3", "P4"):
        for sigma in st.SIGMAS:
            k_auto = k_fixed = 0
            for seed in SEEDS:
                ut, yt, uv, yv = st.case(pop, seed, sigma)
                cands = st.candidates(ut, yt, uv, yv)
                k_fixed += st.accepted(cands, 0.10 * float(np.ptp(yv))); k_auto += st.accepted(cands, arx_criteria.maximum_rmse(yt, yv)[0])
            table[f"{pop}|{sigma}"] = dict(n=len(SEEDS), auto=st.cp(k_auto, len(SEEDS)), fixed10=st.cp(k_fixed, len(SEEDS)))
    return table


def main(zip_s03, out):
    result = {}
    for name, fn in (("arx_1.1.0", arx.output_error_fit_seeded), ("arx_production", PRODUCTION)):
        result[name] = dict(version=arx.VERSION if fn is PRODUCTION else "1.1.0", table=run_version(fn), s03=prev.s03(zip_s03, 0.01))
    arx.output_error_fit = PRODUCTION
    Path(out).write_text(json.dumps(result, indent=1, sort_keys=True))
    for name, d in result.items():
        print(name, d["version"], "S03:", [x["decision"] for x in d["s03"]])
        for key, e in d["table"].items(): print("  ", key, "auto %.3f" % e["auto"]["rate"], "fixe10 %.3f" % e["fixed10"]["rate"])


if __name__ == "__main__":
    main(*sys.argv[1:3])
