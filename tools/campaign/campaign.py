"""Infrastructure des campagnes scientifiques longues (CLAUDE.md §7 bis). Ne modifie ni la chaîne, ni les graines, ni les critères : elle ne fait que partager, reprendre, tracer et vérifier.

Contrat d'un banc (champ `runner` du manifeste) : `--list-keys` (liste canonique JSON des clés), `--out F --shard K/N --max-seconds S --workers W`
(reprise : ne calcule que les clés absentes de F), `--keys FICHIER` (recalcule exactement ces clés). Une ligne JSONL = un cas ; clé = champs `key_fields`.

Sous-commandes (tous les chemins sont résolus en absolu dès l'entrée : aucun changement de répertoire de sous-processus ne peut les invalider ;
les journaux vont sur la sortie standard, les résultats structurés dans des fichiers JSON `--report` jamais mélangés aux journaux) :
  provenance : empreinte d'exécution d'un lot (code épinglé, arbre du moteur, versions des dépendances épinglées, Python, banc, exécution GitHub)
  prepare    : fichier d'un lot = lignes déjà acquises (graine + artefacts précédents COMPATIBLES) appartenant au lot, sans doublon
  verify     : intégrité / exhaustivité / doublons / contradictions / lignes invalides / plantages / politiques / provenance ; code 1 au moindre écart
  seedcheck  : recalcule un échantillon reproductible de la graine et compare (discret exact, flottants à tolérance) ; code 1 si écart
  freeze     : empreintes d'un fichier de lignes, pour le manifeste
"""
import argparse
import gzip
import hashlib
import importlib.metadata
import json
import math
import platform
import random
import re
import subprocess
import sys
from pathlib import Path


def load_manifest(path):
    return json.loads(Path(path).resolve().read_text(encoding="utf-8"))


def read_rows(paths):
    """Lit des fichiers JSONL(.gz) ; une ligne illisible est rendue sous forme (source, numéro, None) : jamais ignorée en silence."""
    rows = []
    for path in paths:
        path = Path(path).resolve()
        if not path.exists():
            continue
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt", encoding="utf-8") as handle:
            for number, line in enumerate(handle, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                    rows.append((str(path), number, row if isinstance(row, dict) else None))
                except ValueError:
                    rows.append((str(path), number, None))
    return rows


def key_of(manifest, row):
    return tuple(row[f] for f in manifest["key_fields"])


def canonical_keys(manifest, code_dir):
    code_dir = Path(code_dir).resolve()
    runner = code_dir / manifest["runner"]
    out = subprocess.run([sys.executable, str(runner), "--list-keys"], check=True, capture_output=True, text=True, cwd=str(runner.parent))
    return [tuple(k) for k in json.loads(out.stdout)]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def git(code_dir, *args):
    return subprocess.run(["git", "-C", str(Path(code_dir).resolve()), *args], check=True, capture_output=True, text=True).stdout.strip()


def pinned_dependencies(code_dir):
    """Versions installées des dépendances épinglées par `engine/requirements.txt` du code épinglé (pas de `pip freeze` : indépendant de l'image du runner)."""
    out = {}
    for line in (Path(code_dir).resolve() / "engine" / "requirements.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s*([A-Za-z0-9_.\-]+)\s*==\s*([^\s;#]+)", line)
        if m:
            try:
                out[m.group(1).lower()] = importlib.metadata.version(m.group(1))
            except importlib.metadata.PackageNotFoundError:
                out[m.group(1).lower()] = None
    return out


def expected_provenance(manifest, code_dir):
    """Ce qu'un lot doit avoir pour être compatible : tout écart interdit la réutilisation des résultats."""
    code_dir = Path(code_dir).resolve()
    return dict(
        campaign=manifest["campaign"],
        code_commit=git(code_dir, "rev-parse", "HEAD"),
        engine_tree=git(code_dir, "rev-parse", "HEAD:engine"),
        runner=manifest["runner"],
        runner_sha256=sha256(code_dir / manifest["runner"]),
        dependencies=pinned_dependencies(code_dir),
        python=f"{sys.version_info.major}.{sys.version_info.minor}",
    )


COMPAT_FIELDS = ("campaign", "code_commit", "engine_tree", "runner", "runner_sha256", "dependencies", "python")


def compatible(a, b):
    return [f for f in COMPAT_FIELDS if a.get(f) != b.get(f)]


def cmd_provenance(a):
    m = load_manifest(a.manifest)
    p = expected_provenance(m, a.code)
    problems = []
    if p["code_commit"] != m["code_commit"]:
        problems.append(f"code épinglé {p['code_commit']} ≠ manifeste {m['code_commit']}")
    if p["engine_tree"] != m["engine_tree"]:
        problems.append(f"arbre du moteur {p['engine_tree']} ≠ manifeste {m['engine_tree']}")
    if None in p["dependencies"].values():
        problems.append("dépendance épinglée non installée")
    p.update(shard=a.shard, shards=a.shards, github_run_id=a.run_id, github_attempt=a.attempt, slice_seconds=m.get("slice_seconds"))
    Path(a.out).resolve().write_text(json.dumps(p, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(json.dumps(p, ensure_ascii=False, sort_keys=True))
    for e in problems:
        print("ERREUR:", e)
    sys.exit(1 if problems else 0)


def cmd_prepare(a):
    m = load_manifest(a.manifest)
    keys = canonical_keys(m, a.code)
    mine = {k for rank, k in enumerate(keys) if rank % a.shards == a.shard}
    want = expected_provenance(m, a.code)
    sources, rejected = [], []
    for item in a.prev or []:                                       # dossiers d'artefacts précédents : lot.jsonl + provenance.json
        d = Path(item).resolve()
        prov = d / "provenance.json"
        if not d.exists() or not any(d.iterdir()):
            continue                                                  # aucun artefact précédent : situation normale d'un premier lancement
        if not (d / "lot.jsonl").exists():
            rejected.append(dict(source=str(d), reason="lot.jsonl absent"))
            continue
        if not prov.exists():
            rejected.append(dict(source=str(d), reason="provenance.json absent"))
            continue
        diff = compatible(want, json.loads(prov.read_text(encoding="utf-8")))
        if diff:
            rejected.append(dict(source=str(d), reason="provenance incompatible", fields=diff))
        else:
            sources.append(d / "lot.jsonl")
    for seed in a.seed:
        if not Path(seed).resolve().exists():
            raise SystemExit(f"graine introuvable : {seed}")                 # jamais ignorée en silence
    sources += [Path(s) for s in a.seed]                             # graine : sa compatibilité est établie par `seedcheck`, pas par provenance
    seen, lines, ignored = set(), [], 0
    for source, number, row in read_rows(sources):
        if row is None or "crash" in row or any(f not in row for f in m["key_fields"]):
            ignored += 1                                            # incomplet / plantage : jamais « acquis », le cas sera recalculé
            continue
        k = key_of(m, row)
        if k in mine and k not in seen:
            seen.add(k)
            lines.append(json.dumps(row, default=float))
    Path(a.out).resolve().write_text("".join(l + "\n" for l in lines), encoding="utf-8")
    report = dict(shard=a.shard, shards=a.shards, expected=len(mine), already_acquired=len(lines), to_compute=len(mine) - len(lines), ignored_lines=ignored, rejected_sources=rejected)
    if a.report:
        Path(a.report).resolve().write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"lot {a.shard}/{a.shards} : {len(mine)} cas attendus, {len(lines)} déjà acquis, {len(mine) - len(lines)} à calculer, {ignored} lignes ignorées, {len(rejected)} sources rejetées")
    for r in rejected:
        print("AVERTISSEMENT: source rejetée :", json.dumps(r, ensure_ascii=False))


def valid_row(m, row):
    """Structure exigée (manifeste `row_required`) : tous ces champs, ou bien `identification_error` (cas inanalysable déclaré par le banc)."""
    required = m.get("row_required") or []
    return "identification_error" in row or all(f in row for f in required)


def cmd_verify(a):
    m = load_manifest(a.manifest)
    expected = canonical_keys(m, a.code)
    errors, content, count, crashes, policies, invalid = [], {}, {}, 0, set(), 0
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
        if not valid_row(m, row):
            invalid += 1
            errors.append(f"ligne de structure invalide : {source}:{number}")
        count[k] = count.get(k, 0) + 1
        digest = hashlib.sha256(json.dumps(row, sort_keys=True, default=float).encode()).hexdigest()
        content.setdefault(k, set()).add(digest)
        policies.add(json.dumps(row.get("policies"), sort_keys=True))
    exp = set(expected)
    missing, extra = sorted(exp - set(count)), sorted(set(count) - exp)
    duplicates = sorted(k for k, n in count.items() if n > 1)
    contradictory = sorted(k for k, d in content.items() if len(d) > 1)
    if missing:
        errors.append(f"{len(missing)} cas manquants (ex. {missing[:3]})")
    if extra:
        errors.append(f"{len(extra)} cas hors campagne (ex. {extra[:3]})")
    if duplicates:
        errors.append(f"{len(duplicates)} doublons dont {len(contradictory)} contradictoires (ex. {duplicates[:3]})")
    if len(policies) > 1:
        errors.append(f"politiques hétérogènes : {sorted(policies)}")
    want = expected_provenance(m, a.code)
    provenances = []
    for p in a.provenance or []:
        path = Path(p).resolve()
        if not path.exists():
            errors.append(f"provenance absente : {path}")
            continue
        prov = json.loads(path.read_text(encoding="utf-8"))
        provenances.append(prov)
        diff = compatible(want, prov)
        if diff:
            errors.append(f"provenance incompatible ({path}) : {diff}")
    if a.provenance is not None and a.min_provenances and len(provenances) < a.min_provenances:
        errors.append(f"{len(provenances)} provenances lues, {a.min_provenances} attendues (un lot sans trace de calcul)")
    report = dict(campaign=m["campaign"], expected=len(exp), distinct=len(count), missing=len(missing), extra=len(extra), duplicates=len(duplicates), contradictory=len(contradictory),
                  crashes=crashes, invalid_structure=invalid, policies=sorted(policies), provenances=len(provenances), code_commit=want["code_commit"], engine_tree=want["engine_tree"],
                  dependencies=want["dependencies"], python=want["python"], complete=not errors, errors=errors[:50])
    print(json.dumps({k: v for k, v in report.items() if k != "errors"}, ensure_ascii=False))
    for e in errors:
        print("ERREUR:", e)
    if a.report:
        Path(a.report).resolve().write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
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
    work, code, seed = Path(a.work).resolve(), Path(a.code).resolve(), Path(a.seed).resolve()
    work.mkdir(parents=True, exist_ok=True)
    problems = []
    seed_cfg = m["seed"]
    raw = gzip.open(seed, "rb").read() if seed.suffix == ".gz" else seed.read_bytes()
    if hashlib.sha256(raw).hexdigest() != seed_cfg["raw_sha256"]:
        problems.append("empreinte de la graine différente du manifeste")
    if len(raw.decode("utf-8").splitlines()) != seed_cfg["lines"]:
        problems.append("effectif de la graine différent du manifeste")
    rows = [r for _, _, r in read_rows([seed]) if r is not None]
    index = {key_of(m, r): r for r in rows}
    if len(index) != len(rows):
        problems.append("doublons dans la graine")
    sample = sorted(random.Random(m["seedcheck"]["seed"]).sample(sorted(index), min(m["seedcheck"]["count"], len(index))))
    keys_file, out = work / "seedcheck-keys.json", work / "seedcheck.jsonl"
    keys_file.write_text(json.dumps([list(k) for k in sample]), encoding="utf-8")
    out.unlink(missing_ok=True)
    runner = code / m["runner"]
    subprocess.run([sys.executable, str(runner), "--out", str(out), "--keys", str(keys_file), "--workers", str(a.workers), *m.get("runner_args", [])], check=True, cwd=str(runner.parent))
    fresh = {key_of(m, r): r for _, _, r in read_rows([out]) if r is not None}
    bad = []
    for k in sample:
        diffs = []
        if k not in fresh:
            diffs.append("non recalculé")
        else:
            compare(index[k], fresh[k], "", m["seedcheck"]["float_tolerance"], diffs)
        if diffs:
            bad.append(dict(key=list(k), differences=diffs[:5]))
    report = dict(campaign=m["campaign"], checked=len(sample), mismatches=len(bad), tolerance=m["seedcheck"]["float_tolerance"], problems=problems, detail=bad[:5],
                  provenance=expected_provenance(m, code), ok=not bad and not problems)
    if a.report:
        Path(a.report).resolve().write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"graine : {len(sample)} cas recalculés, {len(bad)} écarts, {len(problems)} problèmes")
    sys.exit(0 if report["ok"] else 1)


def cmd_freeze(a):
    rows = read_rows([a.rows])
    print(json.dumps(dict(file=Path(a.rows).name, sha256=sha256(a.rows), lines=len(rows), unreadable=sum(r is None for _, _, r in rows),
                          distinct=len({tuple(r[f] for f in a.key_fields.split(",")) for _, _, r in rows if r}))))


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    common = lambda s: (s.add_argument("--manifest", required=True), s.add_argument("--code", required=True))   # noqa: E731
    s = sub.add_parser("provenance"); common(s); s.add_argument("--shard", type=int, default=-1); s.add_argument("--shards", type=int, default=0); s.add_argument("--run-id", default=""); s.add_argument("--attempt", default=""); s.add_argument("--out", required=True); s.set_defaults(f=cmd_provenance)
    s = sub.add_parser("prepare"); common(s); s.add_argument("--shard", type=int, required=True); s.add_argument("--shards", type=int, required=True); s.add_argument("--out", required=True); s.add_argument("--report"); s.add_argument("--prev", nargs="*", default=[]); s.add_argument("--seed", action="append", default=[]); s.set_defaults(f=cmd_prepare)
    s = sub.add_parser("verify"); common(s); s.add_argument("--report"); s.add_argument("--provenance", nargs="*"); s.add_argument("--min-provenances", type=int, default=0); s.add_argument("--rows", nargs="+", required=True); s.set_defaults(f=cmd_verify)
    s = sub.add_parser("seedcheck"); common(s); s.add_argument("--seed", required=True); s.add_argument("--work", required=True); s.add_argument("--workers", type=int, default=2); s.add_argument("--report"); s.set_defaults(f=cmd_seedcheck)
    s = sub.add_parser("freeze"); s.add_argument("--key-fields", default="family,length,snr,index"); s.add_argument("rows"); s.set_defaults(f=cmd_freeze)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
