"""F28 / E2 : rejeu à l'identique de F21 (indices 84000-84199, bruit blanc, SNR 20/50) sous le moteur modifié (G2 par défaut). Analyse : analyze_f19.py (R1/R2 de F21, inchangés)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f19 as f  # noqa: E402
import run_f28_common  # noqa: E402

f.START, f.COUNT = 84000, 200
run_f28_common.install()

if __name__ == "__main__":
    f.main()
