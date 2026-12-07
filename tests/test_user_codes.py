"""Aucun code technique publié par le moteur dans `warnings` / `reasons` ne peut atteindre l'écran sans phrase lisible (mandat de finalisation, lot UI-1).
Un code est couvert s'il a un texte `code.<id>` (français ET anglais) ou s'il est traité par une table de traduction de l'interface (`"<id>" =>`).
Les codes réservés à la couche d'entrée (erreurs de contrat levées avant tout résultat) sont listés dans EXEMPT avec leur justification."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE, SRC = ROOT / "engine", ROOT / "src"

# Codes de contrat d'entrée ou internes qui ne sont jamais publiés dans `warnings`/`reasons` affichés (erreurs levées avant tout résultat, gérées par le gestionnaire d'erreurs de l'interface).
EXEMPT_PREFIXES = ()
# closed_loop.py : identification en boucle fermée, étude seulement (aucune consommation côté C#, voir CONTINUITE).
EXEMPT = {"closed_loop_experimental", "dispersion_gain", "dispersion_tau", "validated_on_simulation_only","invalid_request", "ambiguous_local_time", "nonexistent_local_time", "broida_not_established", "cyclic_task_inoperative", "derivative_action", "tag_or_unit"}

LIST_PATTERN = re.compile(r"(?:warnings|reasons|advice|cause|notes)\s*(?:=|\+=)\s*\[([^\]]*)\]")
APPEND_PATTERN = re.compile(r"(?:warnings|reasons|rejection|notes)\w*\.(?:append|add)\(\s*f?\"([a-z][a-z0-9_]+)(?::|\")")
REASON_KEYWORD = re.compile(r"\breason\s*=\s*f?\"([a-z][a-z0-9_]+)(?::|\")")
LITERAL = re.compile(r"\"([a-z][a-z0-9]*(?:_[a-z0-9]+)+)(?::[^\"]*)?\"")


def engine_codes():
    found = {}
    for path in sorted(ENGINE.glob("*.py")):
        if path.name.startswith("test_"):
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip().startswith("#"):
                continue
            for match in LIST_PATTERN.finditer(line):
                for code in LITERAL.findall(match[1]):
                    found.setdefault(code, f"{path.name}:{number}")
            for pattern in (APPEND_PATTERN, REASON_KEYWORD):
                for code in pattern.findall(line):
                    if "_" in code:
                        found.setdefault(code, f"{path.name}:{number}")
    return found


def texts(language):
    merged = {}
    for path in (SRC / "Mkr.Core" / "Texts").glob(f"*.{language}.json"):
        merged.update(json.loads(path.read_text(encoding="utf-8")))
    return merged


def switch_codes():
    codes = set()
    for path in list((SRC / "Mkr.Desktop").glob("*.cs")) + list((SRC / "Mkr.Core").glob("*.cs")) + list((SRC / "Mkr.Infrastructure").glob("*.cs")):
        codes |= set(re.findall(r"\"([a-z][a-z0-9_]+)\"\s*=>", path.read_text(encoding="utf-8")))
        codes |= set(re.findall(r"case \"([a-z][a-z0-9_]+)\"", path.read_text(encoding="utf-8")))
        codes |= set(re.findall(r"(?:Contains|==|StartsWith)\(?\s*\"([a-z][a-z0-9_]+)\"", path.read_text(encoding="utf-8")))
    return codes


class UserCodes(unittest.TestCase):
    def test_every_published_code_has_a_readable_text(self):
        french, english, switches = texts("fr"), texts("en"), switch_codes()
        missing = []
        for code, where in sorted(engine_codes().items()):
            if code.startswith("performance_simulation_failed_"):        # même normalisation que UserCodes.Base : le suffixe dit quel réglage
                code = "performance_simulation_failed"
            if code in EXEMPT or code.startswith(EXEMPT_PREFIXES):
                continue
            keyed = any(re.search(rf"(?:^|[._]){re.escape(code)}$", key) for key in french) and any(re.search(rf"(?:^|[._]){re.escape(code)}$", key) for key in english)
            covered = (f"code.{code}" in french and f"code.{code}" in english) or code in switches or keyed
            if not covered:
                missing.append(f"{code} ({where})")
        self.assertEqual(missing, [], "codes du moteur sans texte lisible : ajouter `code.<id>` (fr + en) dans Texts/misc.*.json")

    def test_texts_never_show_a_snake_case_identifier(self):
        for language in ("fr", "en"):
            leaks = [key for key, text in texts(language).items() if key.startswith("code.") and key != "code.unknown" and re.search(r"\b[a-z]+_[a-z_]+\b", text)]
            self.assertEqual(leaks, [], language)


if __name__ == "__main__":
    unittest.main()
