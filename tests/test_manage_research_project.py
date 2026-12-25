from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "manage-research-project"
SCAFFOLD = SKILL / "scripts" / "scaffold_project.py"
AUDIT = SKILL / "scripts" / "audit_project.py"


def run_script(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        check=False,
        text=True,
        capture_output=True,
    )


class ManageResearchProjectTests(unittest.TestCase):
    def test_new_research_scaffold_uses_layout_v2(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "new-project"
            result = run_script(
                SCAFFOLD,
                str(target),
                "--profile",
                "research",
                "--apply",
                "--json",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            layout = json.loads(
                (target / "provenance" / "PROJECT_LAYOUT.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(layout["schema_version"], "research-project-layout/v2")
            self.assertTrue((target / "workflows").is_dir())
            self.assertTrue((target / "data" / "references").is_dir())
            self.assertTrue((target / "docs" / "PIPELINE.md").is_file())
            self.assertTrue((target / "results" / "README.md").is_file())
            for relative in (
                "scripts",
                "notebooks",
                "analysis/config",
                "analysis/scripts",
                "analysis/notebooks",
                "results/tables",
                "results/figures",
                "results/reports",
                "results/intermediate",
                "PIPELINE.md",
            ):
                self.assertFalse((target / relative).exists(), relative)

    def test_dry_run_does_not_create_target(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "new-project"
            result = run_script(
                SCAFFOLD, str(target), "--profile", "research", "--json"
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertFalse(report["apply"])
            self.assertFalse(target.exists())

    def test_manuscript_scaffold_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "manuscript-project"
            first = run_script(
                SCAFFOLD,
                str(target),
                "--profile",
                "manuscript",
                "--apply",
                "--json",
            )
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertTrue((target / "manuscript" / "FIGURE_MANIFEST.tsv").is_file())

            second = run_script(
                SCAFFOLD,
                str(target),
                "--profile",
                "manuscript",
                "--apply",
                "--json",
            )
            self.assertEqual(second.returncode, 0, second.stderr)
            report = json.loads(second.stdout)
            self.assertEqual(report["create_files"], [])
            self.assertGreater(len(report["skip_existing_files"]), 0)

    def test_retrofit_preserves_existing_readme(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "existing-project"
            target.mkdir()
            readme = target / "README.md"
            readme.write_text("preserve me\n", encoding="utf-8")
            result = run_script(
                SCAFFOLD,
                str(target),
                "--mode",
                "retrofit",
                "--profile",
                "research",
                "--apply",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(readme.read_text(encoding="utf-8"), "preserve me\n")
            self.assertFalse((target / "workflows").exists())
            self.assertFalse(
                (target / "provenance" / "PROJECT_LAYOUT.json").exists()
            )
            self.assertFalse((target / "results" / "README.md").exists())
            self.assertTrue((target / "PIPELINE.md").is_file())

    def test_retrofit_accepts_existing_pipeline_equivalent(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "existing-project"
            target.mkdir()
            (target / "README.md").write_text("legacy\n", encoding="utf-8")
            (target / "docs").mkdir()
            (target / "docs" / "PIPELINE.md").write_text(
                "accepted equivalent\n", encoding="utf-8"
            )
            result = run_script(
                SCAFFOLD,
                str(target),
                "--mode",
                "retrofit",
                "--profile",
                "research",
                "--apply",
                "--json",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertFalse((target / "PIPELINE.md").exists())
            self.assertIn(
                {"canonical": "PIPELINE.md", "existing": "docs/PIPELINE.md"},
                report["accepted_equivalent_files"],
            )

    def test_retrofit_rejects_symlinked_project_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / "project"
            outside = root / "outside"
            target.mkdir()
            outside.mkdir()
            (target / "docs").symlink_to(outside, target_is_directory=True)

            result = run_script(
                SCAFFOLD,
                str(target),
                "--mode",
                "retrofit",
                "--profile",
                "minimal",
                "--apply",
                "--json",
            )
            self.assertEqual(result.returncode, 1)
            report = json.loads(result.stdout)
            self.assertTrue(report["conflicts"])
            self.assertEqual(list(outside.iterdir()), [])

    def test_audit_reports_machine_specific_absolute_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "project"
            scaffold = run_script(
                SCAFFOLD,
                str(target),
                "--profile",
                "research",
                "--apply",
            )
            self.assertEqual(scaffold.returncode, 0, scaffold.stderr)
            script = target / "workflows" / "test" / "scripts" / "analysis.py"
            script.parent.mkdir(parents=True)
            script.write_text(
                'source = "/Users/example/private/data.csv"\n', encoding="utf-8"
            )

            result = run_script(AUDIT, str(target), "--profile", "research", "--json")
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            codes = {finding["code"] for finding in report["findings"]}
            self.assertIn("absolute-path", codes)

    def test_audit_reports_windows_absolute_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "project"
            scaffold = run_script(
                SCAFFOLD,
                str(target),
                "--profile",
                "research",
                "--apply",
            )
            self.assertEqual(scaffold.returncode, 0, scaffold.stderr)
            script = target / "workflows" / "test" / "scripts" / "analysis.py"
            script.parent.mkdir(parents=True)
            script.write_text(
                "source = r'C:\\Users\\example\\data.csv'\n",
                encoding="utf-8",
            )

            result = run_script(AUDIT, str(target), "--profile", "research", "--json")
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            codes = {finding["code"] for finding in report["findings"]}
            self.assertIn("absolute-path", codes)

    def test_audit_reports_windows_unc_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "project"
            scaffold = run_script(
                SCAFFOLD,
                str(target),
                "--profile",
                "research",
                "--apply",
            )
            self.assertEqual(scaffold.returncode, 0, scaffold.stderr)
            script = target / "workflows" / "test" / "scripts" / "analysis.py"
            script.parent.mkdir(parents=True)
            script.write_text(
                r"source = r'\\server\share\data.csv'" + "\n",
                encoding="utf-8",
            )

            result = run_script(AUDIT, str(target), "--profile", "research", "--json")
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            codes = {finding["code"] for finding in report["findings"]}
            self.assertIn("absolute-path", codes)

    def test_v2_audit_rejects_parallel_roots_and_embedded_backend(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "project"
            scaffold = run_script(
                SCAFFOLD, str(target), "--profile", "research", "--apply"
            )
            self.assertEqual(scaffold.returncode, 0, scaffold.stderr)
            (target / "scripts").mkdir()
            (target / "scripts" / "run.R").write_text("1\n", encoding="utf-8")
            (target / "analysis" / "backend").mkdir(parents=True)
            (target / "results" / "tables").mkdir()
            (target / "PIPELINE.md").write_text("legacy\n", encoding="utf-8")

            result = run_script(AUDIT, str(target), "--profile", "research", "--json")
            self.assertEqual(result.returncode, 1)
            report = json.loads(result.stdout)
            self.assertEqual(report["layout_generation"], "v2")
            codes = {finding["code"] for finding in report["findings"]}
            self.assertIn("parallel-analysis-source-root", codes)
            self.assertIn("embedded-backend", codes)
            self.assertNotIn("type-first-results", codes)
            self.assertIn("legacy-pipeline-location", codes)

    def test_v2_composes_workflow_run_and_question_results(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "project"
            scaffold = run_script(
                SCAFFOLD, str(target), "--profile", "research", "--apply"
            )
            self.assertEqual(scaffold.returncode, 0, scaffold.stderr)
            workflow = target / "workflows" / "bulk-rnaseq"
            for child in ("config", "scripts", "notebooks"):
                (workflow / child).mkdir(parents=True, exist_ok=True)
            (workflow / "README.md").write_text("Bulk RNA-seq\n", encoding="utf-8")
            (workflow / "config" / "main.R").write_text("seed <- 1\n", encoding="utf-8")
            (workflow / "scripts" / "run.R").write_text("print('run')\n", encoding="utf-8")
            (workflow / "backend.lock.json").write_text(
                json.dumps(
                    {
                        "schema_version": "research-backend-lock/v1",
                        "backend": "rnaseq-templates",
                        "source_url": "https://example.test/RNAseq-Templates.git",
                        "revision": "a" * 40,
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            (target / "analysis" / "runs" / "bulk-rnaseq__main-01").mkdir(
                parents=True
            )
            question = target / "results" / "treatment-vs-control"
            for child in ("tables", "figures", "report"):
                (question / child).mkdir(parents=True)
            # Modules and top-level report navigation are also valid choices.
            (target / "results" / "03_ORA" / "tables").mkdir(parents=True)
            (target / "results" / "reports").mkdir()

            result = run_script(AUDIT, str(target), "--profile", "research", "--json")
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["layout_generation"], "v2")
            self.assertFalse(
                any(finding["level"] == "error" for finding in report["findings"])
            )

    def test_v2_audit_rejects_changed_layout_roots(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "project"
            scaffold = run_script(
                SCAFFOLD, str(target), "--profile", "research", "--apply"
            )
            self.assertEqual(scaffold.returncode, 0, scaffold.stderr)
            layout_path = target / "provenance" / "PROJECT_LAYOUT.json"
            layout = json.loads(layout_path.read_text(encoding="utf-8"))
            layout["workflow_source_root"] = "analysis/scripts"
            layout_path.write_text(json.dumps(layout) + "\n", encoding="utf-8")

            result = run_script(AUDIT, str(target), "--profile", "research", "--json")
            self.assertEqual(result.returncode, 1)
            codes = {
                finding["code"]
                for finding in json.loads(result.stdout)["findings"]
            }
            self.assertIn("layout-path", codes)

    def test_legacy_audit_accepts_root_pipeline_without_requiring_v2(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "legacy"
            target.mkdir()
            scaffold = run_script(
                SCAFFOLD,
                str(target),
                "--mode",
                "retrofit",
                "--profile",
                "research",
                "--apply",
            )
            self.assertEqual(scaffold.returncode, 0, scaffold.stderr)
            result = run_script(AUDIT, str(target), "--profile", "research", "--json")
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["layout_generation"], "legacy")
            self.assertFalse(
                any(
                    finding["path"] == "docs/PIPELINE.md"
                    and finding["code"] == "missing-file"
                    for finding in report["findings"]
                )
            )

    def test_formal_audit_reports_future_update_dates(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "project"
            scaffold = run_script(
                SCAFFOLD, str(target), "--profile", "research", "--apply"
            )
            self.assertEqual(scaffold.returncode, 0, scaffold.stderr)
            future = (date.today() + timedelta(days=1)).isoformat()
            for relative in ("docs/PROJECT_STATUS.md", "docs/SESSION_HANDOFF.md"):
                path = target / relative
                text = path.read_text(encoding="utf-8")
                path.write_text(
                    text.replace(date.today().isoformat(), future),
                    encoding="utf-8",
                )

            result = run_script(AUDIT, str(target), "--profile", "research", "--json")
            self.assertEqual(result.returncode, 0, result.stderr)
            findings = json.loads(result.stdout)["findings"]
            future_findings = [item for item in findings if item["code"] == "future-date"]
            self.assertEqual(
                {item["path"] for item in future_findings},
                {"docs/PROJECT_STATUS.md", "docs/SESSION_HANDOFF.md"},
            )
            self.assertFalse(any(item["code"] == "stale-document" for item in findings))

    def test_data_governance_scaffold_and_required_audit(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "controlled-project"
            scaffold = run_script(
                SCAFFOLD, str(target), "--profile", "research", "--apply"
            )
            self.assertEqual(scaffold.returncode, 0, scaffold.stderr)

            missing = run_script(
                AUDIT,
                str(target),
                "--profile",
                "research",
                "--data-governance",
                "--json",
            )
            self.assertEqual(missing.returncode, 1, missing.stderr)
            missing_report = json.loads(missing.stdout)
            self.assertTrue(missing_report["data_governance_required"])
            self.assertIn(
                "missing-data-governance",
                {item["code"] for item in missing_report["findings"]},
            )

            governance_path = target / "docs/DATA_GOVERNANCE.md"
            governance_path.mkdir()
            invalid = run_script(
                AUDIT,
                str(target),
                "--profile",
                "research",
                "--data-governance",
                "--json",
            )
            self.assertEqual(invalid.returncode, 1, invalid.stderr)
            self.assertIn(
                "invalid-data-governance",
                {item["code"] for item in json.loads(invalid.stdout)["findings"]},
            )
            governance_path.rmdir()

            governed = run_script(
                SCAFFOLD,
                str(target),
                "--mode",
                "retrofit",
                "--profile",
                "research",
                "--data-governance",
                "--apply",
                "--json",
            )
            self.assertEqual(governed.returncode, 0, governed.stderr)
            self.assertTrue((target / "docs/DATA_GOVERNANCE.md").is_file())
            audited = run_script(
                AUDIT,
                str(target),
                "--profile",
                "research",
                "--data-governance",
                "--json",
            )
            self.assertEqual(audited.returncode, 0, audited.stderr)
            self.assertNotIn(
                "missing-data-governance",
                {item["code"] for item in json.loads(audited.stdout)["findings"]},
            )

    def test_exploratory_scaffold_rejects_formal_governance_without_writes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "pilot"
            result = run_script(
                SCAFFOLD,
                str(target),
                "--profile",
                "exploratory",
                "--data-governance",
                "--apply",
                "--json",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn(
                "formal profile",
                json.loads(result.stdout)["conflicts"][0]["reason"],
            )
            self.assertFalse(target.exists())

    def test_audit_warns_on_scratch_failed_parallel_trees_and_script_sprawl(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "bloated-project"
            run_script(SCAFFOLD, str(target), "--profile", "research", "--apply")
            (target / "analysis" / "_scratch").mkdir(parents=True)
            (target / "analysis" / "_scratch" / "trial.R").write_text("# tmp\n", encoding="utf-8")
            (target / "analysis" / "readiness" / "failed_attempt").mkdir(parents=True)
            (target / "analysis" / "readiness" / "failed_attempt" / "log.txt").write_text("err\n", encoding="utf-8")
            wf = target / "workflows" / "bulk-rnaseq"
            (wf / "scripts").mkdir(parents=True)
            (wf / "supplement_v2").mkdir(parents=True)
            for idx in range(7):
                (wf / "scripts" / f"step_{idx}.R").write_text("# active\n", encoding="utf-8")
            (wf / "supplement_v2" / "extra.py").write_text("print(1)\n", encoding="utf-8")

            audited = run_script(AUDIT, str(target), "--json")
            self.assertEqual(audited.returncode, 0, audited.stderr)
            codes = {item["code"] for item in json.loads(audited.stdout)["findings"]}
            for expected in (
                "lingering-scratch",
                "failed-analysis-dir",
                "parallel-workflow-script-tree",
                "workflow-script-sprawl",
            ):
                self.assertIn(expected, codes)

            strict = run_script(AUDIT, str(target), "--strict", "--json")
            self.assertNotEqual(strict.returncode, 0)

    def test_audit_ignores_retired_scripts_in_legacy_folder(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "clean-closed-project"
            run_script(SCAFFOLD, str(target), "--profile", "research", "--apply")
            wf = target / "workflows" / "bulk-rnaseq"
            (wf / "scripts").mkdir(parents=True)
            (wf / "config").mkdir(parents=True)
            (wf / "_legacy").mkdir(parents=True)
            for idx in range(2):
                (wf / "scripts" / f"live_{idx}.R").write_text("# live\n", encoding="utf-8")
                (wf / "config" / f"cfg_{idx}.R").write_text("# cfg\n", encoding="utf-8")
            for idx in range(12):
                (wf / "_legacy" / f"retired_{idx}.R").write_text("# retired\n", encoding="utf-8")

            audited = run_script(AUDIT, str(target), "--json")
            self.assertEqual(audited.returncode, 0, audited.stderr)
            codes = {item["code"] for item in json.loads(audited.stdout)["findings"]}
            for unexpected in (
                "lingering-scratch",
                "failed-analysis-dir",
                "parallel-workflow-script-tree",
                "workflow-script-sprawl",
            ):
                self.assertNotIn(unexpected, codes)


if __name__ == "__main__":
    unittest.main()
