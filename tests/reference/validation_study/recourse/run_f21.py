"""F21 (protocole-confirmation-structure-F21.md, figé avant ce code) : chaîne de production réelle (aucun code de banc pour D1), mêmes cellules que F19, indices 84000-84199.
Réutilise `run_f19` sans modification de la chaîne ; seul l'indice de départ change. Usage : python run_f21.py --out f21.jsonl [--max N]  (analyse : analyze_f19.py f21.jsonl)"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f19  # noqa: E402

run_f19.START, run_f19.COUNT = 84000, 200

if __name__ == "__main__":
    run_f19.main()
