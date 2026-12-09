"""F40 (protocole-donnees-reelles-F40.md). Usage : evaluate_daisy_f40.py FICHIER.dat COL_MV COL_PV. Lecture seule, aucun seuil saisi."""
import base64, csv, hashlib, json, sys
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "engine"))
from mkr_engine import respond
import fopdt

FAMILIES = ["Integrateur", "FOPDT", "IntegrateurInertie", "SOPDT"]
path = Path(sys.argv[1]); cmv = int(sys.argv[2]); cpv = int(sys.argv[3]); raw = path.read_bytes()
data = [[float(x) for x in ln.split()] for ln in raw.decode().splitlines() if ln.strip()]
origin = datetime(2000, 1, 1, tzinfo=timezone.utc)
out = StringIO(); w = csv.writer(out); w.writerow(["timestamp", "MV", "PV"])
for r in data:
    w.writerow([(origin + timedelta(seconds=r[0])).isoformat(), repr(r[cmv]), repr(r[cpv])])
src = dict(raw=base64.b64encode(out.getvalue().encode()).decode(), delimiter=",", timeColumn="timestamp", mvColumn="MV", pvColumn="PV")
mv = [r[cmv] for r in data]
changes = [i for i in range(1, len(mv)) if abs(mv[i] - mv[i - 1]) > 0.01]
print(json.dumps(dict(file=path.name, sha256=hashlib.sha256(raw).hexdigest(), rows=len(data), mvCol=cmv, pvCol=cpv, mvChanges=len(changes))))

def call(op, payload):
    reply = respond(json.dumps(dict(version=1, requestId="f40", operation=op, payload=payload)).encode())
    return reply.get("result"), reply.get("error")

MV_TOL = 0.01
end = (changes[1] - 1) if len(changes) > 1 else len(data) - 1
try:
    tol = fopdt.suggest_pv_tolerance(dict(src, rowStart=0, rowEnd=end), MV_TOL)
except ValueError as e:
    print(json.dumps(dict(step="suggest_pv_tolerance", refusal=e.args[0]))); sys.exit(0)
print(json.dumps(dict(step="pvTolerance", value=tol["tolerance"], baselineSamples=tol["baselineSamples"], baselineStd=tol["baselineStd"], responseSufficient=tol["responseSufficient"])))
found, error = call("find_steps", dict(source=src, mvTolerance=MV_TOL, pvTolerance=tol["tolerance"]))
if error:
    print(json.dumps(dict(step="find_steps", error=error))); sys.exit(0)
print(json.dumps(dict(step="find_steps", candidates=[{k: c[k] for k in ("id", "stepRow", "amplitude", "rowStart", "rowEnd", "settled", "warnings") if k in c} for c in found["candidates"]],
                       rejected=[{k: r[k] for k in ("stepRow", "reason")} for r in found["rejected"]], pairs=len(found["pairs"]))))
for n, pair in enumerate(found["pairs"]):
    windows = [pair["firstWindow"], pair["secondWindow"]]
    record = dict(step="pair", index=n, firstId=pair["firstId"], secondId=pair["secondId"], windows=windows, opposite=pair.get("oppositeDirection"), notes=pair.get("notes"))
    trials = dict(training=dict(src, **windows[0]), validation=dict(src, **windows[1]), mvTolerance=MV_TOL, pvTolerance=tol["tolerance"])
    crit, error = call("suggest_criteria", trials)
    if error:
        record["decision"] = dict(suggest_criteria=error); print(json.dumps(record)); continue
    comp, error = call("compare_families", dict(trials=trials, families=FAMILIES, maximumRmse=crit["maximumRmse"], maximumResidualLagOne=crit["maximumResidualLagOne"]))
    if error:
        record["decision"] = dict(compare_families=error)
    else:
        record["criteria"] = dict(maximumRmse=crit["maximumRmse"], maximumResidualLagOne=crit["maximumResidualLagOne"], baselineNoise=crit["baselineNoise"])
        record["selected"] = comp.get("selected")
        record["candidates"] = {f: dict(rejectionReasons=c.get("rejectionReasons"), rmse=(c.get("validation") or {}).get("rmse")) for f, c in comp["candidates"].items()}
    print(json.dumps(record, default=str))
