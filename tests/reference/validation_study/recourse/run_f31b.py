"""F31b (protocole-correction-biais-profil-bruit-F31.md) : profil de bruit « marriott_pope », I1/I2 x SNR 20/50/200 x L 2/3/5/8, indices 92000-92099, bruit blanc ET AR(1) 0,9 sur la même plante. Analyse : analyze_f31.py."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f26 as g  # noqa: E402
import run_f31_common  # noqa: E402

f = g.f
f.START, f.COUNT = 92000, 100
f.SNRS = (20, 50, 200)
run_f31_common.install("marriott_pope")

if __name__ == "__main__":
    f.main()
