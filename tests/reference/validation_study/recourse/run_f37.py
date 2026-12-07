"""F37 (protocole-reserve-performance-F37.md) : recalcul exact des bancs F36ca/F36cb en ajoutant, pour chaque recommandation, les grandeurs du moteur
(worstPeakSensitivity, Ms nominal, réserve). Aucune chaîne, graine ni critère modifiés. Usage : run_f37.py ca|cb [options de run_f19.main]."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

bench = sys.argv.pop(1)
assert bench in ("ca", "cb")

import run_f24  # noqa: E402,F401
import run_f19 as f  # noqa: E402
import run_f31_common  # noqa: E402
import run_f36b_common as common  # noqa: E402
import recommend  # noqa: E402
import run_f36b_common as C  # noqa: E402,F811

common.install("white" if bench == "ca" else "ar09", 100000 if bench == "ca" else 101000, 444)
run_f31_common.install("marriott_pope")

_original = C.run_arm


def run_arm(payload, plant, ts, horizon, cache):
    entry = _original(payload, plant, ts, horizon, cache)
    if entry.get("outcome") == "recommended" and "engine" not in entry:
        plan = recommend.calculate(payload)
        chosen = plan["recommendation"]
        nominal = (chosen.get("nominalMargins") or {}).get("peakSensitivity")
        entry = dict(entry, engine=dict(limit=plan["maximumPeakSensitivity"], worstPS=chosen.get("worstPeakSensitivity"), nominalPS=nominal,
                                        sampledPS=chosen.get("sampledWorstPeakSensitivity"), worstCase=chosen.get("worstCase")))
    cache[__import__("json").dumps(payload, sort_keys=True, default=float)] = entry
    return entry


C.run_arm = run_arm

if __name__ == "__main__":
    f.main()
