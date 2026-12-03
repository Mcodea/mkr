"""Infrastructure des campagnes scientifiques longues (CLAUDE.md §7). Ne modifie ni la chaîne, ni les graines, ni les critères : elle ne fait que partager, reprendre, vérifier.

Contrat d'un banc (champ `runner` du manifeste) : `--list-keys` (liste canonique JSON des clés), `--out F --shard K/N --max-seconds S --workers W`
(reprise : ne calcule que les clés absentes de F), `--keys FICHIER` (recalcule exactement ces clés). Une ligne JSONL = un cas ; clé = champs `key_fields`.

Sous-commandes :
  prepare  : constitue le fichier d'un lot = lignes déjà acquises (graine locale vérifiée + artefact précédent) appartenant au lot, sans doublon
  verify   : intégrité / exhaustivité / doublons / plantages / politiques ; code 1 au moindre écart (aucune analyse n'est permise sinon)
  seedcheck: recalcule un échantillon reproductible des lignes de graine et compare (discret exact, flottants à tolérance) ; code 1 si écart
  freeze   : empreintes (sha256, effectifs) d'un fichier de lignes, pour le manifeste
"""
import argparse
import gzip
import hashlib
import json
import math
import random
import subprocess
import sys
from pathlib import Path


def load_manifest(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_rows(paths):
    rows = []
    for path in paths:
        path = Path(path)
        if not path.exists():
            continue
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt", encoding="utf-8") as handle:
            for number, line in enumerate(handle, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append((str(path), number, json.loads(line)))
                except ValueError:
                    rows.append((str(path), number, None))          # ligne tronquée : signalée, jamais ignorée en silence
    return rows


def key_of(manifest, row):
    return tuple(row[f] for f in manifest["key_fields"])


def canonical_keys(manifest, code_dir):
    code_dir = Path(code_dir).resolve()
    out = subprocess.run([sys.executable, str(Path(code_dir) / manifest["runner"]), "--list-keys"], check=True, capture_output=True, text=True, cwd=str(Path(code_dir) / Path(manifest["runner"]).parent))
    return [tuple(k) for k in json.loads(out.stdout)]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def cmd_prepare(a):
    m = load_manifest(a.manifest)
    keys = canonical_keys(m, a.code)
    mine = {k for rank, k in enumerate(keys) if rank % a.shards == a.shard}
    seen, lines = {}, []
    for source, number, row in read_rows(a.sources):
        if row is None or "crash" in row:
            continue                                                # une ligne incomplète ou un plantage n'est jamais « acquis » : le cas sera recalculé
        k = key_of(m, row)
        if k in mine and k not in seen:
            seen[k] = True
            lines.append(json.dumps(row, default=float))
    Path(a.out).write_text("".join(l + "\n" for l in lines), encoding="utf-8")
    print(f"lot {a.shard}/{a.shards} : {len(mine)} cas attendus, {len(lines)} déjà acquis, {len(mine) - len(lines)} à calculer")


def cmd_verify(a):
    m = load_manifest(a.manifest)
    expected = canonical_keys(m, a.code)
    errors, count, first, crashes, policies = [], {}, {}, 0, set()
    for source, number, row in read_rows(a.rows):
        if row is None:
            errors.append(f"ligne illisible : {source}:{number}")
            continue
        if "crash" in row:
            crashes += 1
            errors.append(f"plantage enregistré : {source}:{number} {row.get('crash')}")
            continue
        try:
            k = key_of(m, row)
        except KeyError:
            errors.append(f"clé absente : {source}:{number}")
            continue
        count[k] = count.get(k, 0) + 1
        first.setdefault(k, source + ":" + str(number))
        policies.add(json.dumps(row.get("policies"), sort_keys=True))
    exp = set(expected)
    missing = sorted(exp - set(count))
    extra = sorted(set(count) - exp)
    duplicates = sorted(k for k, n in count.items() if n > 1)
    if missing:
        errors.append(f"{len(missing)} cas manquants (ex. {missing[:3]})")
    if extra:
        errors.append(f"{len(extra)} cas hors campagne (ex. {extra[:3]})")
    if duplicates:
        errors.append(f"{len(duplicates)} doublons (ex. {duplicates[:3]})")
    if len(policies) > 1:
        errors.append(f"politiques hétérogènes : {sorted(policies)}")
    report = dict(campaign=m["campaign"], expected=len(exp), distinct=len(count), missing=len(missing), extra=len(extra), duplicates=len(duplicates), crashes=crashes, policies=sorted(policies), complete=not errors)
    print(json.dumps(report, ensure_ascii=False))
    for e in errors:
        print("ERREUR:", e)
    if a.report:
        Path(a.report).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(1 if errors else 0)


def compare(x, y, path, tol, diffs):
    if isinstance(x, dict) and isinstance(y, dict):
        for k in sorted(set(x) | set(y)):
            if k not in x or k not in y:
                diffs.append(f"{path}.{k} : présent d'un seul côté")
            else:
                compare(x[k], y[k], f"{path}.{k}", tol, diffs)
    elif isinstance(x, list) and isinstance(y, list):
        if len(x) != len(y):
            diffs.append(f"{path} : longueurs {len(x)} ≠ {len(y)}")
        else:
            for i, (u, v) in enumerate(zip(x, y)):
                compare(u, v, f"{path}[{i}]", tol, diffs)
    elif isinstance(x, float) or isinstance(y, float):
        if x is None or y is None or isinstance(x, bool) or isinstance(y, bool):
            if x != y:
                diffs.append(f"{path} : {x!r} ≠ {y!r}")
        elif not (math.isclose(x, y, rel_tol=tol, abs_tol=tol) or (math.isnan(x) and math.isnan(y))):
            diffs.append(f"{path} : {x!r} ≠ {y!r}")
    elif x != y:
        diffs.append(f"{path} : {x!r} ≠ {y!r}")


def cmd_seedcheck(a):
    m = load_manifest(a.manifest)
    rows = [r for _, _, r in read_rows([a.seed]) if r is not None]
    index = {key_of(m, r): r for r in rows}
    rng = random.Random(m["seedcheck"]["seed"])
    sample = sorted(rng.sample(sorted(index), min(m["seedcheck"]["count"], len(index))))
    keys_file, out = Path(a.work) / "seedcheck-keys.json", Path(a.work) / "seedcheck.jsonl"
    keys_file.write_text(json.dumps([list(k) for k in sample]), encoding="utf-8")
    out.unlink(missing_ok=True)
    runner = Path(a.code).resolve() / m["runner"]
    subprocess.run([sys.executable, str(runner), "--out", str(out), "--keys", str(keys_file), "--workers", str(a.workers)], check=True, cwd=str(runner.parent))
    fresh = {key_of(m, r): r for _, _, r in read_rows([out]) if r is not None}
    bad = []
    for k in sample:
        diffs = []
        if k not in fresh:
            diffs.append("non recalculé")
        else:
            compare(index[k], fresh[k], "", m["seedcheck"]["float_tolerance"], diffs)
        if diffs:
            bad.append((k, diffs[:5]))
    print(json.dumps(dict(checked=len(sample), mismatches=len(bad), tolerance=m["seedcheck"]["float_tolerance"], detail=bad[:5]), ensure_ascii=False, default=list))
    sys.exit(1 if bad else 0)


def cmd_freeze(a):
    rows = read_rows([a.rows])
    print(json.dumps(dict(file=Path(a.rows).name, sha256=sha256(a.rows), lines=len(rows), unreadable=sum(r is None for _, _, r in rows), distinct=len({tuple(r[f] for f in a.key_fields.split(",")) for _, _, r in rows if r}))))


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("prepare"); s.add_argument("--manifest", required=True); s.add_argument("--code", required=True); s.add_argument("--shard", type=int, required=True); s.add_argument("--shards", type=int, required=True); s.add_argument("--out", required=True); s.add_argument("sources", nargs="*"); s.set_defaults(f=cmd_prepare)
    s = sub.add_parser("verify"); s.add_argument("--manifest", required=True); s.add_argument("--code", required=True); s.add_argument("--report"); s.add_argument("rows", nargs="+"); s.set_defaults(f=cmd_verify)
    s = sub.add_parser("seedcheck"); s.add_argument("--manifest", required=True); s.add_argument("--code", required=True); s.add_argument("--seed", required=True); s.add_argument("--work", required=True); s.add_argument("--workers", type=int, default=2); s.set_defaults(f=cmd_seedcheck)
    s = sub.add_parser("freeze"); s.add_argument("--key-fields", default="family,length,snr,index"); s.add_argument("rows"); s.set_defaults(f=cmd_freeze)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
