"""F25 (protocole-integrateurs-bruit-colore-F25.md, figé avant ce code) : chaîne de production de run_f19 (inchangée), bruit AR(1) phi = 0,9, I1/I2 x SNR {20,50,200} x L {2,3,5,8}, indices 87000-87199.
Usage : python run_f25.py --out f25.jsonl [options de run_f19]"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f19  # noqa: E402

run_f19.START, run_f19.COUNT = 87000, 200
run_f19.SNRS = (20, 50, 200)
_build = run_f19.bench.build
run_f19.bench.build = lambda family, length, snr, noise, index: _build(family, length, snr, "ar09", index)

if __name__ == "__main__":
    run_f19.main()
