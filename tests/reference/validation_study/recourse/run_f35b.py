"""F35b (protocole-securite-par-objectif-SOPDT-F35.md, figé avant ce code) : chaîne de production avec les trois objectifs (run_f24), familles P2/P3/P6 x SNR {20,50,200} x L {3,5,8},
bruit AR(1) phi = 0,9, indices neufs 95000-95221 ; état de production validation_gate 1.3.0 (Bartlett + K1). Analyse : analyze_f24.py (inchangé)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f24  # noqa: E402,F401  (p1 par objectif)
import run_f19 as f  # noqa: E402
import run_f31_common  # noqa: E402

f.START, f.COUNT = 95000, 222
f.FAMILIES, f.SNRS, f.LENGTHS = ("P2", "P3", "P6"), (20, 50, 200), (3, 5, 8)
_build = f.bench.build
f.bench.build = lambda family, length, snr, noise, index: _build(family, length, snr, "ar09", index)

run_f31_common.install("marriott_pope")

if __name__ == "__main__":
    f.main()
