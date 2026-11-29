"""Analyse EXPLORATOIRE (non prévue au protocole figé : étiquetée post-hoc, sans effet sur la décision d'intégration) : bras « toujours B » et bras « toujours A », mêmes cas.
Usage : python explore_recourse.py validation_eta2.jsonl"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_recourse as an  # noqa: E402


def main(path):
    rows, skipped = an.load(path)
    out = {}
    for limit in (2.0, 1.7, 2.5, 3.0):
        a = np.array([an.inept(an.metrics_of(r, "A"), limit) for r in rows])
        b_avail = np.array([bool(r["candidates"][1].get("available")) or r["candidates"][0].get("controller") is not None for r in rows])
        picks_b = [("B" if r["candidates"][1].get("available") else None) for r in rows]
        b = np.array([bool(p) and an.inept(an.metrics_of(r, p), limit) for p, r in zip(picks_b, rows)])
        emitted = np.array([p is not None for p in picks_b])
        n_a = int(a.sum())
        rec = int((a & emitted & ~b).sum())
        out[str(limit)] = dict(n=len(rows), risk_A=float(a.mean()), risk_alwaysB=float(b.mean()), emitted_alwaysB=int(emitted.sum()), inept_A=n_a, recovered_alwaysB=rec,
                               recovery_alwaysB=rec / n_a if n_a else None, recovery_ci=an.cp(rec, n_a), regressions_alwaysB=int((~a & b).sum()))
    # B ne dégrade-t-il pas A ? comparaison sur cas A apte
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1])
