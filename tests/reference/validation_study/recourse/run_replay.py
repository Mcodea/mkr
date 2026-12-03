"""Rejeu F15 (protocole-rejeu-politiques-adoptees-F15.md, figé avant ce code) : exécute un banc d'étude ORIGINAL, inchangé, sous les politiques ADOPTÉES du moteur, sur des indices décalés
(+ OFFSET, 40 000 par défaut). Aucun critère n'est ici : les analyseurs d'origine évaluent les critères figés.
  python run_replay.py run_profile_ipdt --out w8ipdt2_replay.jsonl [--offset 40000] [-- <arguments du banc, ex. --f7>]
Chaque ligne reçoit `policies` (politiques réellement actives dans le processus de calcul) et `replayOffset`."""
import argparse
import re
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parents[3] / "engine"))

import fopdt  # noqa: E402
import validation_gate  # noqa: E402

LITERAL_STARTS = ((r"\(23000, 150\)", 23000, "({}, 150)"), (r"start = 13000 if", 13000, "start = {} if"))


POLICY = "adopted"                                                  # "historical" : bras témoin de l'addendum 1 du protocole F15


def adopt_policies():
    if POLICY == "historical":
        fopdt.COLORED_NOISE_POLICY = "white"
        validation_gate.NOISE_AWARE_RESIDUALS = False
        return
    fopdt.COLORED_NOISE_POLICY = "effective_dof"
    validation_gate.NOISE_AWARE_RESIDUALS = True
    assert fopdt.COLORED_NOISE_POLICY == "effective_dof" and validation_gate.NOISE_AWARE_RESIDUALS is True


def load(name, offset):
    path = HERE / f"{name}.py"
    source = path.read_text(encoding="utf-8")
    shifted, count = re.subn(r"^START, COUNT = (\d+), (\d+)", lambda m: f"START, COUNT = {int(m[1]) + offset}, {m[2]}", source, flags=re.M)
    for pattern, base, template in LITERAL_STARTS:
        shifted, n = re.subn(pattern, template.format(base + offset), shifted)
        count += n
    if count == 0:
        raise SystemExit(f"{name}: aucun indice de départ à décaler : rejeu refusé (il réutiliserait les cas d'origine)")
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    exec(compile(shifted, str(path), "exec"), module.__dict__)          # noqa: S102 - banc d'étude du dépôt, code lu et inchangé hormis l'indice de départ
    return module


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("bench")
    parser.add_argument("--offset", type=int, default=40000)
    parser.add_argument("--policies", choices=("adopted", "historical"), default="adopted")
    options, rest = parser.parse_known_args()
    global POLICY
    POLICY = options.policies
    bench = load(options.bench, options.offset)
    adopt_policies()
    original = bench.job

    def job(args):
        adopt_policies()                                                # dans le processus de calcul
        row = original(args)
        if isinstance(row, dict):
            row["policies"] = dict(coloredNoise=fopdt.COLORED_NOISE_POLICY, noiseAwareResiduals=validation_gate.NOISE_AWARE_RESIDUALS)
            row["replayOffset"] = options.offset
        return row

    job.__module__, job.__qualname__ = options.bench, "job"
    bench.job = job
    sys.argv = [options.bench] + [a for a in rest if a != "--"]
    bench.main()


if __name__ == "__main__":
    main()
