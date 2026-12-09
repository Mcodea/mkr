"""F42 (protocole-donnees-reelles-F42.md). Usage : evaluate_daisy_arx_f42.py FICHIER.dat COL_MV COL_PV T0 T1 V0 V1. Lecture seule."""
import base64, csv, hashlib, json, sys
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "engine"))
from mkr_engine import respond
import arx_criteria
path = Path(sys.argv[1]); cmv, cpv, t0, t1, v0, v1 = (int(x) for x in sys.argv[2:8]); raw = path.read_bytes()
data = [[float(x) for x in ln.split()] for ln in raw.decode().splitlines() if ln.strip()]
origin = datetime(2000, 1, 1, tzinfo=timezone.utc)
out = StringIO(); w = csv.writer(out); w.writerow(["timestamp", "MV", "PV"])
for r in data:
    w.writerow([(origin + timedelta(seconds=r[0])).isoformat(), repr(r[cmv]), repr(r[cpv])])
src = dict(raw=base64.b64encode(out.getvalue().encode()).decode(), delimiter=",", timeColumn="timestamp", mvColumn="MV", pvColumn="PV")
yv = [r[cpv] for r in data[v0:v1 + 1]]; yt = [r[cpv] for r in data[t0:t1 + 1]]
span = max(yv) - min(yv); lim3, sigma = arx_criteria.maximum_rmse(yt, yv)
print(json.dumps(dict(file=path.name, sha256=hashlib.sha256(raw).hexdigest(), mvCol=cmv, pvCol=cpv, training=[t0, t1], validation=[v0, v1], validationSpan=span, noiseSigmaInfo=sigma, limit3SigmaInfo=lim3)))
for frac in (0.05, 0.10, 0.20):
    payload = dict(training=dict(src, rowStart=t0, rowEnd=t1), validation=dict(src, rowStart=v0, rowEnd=v1), mvTolerance=0.01, maximumRmse=frac * span, loop="open")
    reply = respond(json.dumps(dict(version=1, requestId="f42", operation="identify_arx", payload=payload)).encode())
    if reply.get("error"):
        print(json.dumps(dict(fraction=frac, error=reply["error"]))); continue
    r = reply["result"]; s = r.get("selected")
    print(json.dumps(dict(fraction=frac, limit=frac * span, decision=r["decision"], reasons=r.get("reasons"), selected=s and {k: s[k] for k in ("na", "nb", "nk", "estimator", "validationSimulationRmse", "residualLagOne", "inputCorrelation", "poles")},
        bestRejected=None if s else min(({k: c[k] for k in ("na", "nb", "nk", "estimator", "validationSimulationRmse", "residualLagOne", "inputCorrelation", "reasons")} for c in r["candidates"] if c["validationSimulationRmse"] is not None), key=lambda c: c["validationSimulationRmse"], default=None)), default=str))
