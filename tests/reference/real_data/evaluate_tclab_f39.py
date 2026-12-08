"""F39 (protocole-donnees-reelles-F39.md). Usage : evaluate_tclab_f39.py FICHIER.csv. Lecture seule, aucune retouche, aucun seuil saisi."""
import base64, csv, hashlib, json, sys
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "engine"))
from mkr_engine import respond
import fopdt

FAMILIES = ["Integrateur", "FOPDT", "IntegrateurInertie", "SOPDT"]
path = Path(sys.argv[1]); raw = path.read_bytes()
rows = list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))
origin = datetime(2000, 1, 1, tzinfo=timezone.utc)
out = StringIO(); w = csv.writer(out); w.writerow(["timestamp", "Q1", "T1"])
for r in rows:
    w.writerow([(origin + timedelta(seconds=float(r["time"]))).isoformat(), r["Q1"], r["T1"]])
src = dict(raw=base64.b64encode(out.getvalue().encode()).decode(), delimiter=",", timeColumn="timestamp", mvColumn="Q1", pvColumn="T1")
q1 = [float(r["Q1"]) for r in rows]; q2 = [float(r["Q2"]) for r in rows]
changes = [i for i in range(1, len(q1)) if abs(q1[i] - q1[i - 1]) > 0.01]
print(json.dumps(dict(file=path.name, sha256=hashlib.sha256(raw).hexdigest(), rows=len(rows), q1Changes=len(changes), q2Distinct=sorted(set(q2))[:6])))

def call(op, payload):
    reply = respond(json.dumps(dict(version=1, requestId="f39", operation=op, payload=payload)).encode())
    return reply.get("result"), reply.get("error")

MV_TOL = 0.01
end = (changes[1] - 1) if len(changes) > 1 else len(rows) - 1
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
    confounded = any(len({q2[i] for i in range(w_["rowStart"], w_["rowEnd"] + 1)}) > 1 for w_ in windows)
    record = dict(step="pair", index=n, firstId=pair["firstId"], secondId=pair["secondId"], windows=windows, opposite=pair.get("oppositeDirection"), notes=pair.get("notes"), q2Varies=confounded)
    if confounded:
        record["decision"] = "exclue par protocole (Q2 varie dans une fenêtre)"; print(json.dumps(record)); continue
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
