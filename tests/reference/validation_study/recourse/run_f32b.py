"""F32b (protocole-non-regression-profil-bruit-F32.md, figé avant ce code) : rejeu à l'identique de F25 (intégrateurs en AR(1) 0,9, indices 87000-87199) sous le profil de bruit corrigé K1. Analyse : analyze_f19.py (inchangé)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f25  # noqa: E402,F401  (fixe indices, SNR et bruit AR(1) de F25)
import run_f19 as f  # noqa: E402
import run_f31_common  # noqa: E402

run_f31_common.install("marriott_pope")

if __name__ == "__main__":
    f.main()
