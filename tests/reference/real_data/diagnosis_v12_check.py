"""Vérification pré-enregistrée de l'amendement v1.2 (docs/science/lot4/amendement-diagnostic-saturation-v1.2.md), critères (a)-(e).
Usage : python -I diagnosis_v12_check.py ZIP_S01 ZIP_S03 DOSSIER_S04"""
import csv, random, sys, zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "engine"))
import signal_diagnosis as sd  # noqa: E402

SPLIT = dict(line.split("\t") for line in (ROOT / "docs/science/lot4/repartition-S01.tsv").read_text().splitlines())
LIM = (0.0, 100.0)


def v11_fraction(values):
    """Règle v1.1.0 recopiée telle quelle (référence de non-régression)."""
    n = 0
    for test in (lambda v: v >= 100, lambda v: v <= 0):
        n += sum(b - a + 1 for a, b in sd._runs([test(v) for v in values]) if b - a + 1 >= sd.MIN_RUN)
    return n / max(1, len(values))


def main(zip_s01, zip_s03, dir_s04):
    ok = True
    z = zipfile.ZipFile(zip_s01)
    tp = fn = truth = 0; tot = dict(confirmed=0.0, normalInitial=0.0, indeterminate=0.0); files = 0; same = True
    for name in sorted(n for n, s in SPLIT.items() if s in ("B", "C")):
        rows = list(csv.DictReader(z.read("Dataset/" + name).decode().splitlines()))
        stamps = [datetime.strptime(r["Timestamp"], "%Y-%m-%d %H:%M:%S").timestamp() for r in rows]
        mv = [float(r["Control_Signal_pct"]) for r in rows]; level = [float(r["Level_pct"]) for r in rows]
        dropout = {i for i, r in enumerate(rows) if int(float(r["Sensor_Dropout"])) == 1}
        flagged = set(sd.diagnose(stamps, level, "PV", LIM)["possibleSensorDropout"])
        tp += len(flagged & dropout); fn += len(dropout - flagged); truth += len(dropout)
        out = sd.saturation(mv, LIM)
        same &= abs(out["fraction"] - v11_fraction(mv)) < 1e-12 and abs(sum(out["fractionByStatus"].values()) - out["fraction"]) < 1e-12
        for k in tot: tot[k] += out["fractionByStatus"][k]
        files += 1
    print("(a) S01 B+C : pertes de capteur", tp, "/", truth, "manquées", fn, "| fraction v1.2 == v1.1 et partition exacte :", same, "| fichiers", files)
    print("    répartition moyenne par état (rapportée, sans seuil) :", {k: round(v / files, 4) for k, v in tot.items()})
    ok &= fn == 0 and same
    # (b)
    for base, top in ((0.0, 30.0), (100.0, 70.0)):
        v = [base] * 20 + [top] * 40 + [base] * 20; w = v[:60]
        a = [r["status"] for r in sd.saturation(w, LIM)["runs"]]
        b = [r["status"] for r in sd.saturation(w, LIM, "normal")["runs"]]
        print("(b) base", base, "sans déclaration", a, "| déclaré normal", b)
        ok &= a == ["indeterminate"] and b == ["normal_initial"]
    # (c)
    out = sd.saturation([min(100.0, 40 + 0.5 * i) for i in range(240)], LIM)
    print("(c) montée depuis l'intérieur :", [r["status"] for r in out["runs"]]); ok &= [r["status"] for r in out["runs"]] == ["confirmed"]
    # (d)
    rng = random.Random(3); lv = 20.0; prbs = []
    for _ in range(600):
        if rng.random() < 0.05: lv = 60.0 if lv == 20.0 else 20.0
        prbs.append(lv)
    zz = zipfile.ZipFile(zip_s03)
    rows3 = [[float(x) for x in r[:4]] for r in csv.reader(zz.read("CascadedTanksFiles/dataBenchmark.csv").decode().splitlines()[1:]) if r and r[0]]
    c = [[float(x) for x in r] for r in list(csv.reader(open(Path(dir_s04) / "complete_data.csv")))[1:]]
    for label, values, lim in (("échelon 40-50-40", [40.0] * 100 + [50.0] * 200 + [40.0] * 100, LIM), ("PRBS 20/60", prbs, LIM),
                               ("S03 (non évaluable)", [r[0] for r in rows3], None), ("S04 pompe (%)", [r[3] for r in c], LIM)):
        out = sd.saturation(values, lim); print("(d)", label, "séjours", len(out["runs"])); ok &= len(out["runs"]) == 0
    # (e)
    e1 = [r["status"] for r in sd.saturation([0.0] * 30, LIM, "normal")["runs"]]
    e2 = [r["status"] for r in sd.saturation([50.0, None, 100.0, 100.0, 100.0, 50.0], LIM)["runs"]]
    print("(e) fenêtre entière déclarée normale :", e1, "| échantillon manquant avant :", e2); ok &= e1 == ["indeterminate"] and e2 == ["indeterminate"]
    print("VERDICT :", "critères (a)-(e) satisfaits" if ok else "NON SATISFAIT")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
