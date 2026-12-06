"""F36b-1b (protocole-correction-incertitude-F36b.md) : développement, bruit AR(1) 0,9, indices 97000-97221. Analyse : analyze_f36b.py."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f24  # noqa: E402,F401
import run_f19 as f  # noqa: E402
import run_f31_common  # noqa: E402
import run_f36b_common as common  # noqa: E402

common.install("ar09", 97000, 222)
run_f31_common.install("marriott_pope")

if __name__ == "__main__":
    f.main()
