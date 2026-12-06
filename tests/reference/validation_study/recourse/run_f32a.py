"""F32a (protocole-non-regression-profil-bruit-F32.md, figé avant ce code) : rejeu à l'identique de F23 (SOPDT, indices 85000-85221) sous le profil de bruit corrigé K1 (marriott_pope). Analyse : analyze_f23.py (inchangé)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f23  # noqa: E402,F401  (fixe indices, familles, SNR, longueurs de F23)
import run_f19 as f  # noqa: E402
import run_f31_common  # noqa: E402

run_f31_common.install("marriott_pope")

if __name__ == "__main__":
    f.main()
