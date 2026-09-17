"""Regression tests for explicit, panel-independent result publication."""
import csv
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/manage-research-project/scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("manage_results_under_test", SCRIPTS / "manage_results.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class ResultLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.artifacts, self.runs = [], []
        self.add_artifact("INPUT", "data/counts.tsv", "counts", "")
        self.add_run("RNA", "analysis/runs/RNA", "backend:rnaseq-templates/general", "INPUT")
        self.add_run("TCGA", "tcga_runs/TCGA", "backend:tcga-toolkit/task", "RNA-OUT")
        self.add_run("UNUSED", "tcga_runs/UNUSED", "backend:tcga-toolkit/task", "INPUT")
        self.write_registries()

    def tearDown(self):
        self.temp.cleanup()

    def add_artifact(self, aid, relative, content, rid, parent=""):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        fields, _ = m.read_registry(self.root, "ARTIFACTS.tsv")
        row = dict.fromkeys(fields, "")
        row.update(artifact_id=aid, analysis_id=rid or "inputs", path=relative, run_id=rid,
            parent_artifact_ids=parent, sha256=m.sha256_regular_file(path)[0], size_bytes=str(path.stat().st_size))
        self.artifacts.append(row)

    def add_run(self, rid, directory, entry, parent):
        self.add_artifact(rid + "-OUT", directory + "/plot.pdf", "figure " + rid, rid, parent)
        config = self.root / directory / "config.json"
        config.write_text('{"model":"prespecified"}')
        fields, _ = m.read_registry(self.root, "RUNS.tsv")
        row = dict.fromkeys(fields, "")
        row.update(run_id=rid, analysis_id=rid, execution_status="completed", exit_code="0",
            entry_point=entry, input_artifact_ids=parent, output_artifact_ids=rid + "-OUT",
            config_path=config.relative_to(self.root).as_posix(), config_sha256=m.sha256_regular_file(config)[0])
        self.runs.append(row)

    def write_registries(self):
        (self.root / "provenance").mkdir(exist_ok=True)
        for name, rows in (("ARTIFACTS.tsv", self.artifacts), ("RUNS.tsv", self.runs)):
            fields, _ = m.read_registry(self.root, name)
            with (self.root / "provenance" / name).open("w") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t", lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)

    def selection(self, aid="RNA-OUT", destination="主要比较/差异表达.pdf"):
        return {"schema_version": m.SCHEMA, "items": [{"artifact_id": aid,
            "destination": destination, "collection": "自由专题", "label": "可选名称"}]}

    def publish(self, selection=None):
        return m.publish(self.root, selection or self.selection(), True)

    def test_dry_run_does_not_create_or_change_files(self):
        before = m.fingerprints(self.root)
        result = m.publish(self.root, self.selection())
        self.assertEqual(result["status"], "planned")
        self.assertEqual(before, m.fingerprints(self.root))

    def test_update_and_rollback_preserve_manual_files(self):
        manual = self.root / "results/notes/interpretation.md"
        manual.parent.mkdir(parents=True)
        manual.write_text("manual interpretation")
        self.publish()
        self.publish(self.selection("TCGA-OUT", "验证/public.pdf"))
        manual.write_text("later manual interpretation")
        self.assertFalse((self.root / "results/主要比较/差异表达.pdf").exists())
        self.assertEqual(m.publish(self.root, None, True, rollback=True)["status"], "rolled_back")
        self.assertEqual((self.root / "results/主要比较/差异表达.pdf").read_text(), "figure RNA")
        self.assertFalse((self.root / "results/验证/public.pdf").exists())
        self.assertEqual(manual.read_text(), "later manual interpretation")
        self.assertEqual([p.name for p in (self.root / m.STATE).iterdir()], ["previous"])

    def test_same_selection_is_idempotent(self):
        self.publish()
        before = m.fingerprints(self.root)
        self.assertEqual(self.publish()["status"], "unchanged")
        self.assertEqual(before, m.fingerprints(self.root))
        self.assertFalse((self.root / m.STATE / "previous").exists())

    def test_release_is_portable_and_immutable(self):
        self.publish(self.selection("TCGA-OUT", "public.pdf"))
        m.release(self.root, "submission", True)
        with tempfile.TemporaryDirectory() as detached:
            shutil.copytree(self.root / "releases/submission", Path(detached) / "bundle")
            shutil.rmtree(self.root / "analysis")
            shutil.rmtree(self.root / "tcga_runs")
            document = m.read_bundle(Path(detached) / "bundle")
            self.assertEqual({r["run_id"] for r in document["runs"]}, {"RNA", "TCGA"})
            self.assertEqual(len(document["metadata_files"]), 2)
            self.assertEqual(document["scientific_readiness"], "not_assessed")
        # Existing release name cannot be rebound even when results are valid.
        manifest = m.read_bundle(self.root / "results")
        manifest["items"][0]["label"] = "changed label"
        manifest["manifest_sha256"] = m.digest({k: v for k, v in manifest.items() if k != "manifest_sha256"})
        m.write_json(self.root / "results" / m.MANIFEST, manifest)
        with self.assertRaisesRegex(m.ContractError, "immutable"):
            m.release(self.root, "submission", True)

    def test_source_tamper_rejected_before_any_publication(self):
        (self.root / "analysis/runs/RNA/plot.pdf").write_text("changed")
        with self.assertRaisesRegex(m.ContractError, "Checksum"):
            self.publish()
        self.assertFalse((self.root / "results").exists())

    def test_ancestor_source_tamper_rejected(self):
        (self.root / "data/counts.tsv").write_text("different counts")
        with self.assertRaisesRegex(m.ContractError, "Checksum"):
            self.publish(self.selection("TCGA-OUT", "public.pdf"))

    def test_managed_tamper_does_not_destroy_manual_edit(self):
        self.publish()
        path = self.root / "results/主要比较/差异表达.pdf"
        path.write_text("manual edit to managed figure")
        with self.assertRaisesRegex(m.ContractError, "Checksum"):
            self.publish(self.selection("TCGA-OUT", "public.pdf"))
        self.assertEqual(path.read_text(), "manual edit to managed figure")

    def test_unmanaged_collision_and_case_alias_rejected(self):
        path = self.root / "results/Some.PDF"
        path.parent.mkdir()
        path.write_text("manual")
        with self.assertRaisesRegex(m.ContractError, "collision"):
            self.publish(self.selection(destination="some.pdf"))
        self.assertEqual(path.read_text(), "manual")

    def test_traversal_absolute_backslash_and_control_paths_rejected(self):
        for bad in ("../escape.pdf", "/escape.pdf", "C:\\escape.pdf", "a\\b.pdf", "./plot.pdf", ".", m.MANIFEST, m.META + "/manual.pdf"):
            with self.subTest(bad=bad), self.assertRaises(m.ContractError):
                self.publish(self.selection(destination=bad))

    def test_overlapping_selected_destinations_rejected(self):
        document = self.selection(destination="topic")
        document["items"].append({"artifact_id": "TCGA-OUT", "destination": "topic/plot.pdf"})
        with self.assertRaisesRegex(m.ContractError, "overlap"):
            self.publish(document)

    def test_symlink_in_current_and_source_rejected(self):
        (self.root / "results").mkdir()
        (self.root / "results/link").symlink_to(self.root / "data", target_is_directory=True)
        with self.assertRaisesRegex(m.ContractError, "symlink"):
            self.publish()
        (self.root / "results/link").unlink()
        source = self.root / "analysis/runs/RNA/plot.pdf"
        source.unlink()
        source.symlink_to(self.root / "data/counts.tsv")
        with self.assertRaisesRegex(m.ContractError, "Symlink"):
            self.publish()

    def test_failed_run_cannot_be_selected(self):
        self.runs[0]["execution_status"] = "failed"
        self.write_registries()
        with self.assertRaisesRegex(m.ContractError, "successful"):
            self.publish()

    def test_multiple_backends_and_ancestor_archive_protection(self):
        selection = self.selection("TCGA-OUT", "public.pdf")
        selection["items"].append({"artifact_id": "RNA-OUT", "destination": "local/plot.pdf"})
        self.publish(selection)
        m.release(self.root, "milestone", True)
        self.publish(self.selection("UNUSED-OUT", "new.pdf"))
        plan = m.archive_plan(self.root)
        self.assertEqual(set(plan["protected_run_ids"]), {"RNA", "TCGA", "UNUSED"})
        self.assertEqual(plan["candidate_native_directories"], [])
        self.assertEqual(plan["deleted_files"], 0)

    def test_archive_plan_identifies_only_unreferenced_registered_runs(self):
        self.publish(self.selection("TCGA-OUT", "public.pdf"))
        (self.root / "tcga_runs/UNREGISTERED").mkdir()
        plan = m.archive_plan(self.root)
        self.assertEqual(plan["candidate_native_directories"], ["tcga_runs/UNUSED"])
        self.assertEqual(set(plan["protected_native_directories"]), {"analysis/runs/RNA", "tcga_runs/TCGA"})
        self.assertTrue((self.root / "tcga_runs/UNUSED").exists())

    def test_registry_rows_never_mutated(self):
        before = {p.name: p.read_bytes() for p in (self.root / "provenance").glob("*.tsv")}
        self.publish()
        m.release(self.root, "review", True)
        m.archive_plan(self.root)
        self.assertEqual(before, {p.name: p.read_bytes() for p in (self.root / "provenance").glob("*.tsv")})

    def test_existing_map_results_root_is_used(self):
        m.write_json(self.root / "PROJECT_MAP.json", {"schema_version": "research-project-map/v1",
            "docs_root": "notes", "source_roots": ["workflow"], "raw_roots": ["data"],
            "run_root": "analysis/runs", "results_root": "deliverables"})
        self.publish()
        self.assertTrue((self.root / "deliverables" / m.MANIFEST).exists())
        self.assertFalse((self.root / "results").exists())

    def test_concurrent_manual_change_aborts_before_swap(self):
        self.publish()
        manual = self.root / "results/note.md"
        manual.write_text("before")
        original = m.build_stage
        def change_during_stage(*args):
            original(*args)
            manual.write_text("concurrent edit")
        with patch.object(m, "build_stage", side_effect=change_during_stage):
            with self.assertRaisesRegex(m.ContractError, "changed during staging"):
                self.publish(self.selection("TCGA-OUT", "public.pdf"))
        self.assertEqual(manual.read_text(), "concurrent edit")
        self.assertTrue((self.root / "results/主要比较/差异表达.pdf").exists())

    def test_untracked_previous_snapshot_files_are_not_deleted(self):
        self.publish()
        self.publish(self.selection("TCGA-OUT", "public.pdf"))
        manual = self.root / m.STATE / "previous/note.md"
        manual.write_text("keep")
        with self.assertRaisesRegex(m.ContractError, "untracked"):
            self.publish(self.selection("UNUSED-OUT", "next.pdf"))
        self.assertEqual(manual.read_text(), "keep")

    def test_cli_default_dry_run_and_apply(self):
        m.write_json(self.root / "selection.json", self.selection())
        command = [sys.executable, str(SCRIPTS / "manage_results.py"), str(self.root), "publish", "--selection", "selection.json"]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "planned")
        self.assertFalse((self.root / "results").exists())
        result = subprocess.run(command + ["--apply"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "published")

    def test_manifest_tamper_detected(self):
        self.publish()
        path = self.root / "results" / m.MANIFEST
        document = json.loads(path.read_text())
        document["runs"][0]["backend_revision"] = "edited"
        m.write_json(path, document)
        with self.assertRaisesRegex(m.ContractError, "digest"):
            m.read_bundle(self.root / "results")

    def test_pending_transaction_blocks_update_and_archive(self):
        self.publish()
        m.write_json(self.root / m.STATE / "transaction.json", {"interrupted": True})
        with self.assertRaisesRegex(m.ContractError, "Interrupted"):
            self.publish(self.selection("TCGA-OUT", "public.pdf"))
        with self.assertRaisesRegex(m.ContractError, "Interrupted"):
            m.archive_plan(self.root)

    def test_release_includes_manual_notes_and_detects_their_changes(self):
        self.publish()
        manual = self.root / "results/README.md"
        manual.write_text("handwritten explanation")
        result = m.release(self.root, "submission", True)
        self.assertEqual(result["manual_files"], 1)
        self.assertEqual((self.root / "releases/submission/README.md").read_text(), manual.read_text())
        frozen = m.read_bundle(self.root / "releases/submission")
        self.assertEqual(frozen["manual_files"][0]["origin"], "manual_unregistered")
        self.assertEqual(m.release(self.root, "submission", True)["status"], "unchanged")
        manual.write_text("new explanation")
        with self.assertRaisesRegex(m.ContractError, "immutable"):
            m.release(self.root, "submission", True)
        (self.root / "releases/submission/README.md").write_text("tampered")
        with self.assertRaisesRegex(m.ContractError, "Checksum"):
            m.read_bundle(self.root / "releases/submission")

    def test_archive_fails_closed_for_legacy_or_unregistered_manual_results(self):
        (self.root / "results").mkdir()
        manual = self.root / "results/legacy.pdf"
        manual.write_text("legacy output")
        plan = m.archive_plan(self.root)
        self.assertEqual(plan["candidate_native_directories"], [])
        self.assertEqual(plan["archive_eligibility"], "requires_manual_dependency_review")
        self.publish()
        m.release(self.root, "review", True)
        manual.unlink()
        plan = m.archive_plan(self.root)
        self.assertEqual(plan["candidate_native_directories"], [])
        self.assertTrue(plan["unresolved_manual_dependencies"])

    def test_archive_freshness_binds_scope_listing_and_bytes(self):
        self.publish()
        plan = m.archive_plan(self.root)
        self.assertIn("results/RESULTS_MANIFEST.json", plan["freshness"]["scope_files"]["results"])
        self.assertEqual(plan["freshness"]["sha256"]["provenance/RUNS.tsv"],
            m.sha256_regular_file(self.root / "provenance/RUNS.tsv")[0])

    def test_swap_failure_restores_old_results_and_keeps_recovery_journal(self):
        self.publish()
        original_replace = m.os.replace
        def failed_install(source, destination):
            if Path(source).name == "new" and Path(destination).name == "results":
                raise OSError("simulated interrupted install")
            return original_replace(source, destination)
        with patch.object(m.os, "replace", side_effect=failed_install):
            with self.assertRaisesRegex(OSError, "simulated"):
                self.publish(self.selection("TCGA-OUT", "public.pdf"))
        self.assertEqual((self.root / "results/主要比较/差异表达.pdf").read_text(), "figure RNA")
        self.assertTrue((self.root / m.STATE / "transaction.json").exists())
        self.assertEqual(m.read_bundle(self.root / "results")["items"][0]["artifact_id"], "RNA-OUT")

    def test_obsolete_managed_directories_do_not_accumulate(self):
        manual = self.root / "results/empty-manual-directory"
        manual.mkdir(parents=True)
        self.publish()
        self.publish(self.selection("TCGA-OUT", "public.pdf"))
        self.assertFalse((self.root / "results/主要比较").exists())
        self.assertTrue(manual.is_dir())


if __name__ == "__main__":
    unittest.main()
