"""F29a (protocole-non-regression-porte-bartlett-F29.md, figé avant ce code) : rejeu à l'identique de F23 (SOPDT, indices 85000-85221) sous validation_gate 1.2.0 (Bartlett par défaut). Analyse : analyze_f23.py (inchangé)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f23  # noqa: E402,F401  (fixe indices, familles, SNR, longueurs de F23)
import run_f19 as f  # noqa: E402
import run_f28_common  # noqa: E402

run_f28_common.install()

if __name__ == "__main__":
    f.main()
