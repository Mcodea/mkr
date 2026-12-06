"""F32c (protocole-non-regression-profil-bruit-F32.md, figé avant ce code) : rejeu à l'identique de F21/F28a (I1/I2, indices 84000-84199, bruit blanc, SNR 20/50) sous le profil de bruit corrigé K1. Analyse : analyze_f19.py (inchangé)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f19 as f  # noqa: E402
import run_f31_common  # noqa: E402

f.START, f.COUNT = 84000, 200
run_f31_common.install("marriott_pope")

if __name__ == "__main__":
    f.main()
