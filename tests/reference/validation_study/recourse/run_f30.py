"""F30 (protocole-motifs-abstention-residuels-F30.md, figé avant ce code) : motifs des abstentions résiduelles en bruit coloré sous la porte 1.2.0.
Bancs de F26 (build26, one, run_case) inchangés, indices neufs 91000-91049, politiques ADOPTÉES (adopt_f28 : Bartlett, porte 1.2.0) vérifiées et enregistrées par ligne.
Usage : python run_f30.py --out f30.jsonl [--shard K/N --max-seconds S --workers W]"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f26 as g  # noqa: E402
import run_f28_common  # noqa: E402

f = g.f
f.START, f.COUNT = 91000, 50
f.SNRS = (20, 50, 200)
run_f28_common.install()

if __name__ == "__main__":
    f.main()
