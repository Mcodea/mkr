"""F33 (protocole-rejeu-compromis-par-objectif-sous-1.3.0-F33.md, figé avant ce code) : rejeu à l'identique de F24 (indices 86000-86199, trois objectifs) sous l'état de production
validation_gate 1.3.0 (Bartlett + K1 « marriott_pope »). Analyse : analyze_f24.py (inchangé)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f24  # noqa: E402,F401  (fixe indices, chaîne de production avec p1 par objectif)
import run_f19 as f  # noqa: E402
import run_f31_common  # noqa: E402

run_f31_common.install("marriott_pope")

if __name__ == "__main__":
    f.main()
