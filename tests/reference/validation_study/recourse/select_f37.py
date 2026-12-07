"""F37 : sélection des clés (protocole-reserve-performance-F37.md) : 9 inaptes + 300 non inaptes aléatoires (Random(38)) de P6/SNR 20 par banc. Usage : select_f37.py ca|cb OUT.json"""
import gzip, json, random, sys
from pathlib import Path
bench, out = sys.argv[1], sys.argv[2]
root = Path(__file__).resolve().parents[4] / "docs" / "science" / "lot4" / "donnees-recourse"
ine, ok = [], []
for line in gzip.open(root / f"f36{bench}.jsonl.gz", "rt", encoding="utf-8"):
    r = json.loads(line)
    x = ((r.get("P1") or {}).get("arms") or {}).get("B", {}).get("performance")
    if r["family"] == "P6" and r["snr"] == 20 and x and x.get("outcome") == "recommended":
        (ine if x.get("inept") else ok).append([r["family"], r["length"], r["snr"], r["index"]])
ok.sort()
pick = random.Random(38).sample(ok, min(300, len(ok)))
Path(out).write_text(json.dumps(ine + pick), encoding="utf-8")
print(bench, "inaptes", len(ine), "non inaptes disponibles", len(ok), "tirés", len(pick))
