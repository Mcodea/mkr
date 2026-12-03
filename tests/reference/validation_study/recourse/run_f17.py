"""F17 (protocole-integrateurs-faible-SNR-F17.md, figé avant ce code) : instruit les inaptes résiduels des intégrateurs à faible SNR.
Chaîne F1 inchangée (run_families.run_case), politiques adoptées, incertitude de profil de production (MKR_F16_PROFILE=1), I1/I2 x SNR {20, 50} x L {2,3,5,8}, indices 80000-80199.
Diagnostic ajouté à B1 : estimation, erreurs-types équivalentes, vrai gain/retard, appartenance à la boîte (demi-largeur COVERAGE*SE, comme `recommend`).
Retard « vrai » de référence : I1 = theta (retard pur) ; I2 (intégrateur + constante de temps t0) = theta + t0 (retard effectif de la règle de la moitié, Skogestad 2003) ; theta seul est aussi enregistré.
Usage : python run_f17.py --out f17.jsonl (reprise automatique)"""
import argparse
import json
import multiprocessing as mp
import os
import sys
from pathlib import Path

os.environ["MKR_F16_PROFILE"] = "1"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import fopdt  # noqa: E402
import recommend  # noqa: E402
import run_families as rf  # noqa: E402
import validation_gate  # noqa: E402

START, COUNT = 80000, 200
FAMILIES, SNRS, LENGTHS = ("I1", "I2"), (20, 50), (2, 3, 5, 8)
_last = {}
_original_tune = rf.tune


def adopt():
    fopdt.COLORED_NOISE_POLICY = "effective_dof"
    validation_gate.NOISE_AWARE_RESIDUALS = True


def tune(report, family, ts):
    _last.clear()
    if family == "Integrateur":
        errors = (report.get("uncertainty") or {}).get("equivalentStandardErrors") or report.get("standardErrors") or {}
        _last.update(gain=float(report["gain"]), delay=float(report["delayIntervalSeconds"][1]), seGain=float(errors.get("gain", 0.0)), seDelay=float(errors.get("delaySeconds", 0.0)), profile=bool(report.get("uncertainty")))
    return _original_tune(report, family, ts)


rf.tune = tune


def job(args):
    adopt()
    family, length, snr, index = args
    try:
        _last.clear()
        row = rf.run_case(*args)
        plant, info, *_ = rf.build(*args)
        b1 = row.get("B1")
        if b1 and b1.get("selected") == "Integrateur" and _last:
            truth_delay = info["theta"] + (info["t0"] if family == "I2" else 0.0)
            hg, hd = recommend.COVERAGE * _last["seGain"], recommend.COVERAGE * _last["seDelay"]
            b1["diag"] = dict(_last, trueGain=info["gain"], trueDelay=truth_delay, trueTheta=info["theta"], halfGain=hg, halfDelay=hd,
                              gainInBox=abs(_last["gain"] - info["gain"]) <= hg, delayInBox=abs(_last["delay"] - truth_delay) <= hd,
                              delayThetaInBox=abs(_last["delay"] - info["theta"]) <= hd)
        row["policies"] = dict(coloredNoise=fopdt.COLORED_NOISE_POLICY, noiseAwareResiduals=validation_gate.NOISE_AWARE_RESIDUALS)
        return row
    except Exception as error:
        return dict(family=family, length=length, snr=snr, index=index, crash=f"{type(error).__name__}: {error}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--max", type=int, default=0, help="nombre maximal de cas de cette exécution (tranches)")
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
        for n, row in enumerate(pool.imap_unordered(job, todo, chunksize=4), 1):
            handle.write(json.dumps(row, default=float) + "\n")
            handle.flush()
            if n % 200 == 0:
                print(n, flush=True)


if __name__ == "__main__":
    main()
