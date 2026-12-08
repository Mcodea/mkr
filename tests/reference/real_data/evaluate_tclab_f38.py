"""F38 (protocole-donnees-reelles-F38.md). Usage : evaluate_tclab_f38.py FICHIER.csv (colonnes Time, Q1, T1). Lecture seule, aucune retouche."""
import base64, csv, hashlib, sys
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "engine"))
import fopdt

path = Path(sys.argv[1])
raw = path.read_bytes()
origin = datetime(2000, 1, 1, tzinfo=timezone.utc)
out = StringIO(); w = csv.writer(out); w.writerow(["timestamp", "Q1", "T1"])
rows = list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))
for r in rows:
    w.writerow([(origin + timedelta(seconds=float(r["Time"]))).isoformat(), r["Q1"], r["T1"]])
src = dict(raw=base64.b64encode(out.getvalue().encode()).decode(), delimiter=",", timeColumn="timestamp", mvColumn="Q1", pvColumn="T1")
print("sha256", hashlib.sha256(raw).hexdigest(), "lignes", len(rows))
for tol in (0.01, 0.05):
    try:
        step = fopdt.read_step(src, input_tolerance=0.01, output_tolerance=tol)
        print("pvTol", tol, "-> accepté, échelon lu :", {k: getattr(step, k, None) for k in ("amplitude", "baseline", "steady")} if not isinstance(step, tuple) else step[:1])
    except ValueError as e:
        print("pvTol", tol, "-> refus :", e.args)
