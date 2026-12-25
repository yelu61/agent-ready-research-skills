"""Local TCGA releases use runtime contents, independent of Git and cohorts."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/bulk-rnaseq-analysis/scripts"
sys.path.insert(0, str(SCRIPTS))
import backend_lock as locks


class TcgaRelease(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="tcga fixture ")
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root = base / "study"
        self.cache = base / "releases"
        self.output = base / "backend.lock.json"
        self.toolkit = self.root / "tcga_toolkit"
        for item in ("VERSION", "adapters/python/survival.py", "references/task_index.md",
                     "specs/README.md", "templates/audit_tcga.json", "templates/example_signature.tsv",
                     "templates/example.txt", "tests/private.py", "scripts/log.tsv",
                     "adapters/python/__pycache__/module.pyc"):
            f = self.toolkit / item
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("0.5.0\n" if item == "VERSION" else "fixture\n")
        for name in ("run_task", "common", "registry", "cohort", "inputs", "risk_core",
                     "survival_core", "run_provenance", "task_audit_data", "validate_config",
                     "list_tasks"):
            (self.toolkit / "scripts" / (name + ".R")).write_text("fixture\n")
        for name in ("tcga_runs", "0-Data", "1-Input", "GDCdata", ".tcga_cache"):
            folder = self.root / name
            folder.mkdir()
            (folder / "data.tsv").write_text("private\n")

    def test_release_only_contains_code_contracts_and_templates(self):
        doc, release = locks.freeze("tcga-toolkit", self.root, self.cache)
        self.assertEqual(locks.verify_checkout(doc, release)["status"], "verified")
        self.assertEqual(locks.materialize_lock(doc, self.cache)["status"], "reused")
        self.assertTrue(all(k.startswith("tcga_toolkit/") for k in doc["files"]))
        self.assertFalse(any(k.endswith((".pyc", "log.tsv", "private.py")) for k in doc["files"]))
        for name in ("VERSION", "specs/README.md", "adapters/python/survival.py",
                     "templates/audit_tcga.json", "templates/example_signature.tsv",
                     "templates/example.txt", "scripts/task_audit_data.R"):
            self.assertIn("tcga_toolkit/" + name, doc["files"])
        self.assertNotIn(str(self.root), json.dumps(doc))
        # No automatic fallback from a failed v1 Git lock.
        with self.assertRaises(locks.BackendLockError):
            locks.build_lock("tcga-toolkit", self.root)
        (release / "tcga_toolkit/VERSION").write_text("0.5.1\n")
        with self.assertRaises(locks.BackendLockError):
            locks.verify_checkout(doc, release)

    def test_source_comparison_also_verifies_strict_release(self):
        doc, release = locks.freeze("tcga-toolkit", self.root, self.cache)
        locks.write_lock(self.output, doc)
        def verify():
            return subprocess.run([sys.executable, str(SCRIPTS / "backend_lock.py"),
                                   "verify", "--lock", str(self.output), "--root", str(release),
                                   "--tcga-source", str(self.root), "--json"],
                                  text=True, capture_output=True)
        (self.root / "0-Data/data.tsv").write_text("other cohort")
        result = verify()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["tcga_source"], "matched")
        extra = self.toolkit / "scripts/task_new.R"
        extra.write_text("new")
        self.assertEqual(verify().returncode, 4)
        extra.unlink()
        (release / "unexpected.py").write_text("new")
        self.assertEqual(verify().returncode, 4)
        (release / "unexpected.py").unlink()
        (self.toolkit / "scripts/risk_core.R").write_text("change")
        self.assertEqual(verify().returncode, 4)
        self.assertNotEqual(locks.freeze("tcga-toolkit", self.root, self.cache)[0]["revision"],
                            doc["revision"])

    def test_missing_module_or_link_cannot_be_locked(self):
        module = self.toolkit / "scripts/inputs.R"
        module.unlink()
        with self.assertRaisesRegex(locks.BackendLockError, "Incomplete"):
            locks.freeze("tcga-toolkit", self.root, self.cache)
        module.symlink_to(self.root / "0-Data/data.tsv")
        with self.assertRaisesRegex(locks.BackendLockError, "regular file"):
            locks.freeze("tcga-toolkit", self.root, self.cache)


if __name__ == "__main__":
    unittest.main()
