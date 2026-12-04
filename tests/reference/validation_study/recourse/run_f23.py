"""F23 (protocole-securite-SOPDT-chaine-production-F23.md, figé avant ce code) : chaîne de production réelle (run_f19 inchangé : orientation v3, comparaison, fitness.assess avec variation estimée E3,
guided_payload, recommend.calculate) sur les familles autorégulantes P2/P3/P6, SNR {20,50,200}, L {3,5,8}, bruit blanc, indices 85000-85221 (5 994 cas). Usage : python run_f23.py --out f23.jsonl [--shard K/N ...]"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_f19  # noqa: E402

run_f19.START, run_f19.COUNT = 85000, 222
run_f19.FAMILIES, run_f19.SNRS, run_f19.LENGTHS = ("P2", "P3", "P6"), (20, 50, 200), (3, 5, 8)

if __name__ == "__main__":
    run_f19.main()
