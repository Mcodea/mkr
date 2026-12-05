"""F28 / E3 : sécurité sur données neuves, chaîne de production du moteur modifié (G2 par défaut), I1/I2 x SNR 20/50/200 x L 2/3/5/8, indices 90000-90099, bruit blanc ET AR(1) 0,9 sur la même plante. Analyse : analyze_f28.py."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f26 as g  # noqa: E402
import run_f28_common  # noqa: E402

f = g.f
f.START, f.COUNT = 90000, 100
f.SNRS = (20, 50, 200)
run_f28_common.install()

if __name__ == "__main__":
    f.main()
