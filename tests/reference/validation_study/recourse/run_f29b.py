"""F29b (protocole-non-regression-porte-bartlett-F29.md, figé avant ce code) : rejeu à l'identique de F25 (intégrateurs en AR(1) 0,9, indices 87000-87199) sous validation_gate 1.2.0. Analyse : analyze_f19.py (inchangé)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f25  # noqa: E402,F401  (fixe indices, SNR et bruit AR(1) de F25)
import run_f19 as f  # noqa: E402
import run_f28_common  # noqa: E402

run_f28_common.install()

if __name__ == "__main__":
    f.main()
