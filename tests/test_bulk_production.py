"""Regression checks for the local release and fail-closed General runner."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/bulk-rnaseq-analysis/scripts"
sys.path.insert(0, str(SCRIPTS))
import backend_lock as locks
import preflight
import run_general


class Production(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory(prefix="general release ")
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.backend = self.root / "backend"
        items = ("templates/General/pipeline.R", "templates/General/config.R",
                 "templates/General/run_analysis.R", "tools/locked_general.R", "tools/bulk_handoff.py",
                 "tools/export_results.R", "RNAseq_lib/general_workflow.R", "RNAseq_lib/design_utils.R",
                 "reports/analysis_report.Rmd", "environment/renv.lock")
        for item in items:
            f = self.backend / item
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("fixture\n")
        (self.backend / "private.tsv").write_text("do not copy\n")

    def test_local_release_is_external_exact_and_independent_of_worktree(self):
        cache = self.root / "cache"
        doc, release = locks.freeze("rnaseq-templates", self.backend, cache)
        self.assertNotIn(str(self.root),json.dumps(doc))
        self.assertFalse((release / "private.tsv").exists())
        path = self.root / "backend.lock.json"
        locks.write_lock(path,doc)
        with self.assertRaises(locks.BackendLockError):
            locks.write_lock(path,doc)
        self.assertEqual(locks.read_lock(path),doc)
        (self.backend / "RNAseq_lib/design_utils.R").write_text("updated")
        self.assertEqual(locks.verify_checkout(doc,release)["status"],"verified")
        with self.assertRaises(locks.BackendLockError):
            locks.verify_checkout(doc,self.backend)
        new_doc, _ = locks.freeze("rnaseq-templates",self.backend,cache)
        self.assertNotEqual(new_doc["revision"],doc["revision"])
        with self.assertRaises(locks.BackendLockError):
            locks.validate_lock({**doc, "revision":new_doc["revision"]})
        extra = release / "extra.R"
        extra.write_text("extra")
        with self.assertRaises(locks.BackendLockError):
            locks.verify_checkout(doc,release)
        extra.unlink()
        (release / "RNAseq_lib/design_utils.R").write_text("drifted")
        with self.assertRaises(locks.BackendLockError):
            locks.verify_checkout(doc,release)

    def test_finder_metadata_is_inert_but_other_untracked_files_are_not(self):
        cache = self.root / "cache"
        doc, release = locks.freeze("rnaseq-templates", self.backend, cache)
        for folder in (release, release / "templates/General"):
            (folder / ".DS_Store").write_bytes(b"finder metadata")
        self.assertEqual(locks.verify_checkout(doc, release)["status"], "verified")
        self.assertEqual(locks.materialize_lock(doc, cache)["status"], "reused")
        self.assertEqual(locks.freeze("rnaseq-templates", self.backend, cache), (doc, release))
        self.assertEqual((release / ".DS_Store").read_bytes(), b"finder metadata")
        for name in (".DS_Store.bak", "._script.R", ".Rprofile", "extra.R"):
            extra = release / name
            extra.write_text("unexpected")
            with self.assertRaises(locks.BackendLockError):
                locks.verify_checkout(doc, release)
            extra.unlink()
        (release / "tools/bulk_handoff.py").unlink()
        with self.assertRaises(locks.BackendLockError):
            locks.verify_checkout(doc, release)

    def test_finder_exception_does_not_follow_links_or_directories(self):
        doc, release = locks.freeze("rnaseq-templates", self.backend, self.root / "cache")
        unexpected = release / ".DS_Store"
        unexpected.symlink_to(self.backend / "private.tsv")
        with self.assertRaises(locks.BackendLockError):
            locks.verify_checkout(doc, release)
        unexpected.unlink()
        unexpected.mkdir()
        with self.assertRaises(locks.BackendLockError):
            locks.verify_checkout(doc, release)

    def test_release_rejects_links_and_nested_cache(self):
        with self.assertRaises(locks.BackendLockError):
            locks.freeze("rnaseq-templates",self.backend,self.backend/"cache")
        (self.backend / "RNAseq_lib/leak.R").symlink_to(self.backend / "private.tsv")
        with self.assertRaises(locks.BackendLockError):
            locks.freeze("rnaseq-templates",self.backend,self.root/"cache")

    def test_unreviewed_interaction_is_never_additive(self):
        caps = preflight.read_json(preflight.DEFAULT_CAPS)
        spec = dict(backend="rnaseq-templates", task="deg", input_scale="raw-counts",
                    design={"formula":"~condition*arm"}, claim_class="exploratory", inputs={})
        self.assertEqual(preflight.evaluate(spec,caps)["verdict"],"blocked")
        spec["workflow"] = {"entry_interface":"general-shared-stages","comparison_names":["delta"],
                            "requested_modules":["qc","deg"]}
        spec["design"].update(interaction=True,modifier="arm",weights={"delta":{"A":1,"B":-1}},
                              interaction_lrt=True)
        self.assertEqual(preflight.evaluate(spec,caps)["verdict"],"compatible")
        spec["design"]["weights"]={"delta":{"A":1,"B":1}}
        self.assertEqual(preflight.evaluate(spec,caps)["verdict"],"blocked")

    def test_automatic_run_refuses_planning_or_unverified_records(self):
        spec=self.root/"spec.json"
        spec.write_text("{}")
        for flag in [False,True]:
            record=self.root/"readiness.json"
            record.write_text(json.dumps({"mode":"audit","verdict":{"execution_ready":flag}}))
            cmd=[sys.executable,str(SCRIPTS/"run_general.py"),"--project",str(self.root),
                 "--spec",str(spec),"--readiness",str(record),"--run-id","bulk-rnaseq__test"]
            rc=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(rc.returncode,3)
            self.assertIn("execute",rc.stderr)
            self.assertFalse((self.root/"analysis").exists())
            self.assertFalse((self.root/"results").exists())

    def test_locked_audit_requires_requested_tables_and_report(self):
        spec=dict(workflow=dict(comparison_names=["effect"],requested_modules=["qc","deg","report"]),
                  design=dict(contrast=["treated","control"]))
        table=self.root/"1-DEG/all_genes/DESeq2_all_genes_effect.csv"
        table.parent.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError,"Wald"):
            run_general.check_outputs(self.root,spec)
        table.write_text("feature_id,log2FoldChange_raw,pvalue,padj\ngene1,1,0.2,0.3\n")
        with self.assertRaisesRegex(ValueError,"report"):
            run_general.check_outputs(self.root,spec)
        (self.root/"RNAseq_report.html").write_text("<html>report</html>")
        run_general.check_outputs(self.root,spec)
        table.write_text(table.read_text()+"gene1,0.3,0.8,0.9\n")
        with self.assertRaisesRegex(ValueError,"Wald"):
            run_general.check_outputs(self.root,spec)
