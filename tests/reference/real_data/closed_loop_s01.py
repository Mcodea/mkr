"""Évaluation de engine/closed_loop.py sur S01 ensemble A selon docs/science/lot4/protocole-evaluation-boucle-fermee-S01.md. Usage : python -I closed_loop_s01.py ZIP_S01 SORTIE.json"""
import base64, collections, csv, io, json, sys, zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "engine"))
import closed_loop  # noqa: E402

SPLIT = dict(line.split("\t") for line in (ROOT / "docs/science/lot4/repartition-S01.tsv").read_text().splitlines())
A_FILES = [n for n, s in SPLIT.items() if s == "A"]


def segment_csv(rows, start, mode):
    out = io.StringIO(); w = csv.writer(out, lineterminator="\n"); w.writerow(["t", "sp", "mv", "pv"])
    t0 = datetime(2000, 1, 1, tzinfo=timezone.utc)
    for r in rows[start:start + 6000]:
        stamp = r["Timestamp"] if mode == "native" else (t0 + timedelta(seconds=float(r["Time_s"]))).strftime("%Y-%m-%dT%H:%M:%SZ")
        w.writerow([stamp, r["Setpoint_pct"], r["Control_Signal_pct"], r["Level_pct"]])
    return base64.b64encode(out.getvalue().encode()).decode()


def main(zip_path, out):
    z = zipfile.ZipFile(zip_path); results = []
    for name in A_FILES:
        rows = list(csv.DictReader(z.read("Dataset/" + name).decode().splitlines()))
        for start in range(0, 30000, 6000):
            if start + 6000 > len(rows): continue
            for mode in ("native", "time_s"):
                fmt = dict(decimal=".", time=dict(pattern="%Y-%m-%d %H:%M:%S", zone="UTC")) if mode == "native" else None
                source = dict(raw=segment_csv(rows, start, mode), delimiter=",", timeColumn="t", spColumn="sp", mvColumn="mv", pvColumn="pv")
                if fmt: source["format"] = fmt
                payload = dict(source=source, training=dict(rowStart=0, rowEnd=2999), validation=dict(rowStart=3000, rowEnd=5999), mvLower=0.0, mvUpper=100.0, spTolerance=0.5, pvTolerance=0.5)
                entry = dict(file=name, start=start, mode=mode)
                try:
                    r = closed_loop.identify(payload)
                    entry.update(decision="accepted" if r["assessment"]["accepted"] else "not_accepted", result=r)
                except ValueError as e:
                    entry.update(decision="refused", code=str(e))
                results.append(entry)
    Path(out).write_text(json.dumps(dict(engine="closed_loop " + closed_loop.VERSION, cases=results), indent=1, sort_keys=True, default=float))
    for mode in ("native", "time_s"):
        c = collections.Counter(e.get("code", e["decision"]) for e in results if e["mode"] == mode)
        print(mode, sum(c.values()), "cas :", dict(c))
    for e in results:
        if e["decision"] != "refused":
            r = e["result"]; print(e["decision"].upper(), e["file"].split("/")[1], e["start"], e["mode"], "K=%.3f tau=%.1f theta=%.1f" % (r["gain"], r["tauSeconds"], r["delaySeconds"]), r["assessment"]["reasons"], "rmse=%.3f (limite %.3f) lag1=%.2f" % (r["validation"]["rmse"], r["validation"]["maximumRmse"], r["validation"]["residualLagOne"]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
