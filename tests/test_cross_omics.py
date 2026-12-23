"""Offline checks from an isolated copy, without sibling skills or analysis packages."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "skills/cross-omics-analysis"


class CrossOmicsSkill(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.dir = Path(td.name)
        shutil.copytree(SOURCE, self.dir / "package")
        self.cli = self.dir / "package/scripts/cross_omics.py"

    def call(self, *args):
        return subprocess.run(
            [sys.executable, str(self.cli), *map(str, args)],
            cwd=self.dir,
            env={**os.environ, "CROSSOMICS_TEMPLATES": str(self.dir / "absent")},
            capture_output=True,
            text=True,
        )

    def test_untrusted_directory_and_incompatible_handoff(self):
        root = self.dir / "backend"
        (root / "crossomics").mkdir(parents=True)
        (root / "crossomics/__main__.py").write_text("raise RuntimeError('unexpected execution')")
        (root / "backend.json").write_text('{"schema":"cross-omics-backend/v1","protein":"future"}')
        x = self.call("discover", "--backend", root)
        self.assertNotEqual(x.returncode, 0)
        self.assertIn("compatible", x.stderr)
        self.assertNotIn("unexpected execution", x.stderr)

    def test_no_implicit_install(self):
        x = self.call("discover")
        self.assertNotEqual(x.returncode, 0)
        self.assertIn("compatible", x.stderr)
        self.assertFalse((self.dir / "absent").exists())

    def test_immutable_result(self):
        out = self.dir / "existing"
        out.mkdir()
        (out / "keep").write_text("prior study")
        x = self.call("run", "config.json", out)
        self.assertNotEqual(x.returncode, 0)
        self.assertIn("fresh", x.stderr)
        self.assertEqual((out / "keep").read_text(), "prior study")

    def test_isolated_usage(self):
        x = self.call("--help")
        self.assertEqual(x.returncode, 0, x.stderr)
        self.assertIn("audit", x.stdout)
