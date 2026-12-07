"""Analyse N37 (protocole-non-regression-K-B-N37.md) : compare, pour chaque banc, l'échantillon calculé avec l'ancien moteur et avec le moteur courant.
  python analyze_n37.py DOSSIER [--json sortie.json]   (fichiers old-<banc>.jsonl / new-<banc>.jsonl)
Critères figés : A-identité (0 écart, groupe A) ; B-stabilité (0 instable parmi les recommandations courantes) ; intégrité ; B-perte en information."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools" / "campaign"))
import campaign  # noqa: E402

GROUP_A = ("run_families", "run_factorial", "run_factorial3", "run_nonlinear", "run_declared", "run_closedloop", "run_closedloop_f7")


def load(path):
    rows = {}
    duplicates = 0
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        key = tuple(row["n37Key"])
        duplicates += key in rows
        rows[key] = row
    return rows, duplicates


def outcomes(node, path=""):
    """Toutes les sous-structures ayant `outcome` : {chemin: dict}."""
    found = {}
    if isinstance(node, dict):
        if "outcome" in node:
            found[path] = node
        for k, v in node.items():
            if k != "controller":
                found.update(outcomes(v, f"{path}/{k}"))
    return found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder")
    parser.add_argument("--json")
    options = parser.parse_args()
    folder = Path(options.folder)
    report = {}
    for old_path in sorted(folder.glob("old-*.jsonl")):
        bench = old_path.stem[4:]
        new_path = folder / f"new-{bench}.jsonl"
        if not new_path.exists():
            continue
        old, dup_o = load(old_path)
        new, dup_n = load(new_path)
        diffs = {}
        for key in sorted(set(old) & set(new)):
            d = []
            campaign.compare({k: v for k, v in old[key].items()}, {k: v for k, v in new[key].items()}, "", 1e-6, d)
            if d:
                diffs[str(list(key))] = d[:6]
        crashes_old = sum("crash" in r for r in old.values())
        crashes_new = sum("crash" in r for r in new.values())
        unstable_new, lost_safe, new_safe, recommended_new, inept_old, inept_new = 0, 0, 0, 0, 0, 0
        for key in set(old) & set(new):
            o, n = outcomes(old[key]), outcomes(new[key])
            for path, node in n.items():
                if node.get("outcome") == "recommended":
                    recommended_new += 1
                    unstable_new += node.get("stable") is False
                    inept_new += bool(node.get("inept"))
                    before = o.get(path, {})
                    if before.get("outcome") != "recommended":
                        new_safe += node.get("stable") is True
            for path, node in o.items():
                if node.get("outcome") == "recommended":
                    inept_old += bool(node.get("inept"))
                    if n.get(path, {}).get("outcome") != "recommended" and node.get("stable"):
                        lost_safe += 1
        report[bench] = dict(group="A" if bench in GROUP_A else "B", old=len(old), new=len(new), missing=len(set(old) ^ set(new)), duplicates=dup_o + dup_n,
                             crashesOld=crashes_old, crashesNew=crashes_new, casesDiffering=len(diffs), recommendedNew=recommended_new, unstableNew=unstable_new,
                             inept_old=inept_old, inept_new=inept_new, lostSafe=lost_safe, newSafe=new_safe, examples=dict(list(diffs.items())[:3]))
    a_ok = all(r["casesDiffering"] == 0 for r in report.values() if r["group"] == "A")
    b_ok = all(r["unstableNew"] == 0 for r in report.values() if r["group"] == "B")
    integrity = all(r["old"] == r["new"] and r["missing"] == 0 and r["duplicates"] == 0 for r in report.values())
    summary = dict(benches=len(report), A_identity=a_ok, B_stability=b_ok, integrity=integrity)
    print(json.dumps(dict(summary=summary, report={k: {x: y for x, y in v.items() if x != "examples"} for k, v in report.items()}), indent=1, ensure_ascii=False))
    if options.json:
        Path(options.json).write_text(json.dumps(dict(summary=summary, report=report), indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
