"""Vérification pré-enregistrée de l'amendement v1.1 du diagnostic de saturation (docs/science/lot4/amendement-diagnostic-saturation-v1.1.md), critères (a), (b), (c).
Usage : python -I diagnosis_v11_check.py ZIP_S01 ZIP_S03 DOSSIER_S04"""
import csv, random, sys, zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "engine"))
import signal_diagnosis as sd  # noqa: E402

SPLIT = dict(line.split("\t") for line in (ROOT / "docs/science/lot4/repartition-S01.tsv").read_text().splitlines())


def main(zip_s01, zip_s03, dir_s04):
    ok = True
    # (a) non-régression S01 B et C
    z = zipfile.ZipFile(zip_s01)
    tp = fn = truth = 0
    for name in sorted(n for n, s in SPLIT.items() if s in ("B", "C")):
        rows = list(csv.DictReader(z.read("Dataset/" + name).decode().splitlines()))
        stamps = [datetime.strptime(r["Timestamp"], "%Y-%m-%d %H:%M:%S").timestamp() for r in rows]
        mv = [float(r["Control_Signal_pct"]) for r in rows]; level = [float(r["Level_pct"]) for r in rows]
        dropout = {i for i, r in enumerate(rows) if int(float(r["Sensor_Dropout"])) == 1}
        flagged = set(sd.diagnose(stamps, level, "PV", sd.conventional_limits("%"))["possibleSensorDropout"])
        tp += len(flagged & dropout); fn += len(dropout - flagged); truth += len(dropout)
        mvd = sd.diagnose(stamps, mv, "MV", sd.conventional_limits("%"))
        at_limit = sum(v <= 0 or v >= 100 for v in mv)
        runs_at_limit = sum(b - a + 1 for bd in mvd["saturation"]["bounds"] for a, b in bd["intervals"])
        # la part rapportée = échantillons à la limite dans des séjours >= 3 ; elle ne peut pas dépasser le total à la limite et en est proche
        assert runs_at_limit <= at_limit, name
    print("(a) S01 B+C : pertes de capteur détectées", tp, "/", truth, "manquées", fn); ok &= (fn == 0)
    # (b) aucune fausse alerte sur les essais conçus
    step = [40.0] * 100 + [50.0] * 200 + [40.0] * 100
    rng = random.Random(3); level_v = 20.0; prbs = []
    for _ in range(600):
        if rng.random() < 0.05: level_v = 60.0 if level_v == 20.0 else 20.0
        prbs.append(level_v)
    zz = zipfile.ZipFile(zip_s03)
    rows3 = [[float(x) for x in r[:4]] for r in csv.reader(zz.read("CascadedTanksFiles/dataBenchmark.csv").decode().splitlines()[1:]) if r and r[0]]
    c = [[float(x) for x in r] for r in list(csv.reader(open(Path(dir_s04) / "complete_data.csv")))[1:]]
    cases = {"échelon synthétique 40-50-40 (%)": (step, sd.conventional_limits("%")), "séquence pseudo-aléatoire 20/60 (%)": (prbs, sd.conventional_limits("%")),
             "S03 entrée d'estimation (unité non %)": ([r[0] for r in rows3], sd.conventional_limits("V")), "S04 entrée pompe (%)": ([r[3] for r in c], sd.conventional_limits("%"))}
    for label, (values, limits) in cases.items():
        out = sd.saturation(values, limits)
        print("(b)", label, "assessable", out["assessable"], "intervalles", sum(len(b["intervals"]) for b in out["bounds"]), "part", round(out["fraction"], 4)); ok &= (len(out["bounds"]) == 0)
    # (c) un échelon qui sature réellement est détecté
    real = [min(100.0, 40 + 0.5 * i) for i in range(240)]
    out = sd.saturation(real, sd.conventional_limits("%"))
    print("(c) saturation réelle détectée :", out["bounds"][0]["intervals"], round(out["fraction"], 3)); ok &= (out["bounds"][0]["intervals"] == [(120, 239)])
    print("VERDICT :", "critères (a)-(c) satisfaits" if ok else "NON SATISFAIT")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
