from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
MAPPER = ROOT / "skills/bulk-rnaseq-analysis/scripts/build_run_registration.py"
REGISTER = ROOT / "skills/manage-research-project/scripts/register_run.py"
MANAGE_RESULTS = ROOT / "skills/manage-research-project/scripts/manage_results.py"


def digest(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def write_rows(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, ["path", "role", "md5", "bytes", "status"], delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)


def read_rows(path: Path) -> list[dict]:
    with path.open() as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def recorded(path: Path, role: str, raw: str | None = None) -> dict:
    return {"path": raw or str(path), "role": role, "md5": digest(path),
            "bytes": str(path.stat().st_size), "status": "recorded"}


def fixture(base: Path) -> tuple[Path, Path, Path]:
    root = base.resolve() / "study"
    native = root / "analysis/runs/bulk-rnaseq__public/tcga_runs/task-01"
    native.mkdir(parents=True)
    (root / "workflows/bulk-rnaseq").mkdir(parents=True)
    (root / "data").mkdir()
    local = root / "data/samples.tsv"
    local.write_text("sample\tpatient\nA\tP1\n")
    external = base.resolve() / "shared-cohort.tsv"
    external.write_text("gene\tA\nG\t10\n")
    (native / "config_used.json").write_text('{"task":"run_deg"}\n')
    (native / "sessionInfo.txt").write_text("R 4.5.1\n")
    (native / "results").mkdir()
    (native / "results/deg.tsv").write_text("gene\tpadj\nG\t0.05\n")
    write_rows(native / "run_inputs.tsv", [recorded(local, "declared:metadata"),
                                           recorded(external, "cohort_candidate:expression")])
    write_rows(native / "run_artifacts.tsv", [
        recorded(native / name, role, name) for name, role in
        (("config_used.json", "provenance"), ("sessionInfo.txt", "provenance"),
         ("results/deg.tsv", "table"))])
    metadata = {
        "manifest_schema_version": 1, "backend": "tcga-toolkit", "task_id": native.name,
        "status": "success", "provenance_status": "complete", "backend_revision": "a" * 40,
        "environment_file": "sessionInfo.txt", "completed_at": "2026-09-17T00:00:00Z",
        "config_file": "config_used.json", "config_md5": digest(native / "config_used.json"),
        "input_manifest_file": "run_inputs.tsv", "input_manifest_md5": digest(native / "run_inputs.tsv"),
        "artifact_manifest_file": "run_artifacts.tsv", "artifact_manifest_md5": digest(native / "run_artifacts.tsv"),
    }
    (native / "run_metadata.json").write_text(json.dumps(metadata))
    return root, native, external


def update_metadata(native: Path, **fields) -> None:
    path = native / "run_metadata.json"
    metadata = json.loads(path.read_text())
    metadata.update(fields)
    path.write_text(json.dumps(metadata))


def refresh(native: Path) -> None:
    update_metadata(native, input_manifest_md5=digest(native / "run_inputs.tsv"),
                    artifact_manifest_md5=digest(native / "run_artifacts.tsv"))


def invoke(root: Path, native: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(MAPPER), str(root), "--run", str(native.relative_to(root)),
                           "--entry-point", "backend:tcga-toolkit/tcga_toolkit/scripts/run_task.R",
                           "--analysis-id", "public-validation", "--output", "registration.json", *extra],
                          capture_output=True, text=True)


class TcgaRunRegistrationTests(unittest.TestCase):
    def test_auto_and_explicit_backend_register_mixed_local_external_inputs(self) -> None:
        for args in ((), ("--backend", "tcga-toolkit")):
            with self.subTest(args=args), tempfile.TemporaryDirectory() as temporary:
                root, native, external = fixture(Path(temporary))
                mapped = invoke(root, native, *args)
                self.assertEqual(mapped.returncode, 0, mapped.stdout + mapped.stderr)
                document = json.loads((root / "registration.json").read_text())
                self.assertEqual(document["run"]["execution_status"], "completed")
                self.assertEqual(document["run"]["technical_validation_status"], "not_assessed")
                self.assertIn(digest(external), document["run"]["notes"])
                self.assertNotIn(str(external), (root / "registration.json").read_text())
                self.assertEqual([x["path"] for x in document["artifacts"] if x["direction"] == "input"],
                                 ["data/samples.tsv"])
                imported = subprocess.run([sys.executable, str(REGISTER), str(root),
                                           "--metadata", "registration.json", "--apply"],
                                          capture_output=True, text=True)
                self.assertEqual(imported.returncode, 0, imported.stdout + imported.stderr)
                run = read_rows(root / "provenance/RUNS.tsv")[0]
                self.assertEqual(run["readiness_id"], "")
                self.assertEqual(run["execution_status"], "completed")

    def test_failed_execution_stays_failed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root, native, _ = fixture(Path(temporary))
            update_metadata(native, status="failed")
            result = invoke(root, native)
            self.assertEqual(result.returncode, 0, result.stdout)
            document = json.loads((root / "registration.json").read_text())
            self.assertEqual(document["run"]["execution_status"], "failed")

    def test_missing_unresolved_empty_inputs_remain_unverified_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root, native, _ = fixture(Path(temporary))
            inputs = read_rows(native / "run_inputs.tsv")
            for status, path in (("missing", str(root / "missing.tsv")),
                                 ("unresolved", "${pipeline.result}"),
                                 ("directory_empty", str(root / "empty"))):
                inputs.append(dict(path=path, role="declared:optional", md5="", bytes="", status=status))
            write_rows(native / "run_inputs.tsv", inputs)
            refresh(native)
            result = invoke(root, native)
            self.assertEqual(result.returncode, 0, result.stdout)
            document = json.loads((root / "registration.json").read_text())
            for status in ("missing", "unresolved", "directory_empty"):
                self.assertIn("(" + status + ")", document["run"]["notes"])
            self.assertEqual(len([x for x in document["artifacts"] if x["direction"] == "input"]), 1)

    def test_tampered_hash_bound_files_and_missing_recorded_input_rejected(self) -> None:
        for target in ("config_used.json", "sessionInfo.txt", "run_inputs.tsv", "run_artifacts.tsv",
                       "results/deg.tsv", "external", "missing_external"):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as temporary:
                root, native, external = fixture(Path(temporary))
                path = external if target in {"external", "missing_external"} else native / target
                if target == "missing_external":
                    path.unlink()
                else:
                    path.write_text("tampered")
                result = invoke(root, native)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertFalse((root / "registration.json").exists())

    def test_legacy_and_incomplete_provenance_and_unknown_status_rejected(self) -> None:
        for fields in ({"manifest_schema_version": None}, {"provenance_status": "failed"},
                       {"status": "running"}, {"task_id": "another"}, {"config_file": None},
                       {"manifest_schema_version": True}):
            with self.subTest(fields=fields), tempfile.TemporaryDirectory() as temporary:
                root, native, _ = fixture(Path(temporary))
                update_metadata(native, **fields)
                result = invoke(root, native)
                self.assertEqual(result.returncode, 1, result.stdout)
                if "manifest_schema_version" in fields:
                    self.assertIn("Do not invent historical input hashes", result.stdout)

    def test_missing_and_extra_manifest_columns_rejected(self) -> None:
        for payload in ("path\trole\n", "path\trole\tmd5\tbytes\tstatus\n/path\trole\n"):
            with self.subTest(payload=payload), tempfile.TemporaryDirectory() as temporary:
                root, native, _ = fixture(Path(temporary))
                (native / "run_inputs.tsv").write_text(payload)
                refresh(native)
                result = invoke(root, native)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertNotIn("Traceback", result.stderr)

    def test_malformed_input_status_and_false_hash_rejected(self) -> None:
        for change in ({"status": "present"}, {"status": "missing"}, {"md5": ""}, {"bytes": "-1"},
                       {"path": "data/samples.tsv"}):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as temporary:
                root, native, _ = fixture(Path(temporary))
                rows = read_rows(native / "run_inputs.tsv")
                rows[0].update(change)
                write_rows(native / "run_inputs.tsv", rows)
                refresh(native)
                result = invoke(root, native)
                self.assertEqual(result.returncode, 1, result.stdout)

    def test_artifact_escape_collision_and_incomplete_inventory_rejected(self) -> None:
        for change in ("escape", "duplicate", "control", "unlisted", "no_environment"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as temporary:
                root, native, _ = fixture(Path(temporary))
                rows = read_rows(native / "run_artifacts.tsv")
                if change == "escape":
                    rows[0]["path"] = "../../../../config_used.json"
                elif change == "duplicate":
                    rows.append(rows[0])
                elif change == "control":
                    rows.append(recorded(native / "run_inputs.tsv", "provenance", "run_inputs.tsv"))
                elif change == "unlisted":
                    (native / "extra.txt").write_text("unrecorded output")
                else:
                    rows = [x for x in rows if x["path"] != "sessionInfo.txt"]
                write_rows(native / "run_artifacts.tsv", rows)
                refresh(native)
                result = invoke(root, native)
                self.assertEqual(result.returncode, 1, result.stdout)

    def test_external_input_and_run_symlinks_rejected(self) -> None:
        for external_link in (True, False):
            with self.subTest(external_link=external_link), tempfile.TemporaryDirectory() as temporary:
                root, native, external = fixture(Path(temporary))
                if external_link:
                    alias = external.with_name("alias.tsv")
                    alias.symlink_to(external)
                    rows = read_rows(native / "run_inputs.tsv")
                    rows[1]["path"] = str(alias)
                    write_rows(native / "run_inputs.tsv", rows)
                    refresh(native)
                else:
                    (native / "extra").symlink_to(root / "data", target_is_directory=True)
                result = invoke(root, native)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("symlink", result.stdout.lower())

    def test_input_output_collision_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root, native, _ = fixture(Path(temporary))
            write_rows(native / "run_inputs.tsv", [recorded(native / "results/deg.tsv", "declared:input")])
            refresh(native)
            result = invoke(root, native)
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn("collides", result.stdout)

    def test_mixed_delivery_and_wrong_backend_identity_rejected(self) -> None:
        for extra in (("--delivery", "results"), ("--parent-run-dir", "analysis/runs/parent"),
                      ("--entry-point", "backend:rnaseq-templates/templates/General/run_analysis.R")):
            with self.subTest(extra=extra), tempfile.TemporaryDirectory() as temporary:
                root, native, _ = fixture(Path(temporary))
                result = invoke(root, native, *extra)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertFalse((root / "registration.json").exists())

    def test_auto_detection_ambiguous_but_explicit_tcga_validates_inventory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root, native, _ = fixture(Path(temporary))
            extra = native / "run_manifest.csv"
            extra.write_text("unrelated table\n")
            result = invoke(root, native)
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn("select --backend", result.stdout)
            result = invoke(root, native, "--backend", "tcga-toolkit")
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn("Uninventoried", result.stdout)

    def test_pipeline_requires_registered_children_and_protects_their_runs(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root, parent, _ = fixture(Path(temporary))
            child = parent.parent / "task-child"
            shutil.copytree(parent, child)
            update_metadata(child, task_id=child.name, parent_run_id=parent.name)
            update_metadata(parent, dependency_run_ids=[child.name])
            mapped = invoke(root, parent)
            self.assertEqual(mapped.returncode, 0, mapped.stdout)
            imported = subprocess.run([sys.executable, str(REGISTER), str(root),
                                       "--metadata", "registration.json", "--apply"], capture_output=True, text=True)
            self.assertEqual(imported.returncode, 1, imported.stdout)
            self.assertIn("Register the parent run first", imported.stdout)
            self.assertEqual(invoke(root, child, "--output", "child.json").returncode, 0)
            for filename in ("child.json", "registration.json"):
                imported = subprocess.run([sys.executable, str(REGISTER), str(root),
                                           "--metadata", filename, "--apply"], capture_output=True, text=True)
                self.assertEqual(imported.returncode, 0, imported.stdout + imported.stderr)
            artifacts = read_rows(root / "provenance/ARTIFACTS.tsv")
            selected = next(x for x in artifacts if x["path"] == str((parent / "results/deg.tsv").relative_to(root)))
            dependency = next(x for x in artifacts if x["path"] == str((child / "run_metadata.json").relative_to(root)))
            self.assertIn(dependency["artifact_id"], selected["parent_artifact_ids"].split(";"))
            self.assertEqual(dependency["run_id"], child.name)
            (root / "selection.json").write_text(json.dumps({
                "schema_version": "research-results-selection/v1",
                "items": [{"artifact_id": selected["artifact_id"], "destination": "custom/summary.tsv"}],
            }))
            published = subprocess.run([sys.executable, str(MANAGE_RESULTS), str(root), "publish",
                                        "--selection", "selection.json", "--apply"], capture_output=True, text=True)
            self.assertEqual(published.returncode, 0, published.stdout + published.stderr)
            protected = subprocess.run([sys.executable, str(MANAGE_RESULTS), str(root), "archive-plan"],
                                       capture_output=True, text=True)
            self.assertEqual(protected.returncode, 0, protected.stdout + protected.stderr)
            self.assertTrue({parent.name, child.name}.issubset(set(json.loads(protected.stdout)["protected_run_ids"])))

    def test_invalid_pipeline_dependencies_rejected(self) -> None:
        for dependencies in ("single-string", ["../escape"], ["task-01"], ["unknown"]):
            with self.subTest(dependencies=dependencies), tempfile.TemporaryDirectory() as temporary:
                root, native, _ = fixture(Path(temporary))
                update_metadata(native, dependency_run_ids=dependencies)
                result = invoke(root, native)
                self.assertEqual(result.returncode, 1, result.stdout)


if __name__ == "__main__":
    unittest.main()
