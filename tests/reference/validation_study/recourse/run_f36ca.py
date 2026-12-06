"""Confirmation (protocole-confirmation-F36b2-F36c.md) : bruit white, indices 100000-100443. Analyse : analyze_f36b.py."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f24  # noqa: E402,F401
import run_f19 as f  # noqa: E402
import run_f31_common  # noqa: E402
import run_f36b_common as common  # noqa: E402

common.install("white", 100000, 444)
run_f31_common.install("marriott_pope")

if __name__ == "__main__":
    f.main()
