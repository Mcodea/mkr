"""F15 : analyse un rejeu complet avec l'analyseur d'ORIGINE (critères figés, inchangés), compare au verdict publié, archive les données.
  python finalize_replay.py NOM analyseur.py original.json rejeu.jsonl [attendu] [-- arguments de l'analyseur]"""
import gzip
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
name, analyzer, original, replay = sys.argv[1:5]
expected = int(sys.argv[5]) if len(sys.argv) > 5 and sys.argv[5].isdigit() else None
rows = [json.loads(l) for l in Path(replay).read_text(encoding="utf-8").splitlines()]
policies = {json.dumps(r.get("policies"), sort_keys=True) for r in rows}
integrity = dict(rows=len(rows), expected=expected, complete=expected is None or len(rows) == expected, policies=sorted(policies), allAdopted=policies == {json.dumps(dict(coloredNoise="effective_dof", noiseAwareResiduals=True), sort_keys=True)}, allHistorical=policies == {json.dumps(dict(coloredNoise="white", noiseAwareResiduals=False), sort_keys=True)})
out = ROOT / "docs" / "science" / "lot4" / f"resultats-rejeu-F15-{name}.json"
extra = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
subprocess.run([sys.executable, str(Path(__file__).parent / analyzer), replay, str(out)] + extra, check=True, stdout=subprocess.DEVNULL)
with open(replay, "rb") as src, gzip.open(ROOT / "docs" / "science" / "lot4" / "donnees-recourse" / f"f15_{name}.jsonl.gz", "wb", 9) as dst:
    shutil.copyfileobj(src, dst)
new, old = json.loads(out.read_text(encoding="utf-8")), json.loads((ROOT / "docs" / "science" / "lot4" / original).read_text(encoding="utf-8"))
print(json.dumps(integrity))
print("verdict original:", json.dumps(old.get("verdict")))
print("verdict rejeu   :", json.dumps(new.get("verdict")))
print("ECART DE VERDICT" if old.get("verdict") != new.get("verdict") else "verdict identique")
