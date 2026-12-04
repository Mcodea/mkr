"""Tests déterministes de l'infrastructure de campagnes (sans calcul scientifique : banc `selftest_runner.py`)."""
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CAMPAIGN = [sys.executable, str(HERE / "campaign.py")]


def run(*args, cwd=None):
    return subprocess.run([*CAMPAIGN, *map(str, args)], capture_output=True, text=True, cwd=cwd)


class Infrastructure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        # « code épinglé » factice : dépôt git minimal contenant engine/requirements.txt et le banc de test
        code = cls.tmp / "code"
        (code / "engine").mkdir(parents=True)
        (code / "engine" / "requirements.txt").write_text("numpy==" + __import__("numpy").__version__ + "\n", encoding="utf-8")
        shutil.copy(HERE / "selftest_runner.py", code / "selftest_runner.py")
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        for c in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "x"]):
            subprocess.run(["git", "-C", str(code), *c], check=True, env=env)
        cls.code = code
        commit = subprocess.check_output(["git", "-C", str(code), "rev-parse", "HEAD"], text=True).strip()
        tree = subprocess.check_output(["git", "-C", str(code), "rev-parse", "HEAD:engine"], text=True).strip()
        cls.seed = cls.tmp / "seed.jsonl"
        subprocess.run([sys.executable, str(code / "selftest_runner.py"), "--out", str(cls.seed), "--shard", "0/4", "--delay", "0", "--workers", "2"], check=True)
        raw = cls.seed.read_bytes()
        import hashlib
        cls.manifest = cls.tmp / "m.json"
        cls.manifest.write_text(json.dumps(dict(campaign="selftest", code_commit=commit, engine_tree=tree, runner="selftest_runner.py", key_fields=["index"], row_required=["P0", "P1", "policies"],
                                                 shards=4, seed=dict(file=str(cls.seed), raw_sha256=hashlib.sha256(raw).hexdigest(), lines=len(raw.decode().splitlines())),
                                                 seedcheck=dict(seed=1, count=5, float_tolerance=1e-9))), encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def lots(self):
        """Calcule les 4 lots comme le workflow (provenance + prepare + calcul), depuis un répertoire de travail arbitraire."""
        out = {}
        for k in range(4):
            d = self.tmp / f"lot{k}"
            d.mkdir(exist_ok=True)
            self.assertEqual(run("provenance", "--manifest", self.manifest, "--code", self.code, "--shard", k, "--shards", 4, "--out", d / "provenance.json").returncode, 0)
            self.assertEqual(run("prepare", "--manifest", self.manifest, "--code", self.code, "--shard", k, "--shards", 4, "--out", d / "lot.jsonl", "--report", d / "prepare.json", "--seed", self.seed).returncode, 0)
            subprocess.run([sys.executable, str(self.code / "selftest_runner.py"), "--out", str(d / "lot.jsonl"), "--shard", f"{k}/4", "--delay", "0"], check=True)
            out[k] = d
        return out

    def verify(self, lots, *extra):
        return run("verify", "--manifest", self.manifest, "--code", self.code, "--provenance", *[d / "provenance.json" for d in lots.values()], "--min-provenances", 4, "--report", self.tmp / "v.json", *extra, "--rows", *[d / "lot.jsonl" for d in lots.values()])

    def test_complete_campaign_is_verified_and_seed_rows_are_reused_without_duplicates(self):
        lots = self.lots()
        r = self.verify(lots)
        self.assertEqual(r.returncode, 0, r.stdout)
        report = json.loads((self.tmp / "v.json").read_text(encoding="utf-8"))
        self.assertTrue(report["complete"])
        self.assertEqual((report["expected"], report["distinct"], report["duplicates"], report["missing"]), (64, 64, 0, 0))
        prepared = json.loads((lots[0] / "prepare.json").read_text(encoding="utf-8"))
        self.assertEqual((prepared["expected"], prepared["already_acquired"]), (16, 16))         # la graine couvre tout le lot 0

    def test_interruption_and_resume_compute_only_missing_cases_without_duplicate(self):
        d = self.tmp / "resume"
        d.mkdir(exist_ok=True)
        prov = d / "provenance.json"
        run("provenance", "--manifest", self.manifest, "--code", self.code, "--shard", 1, "--shards", 4, "--out", prov)
        lot = d / "lot.jsonl"
        lot.write_text("", encoding="utf-8")
        subprocess.run([sys.executable, str(self.code / "selftest_runner.py"), "--out", str(lot), "--shard", "1/4", "--delay", "0.2", "--max-seconds", "0.5", "--workers", "1"], check=True)
        part = len(lot.read_text(encoding="utf-8").splitlines())
        self.assertTrue(0 < part < 16, part)
        with lot.open("a", encoding="utf-8") as h:
            h.write('{"index": 5, "val')                                                         # ligne tronquée par une interruption brutale
        nxt = d / "next"
        nxt.mkdir(exist_ok=True)
        (nxt / "lot.jsonl").write_text(lot.read_text(encoding="utf-8"), encoding="utf-8")
        (nxt / "provenance.json").write_text(prov.read_text(encoding="utf-8"), encoding="utf-8")
        r = run("prepare", "--manifest", self.manifest, "--code", self.code, "--shard", 1, "--shards", 4, "--out", d / "resumed.jsonl", "--report", d / "p.json", "--prev", nxt, "--seed", self.seed)
        self.assertEqual(r.returncode, 0, r.stderr)
        report = json.loads((d / "p.json").read_text(encoding="utf-8"))
        self.assertEqual(report["already_acquired"], part)
        self.assertEqual(report["ignored_lines"], 1)                                             # la ligne tronquée n'est pas « acquise »
        subprocess.run([sys.executable, str(self.code / "selftest_runner.py"), "--out", str(d / "resumed.jsonl"), "--shard", "1/4", "--delay", "0"], check=True)
        keys = [json.loads(l)["index"] for l in (d / "resumed.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual((len(keys), len(set(keys))), (16, 16))

    def test_seed_and_previous_artifacts_are_combined_and_a_missing_seed_is_an_error(self):
        d = self.tmp / "combo"
        (d / "prev").mkdir(parents=True, exist_ok=True)
        run("provenance", "--manifest", self.manifest, "--code", self.code, "--shard", 0, "--shards", 4, "--out", d / "prev" / "provenance.json")
        first = self.seed.read_text(encoding="utf-8").splitlines()[:3]
        (d / "prev" / "lot.jsonl").write_text("\n".join(first) + "\n", encoding="utf-8")
        r = run("prepare", "--manifest", self.manifest, "--code", self.code, "--shard", 0, "--shards", 4, "--out", d / "lot.jsonl", "--report", d / "p.json", "--prev", d / "prev", "--seed", self.seed)
        self.assertEqual(r.returncode, 0, r.stderr)
        report = json.loads((d / "p.json").read_text(encoding="utf-8"))
        self.assertEqual((report["already_acquired"], report["to_compute"]), (16, 0))            # la graine complète les 3 lignes de l'artefact, sans doublon
        self.assertEqual(len((d / "lot.jsonl").read_text(encoding="utf-8").splitlines()), 16)
        r = run("prepare", "--manifest", self.manifest, "--code", self.code, "--shard", 0, "--shards", 4, "--out", d / "x.jsonl", "--seed", d / "absente.jsonl")
        self.assertNotEqual(r.returncode, 0)                                                      # une graine introuvable n'est jamais ignorée
        r = run("prepare", "--manifest", self.manifest, "--code", self.code, "--shard", 0, "--shards", 4, "--out", d / "y.jsonl", "--report", d / "py.json", "--prev", d / "vide")
        self.assertEqual(json.loads((d / "py.json").read_text(encoding="utf-8"))["rejected_sources"], [])           # dossier inexistant ou vide : premier lancement, pas une anomalie
        (d / "incomplet").mkdir(exist_ok=True)
        (d / "incomplet" / "provenance.json").write_text("{}", encoding="utf-8")
        run("prepare", "--manifest", self.manifest, "--code", self.code, "--shard", 0, "--shards", 4, "--out", d / "z.jsonl", "--report", d / "pz.json", "--prev", d / "incomplet")
        self.assertEqual(json.loads((d / "pz.json").read_text(encoding="utf-8"))["rejected_sources"][0]["reason"], "lot.jsonl absent")

    def test_incompatible_artifact_is_rejected_never_silently_reused(self):
        d = self.tmp / "incompat"
        (d / "prev").mkdir(parents=True, exist_ok=True)
        run("provenance", "--manifest", self.manifest, "--code", self.code, "--shard", 2, "--shards", 4, "--out", d / "prev" / "provenance.json")
        prov = json.loads((d / "prev" / "provenance.json").read_text(encoding="utf-8"))
        prov["engine_tree"] = "0" * 40                                                           # moteur différent
        (d / "prev" / "provenance.json").write_text(json.dumps(prov), encoding="utf-8")
        (d / "prev" / "lot.jsonl").write_text(json.dumps(dict(index=2, value=0.0, P0={}, P1={}, policies={})) + "\n", encoding="utf-8")
        r = run("prepare", "--manifest", self.manifest, "--code", self.code, "--shard", 2, "--shards", 4, "--out", d / "lot.jsonl", "--report", d / "p.json", "--prev", d / "prev")
        report = json.loads((d / "p.json").read_text(encoding="utf-8"))
        self.assertEqual(report["already_acquired"], 0)
        self.assertEqual(report["rejected_sources"][0]["fields"], ["engine_tree"])
        self.assertIn("AVERTISSEMENT", r.stdout)

    def test_verify_detects_missing_duplicate_contradictory_corrupt_and_crash(self):
        lots = self.lots()
        lines = (lots[3] / "lot.jsonl").read_text(encoding="utf-8").splitlines()
        cases = {
            "missing": lambda: (lots[3] / "lot.jsonl").write_text("\n".join(lines[1:]) + "\n", encoding="utf-8"),
            "duplicate": lambda: (lots[3] / "lot.jsonl").write_text("\n".join(lines + lines[:1]) + "\n", encoding="utf-8"),
            "contradictory": lambda: (lots[3] / "lot.jsonl").write_text("\n".join(lines + [json.dumps({**json.loads(lines[0]), "value": 9.9})]) + "\n", encoding="utf-8"),
            "corrupt": lambda: (lots[3] / "lot.jsonl").write_text("\n".join(lines + ['{"index": 3, "va']) + "\n", encoding="utf-8"),
            "crash": lambda: (lots[3] / "lot.jsonl").write_text("\n".join(lines + [json.dumps(dict(index=3, crash="boom"))]) + "\n", encoding="utf-8"),
            "structure": lambda: (lots[3] / "lot.jsonl").write_text("\n".join(lines[1:] + [json.dumps(dict(index=json.loads(lines[0])["index"], value=1.0))]) + "\n", encoding="utf-8"),
        }
        try:
            for name, mutate in cases.items():
                (lots[3] / "lot.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
                mutate()
                r = self.verify(lots)
                self.assertEqual(r.returncode, 1, name)
                self.assertIn("ERREUR", r.stdout, name)
            report = json.loads((self.tmp / "v.json").read_text(encoding="utf-8"))
            self.assertFalse(report["complete"])
        finally:
            (lots[3] / "lot.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.assertEqual(self.verify(lots).returncode, 0)

    def test_verify_requires_a_compatible_provenance_for_every_lot(self):
        lots = self.lots()
        (lots[2] / "provenance.json").unlink()
        self.assertEqual(self.verify(lots).returncode, 1)
        run("provenance", "--manifest", self.manifest, "--code", self.code, "--shard", 2, "--shards", 4, "--out", lots[2] / "provenance.json")
        prov = json.loads((lots[2] / "provenance.json").read_text(encoding="utf-8"))
        prov["dependencies"]["numpy"] = "0.0.1"
        (lots[2] / "provenance.json").write_text(json.dumps(prov), encoding="utf-8")
        self.assertEqual(self.verify(lots).returncode, 1)
        run("provenance", "--manifest", self.manifest, "--code", self.code, "--shard", 2, "--shards", 4, "--out", lots[2] / "provenance.json")
        self.assertEqual(self.verify(lots).returncode, 0)

    def test_seedcheck_works_with_relative_paths_from_any_directory_and_detects_tampering(self):
        work = self.tmp / "sw"
        r = run("seedcheck", "--manifest", os.path.relpath(self.manifest, self.tmp), "--code", "code", "--seed", "seed.jsonl", "--work", "sw", "--report", "sc.json", "--workers", "1", cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        report = json.loads((self.tmp / "sc.json").read_text(encoding="utf-8"))                  # JSON pur, séparé des journaux
        self.assertEqual((report["ok"], report["mismatches"], report["checked"]), (True, 0, 5))
        tampered = self.tmp / "seed2.jsonl"
        rows = [json.loads(l) for l in self.seed.read_text(encoding="utf-8").splitlines()]
        rows[0]["value"] += 1e-3
        tampered.write_text("".join(json.dumps(x) + "\n" for x in rows), encoding="utf-8")
        m = json.loads(self.manifest.read_text(encoding="utf-8"))
        m["seed"]["raw_sha256"] = __import__("hashlib").sha256(tampered.read_bytes()).hexdigest()
        m["seedcheck"]["count"] = len(rows)                                                        # échantillon = toute la graine
        alt = self.tmp / "m2.json"
        alt.write_text(json.dumps(m), encoding="utf-8")
        r = run("seedcheck", "--manifest", alt, "--code", self.code, "--seed", tampered, "--work", self.tmp / "sw2", "--report", self.tmp / "sc2.json", "--workers", "1")
        self.assertEqual(r.returncode, 1)
        self.assertGreaterEqual(json.loads((self.tmp / "sc2.json").read_text(encoding="utf-8"))["mismatches"], 1)
        r = run("seedcheck", "--manifest", self.manifest, "--code", self.code, "--seed", tampered, "--work", self.tmp / "sw3", "--report", self.tmp / "sc3.json", "--workers", "1")
        self.assertEqual(r.returncode, 1)                                                          # empreinte différente du manifeste


if __name__ == "__main__":
    unittest.main()
