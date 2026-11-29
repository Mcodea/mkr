"""Impact de la correction F-REC-1 (recommend 1.2.1) sur des cas à gain NÉGATIF de la validation de l'étude du wrapper : réglage avant (abs(k), comportement 1.2.0) vs après, comparés sur le procédé vrai.
Usage : python impact_frec1.py validation.jsonl sortie.json [N]"""
import json
import multiprocessing as mp
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import evaluate  # noqa: E402
import recommend  # noqa: E402
import sampled_loop  # noqa: E402
import truth2  # noqa: E402
import validation_gate  # noqa: E402
import study  # noqa: E402

ORIGINAL = sampled_loop.worst_peak_sensitivity


def old_behaviour(gain, taus, delay, h, controller):
    return ORIGINAL(abs(gain), taus, delay, h, controller)         # reproduit le défaut 1.2.0


def one(args):
    population, snr, index = args
    c = evaluate.build_case(population, snr, index)
    payload = dict(training=c["source_t"], validation=c["source_v"], mvTolerance=1e-3 * study.AMPLITUDE, pvTolerance=3 * c["sigma"])
    try:
        criteria = validation_gate.suggest(payload)
        report = validation_gate.assess(dict(family="FOPDT", trials=payload, maximumRmse=criteria["maximumRmse"], maximumResidualLagOne=criteria["maximumResidualLagOne"]))["report"]
    except ValueError:
        return None
    out = dict(population=population, snr=snr, index=index)
    for label, fn in (("old", old_behaviour), ("new", ORIGINAL)):
        recommend.worst_peak_sensitivity = fn
        plan = evaluate.tuning_for(report, c["ts"])
        if plan.get("decision") != "recommended":
            out[label] = None
            continue
        controller = plan["recommendation"]["controller"]
        m = truth2.behaviour(c["plant"], c["ts"], controller, sims=False)
        out[label] = dict(kp=controller["kp"], ti=controller["tiSeconds"], ms=m.get("ms"), nyquist=m.get("nyquist_stable"),
                          sampled=plan["recommendation"]["sampledWorstPeakSensitivity"])
    recommend.worst_peak_sensitivity = ORIGINAL
    return out


if __name__ == "__main__":
    rows = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
    cases = [(r["info"]["population"], r["snr"], r["index"]) for r in rows if r["info"].get("gain", 1) < 0 and "candidates" in r]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 600
    cases = cases[:n]
    with mp.Pool(4) as pool:
        results = [r for r in pool.map(one, cases, chunksize=4) if r]
    Path(sys.argv[2]).write_text(json.dumps(results), encoding="utf-8")
    both = [r for r in results if r["old"] and r["new"]]
    changed = [r for r in both if abs(r["old"]["kp"] - r["new"]["kp"]) > 1e-9 * abs(r["old"]["kp"])]
    inept = lambda m: not (m["nyquist"] is True) or m["ms"] > 2.0
    print("cas", len(results), "comparables", len(both), "réglage modifié", len(changed), "| inaptes avant", sum(inept(r["old"]) for r in both), "après", sum(inept(r["new"]) for r in both),
          "| refus avant/après", sum(r["old"] is None for r in results), sum(r["new"] is None for r in results))
    print("Ms échantillonné annoncé : médiane avant", sorted(r["old"]["sampled"] for r in both)[len(both) // 2], "après", sorted(r["new"]["sampled"] for r in both)[len(both) // 2])
