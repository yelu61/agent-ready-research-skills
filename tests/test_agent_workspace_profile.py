from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/agent-workspace-profile"
spec = importlib.util.spec_from_file_location("profile_index", SKILL / "scripts/profile_index.py")
profile_index = importlib.util.module_from_spec(spec)
spec.loader.exec_module(profile_index)

EXAMPLE = SKILL / "assets/examples/workspace"


def example_index() -> dict:
    return json.loads((EXAMPLE / "profile-index.json").read_text(encoding="utf-8"))


class ProfileIndexTests(unittest.TestCase):
    def test_example_index_is_valid_and_scan_finds_no_declared_path_problem(self):
        document = profile_index.validate(example_index())
        self.assertEqual(profile_index.scan(document, EXAMPLE), [])

    def test_accepted_exception_is_required_to_silence_a_missing_project(self):
        document = example_index()
        document["accepted_exceptions"] = []
        findings = profile_index.scan(profile_index.validate(document), EXAMPLE)
        self.assertIn("project-absent", [item["code"] for item in findings])

    def test_absent_records_are_reported_without_reading_contents(self):
        document = example_index()
        document["projects"].append({"id": "bare-study", "path": "projects", "step": "ask", "docs_root": "projects/no-records"})
        findings = profile_index.scan(profile_index.validate(document), EXAMPLE)
        self.assertIn("records-absent", [item["code"] for item in findings])

    def test_two_primary_tools_are_rejected(self):
        document = example_index()
        document["tools"][1]["claims"] = ["primary"]
        with self.assertRaises(profile_index.IndexError_):
            profile_index.validate(document)

    def test_project_step_must_be_declared(self):
        document = example_index()
        document["projects"][0]["step"] = "review"
        with self.assertRaises(profile_index.IndexError_):
            profile_index.validate(document)

    def test_unknown_tool_reference_is_rejected(self):
        document = example_index()
        document["projects"][0]["tool"] = "not-configured"
        with self.assertRaises(profile_index.IndexError_):
            profile_index.validate(document)

    def test_hidden_and_escaping_paths_are_rejected(self):
        document = example_index()
        document["projects"][0]["path"] = "../outside"
        with self.assertRaises(profile_index.IndexError_):
            profile_index.validate(document)
        document["projects"][0]["path"] = ".cache/study"
        with self.assertRaises(profile_index.IndexError_):
            profile_index.validate(document)

    def test_extra_field_is_rejected(self):
        document = example_index()
        document["projects"][0]["status"] = "in progress"
        with self.assertRaises(profile_index.IndexError_):
            profile_index.validate(document)

    def test_symlinked_index_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "real.json"
            target.write_text(json.dumps(example_index()), encoding="utf-8")
            link = Path(tmp) / "link.json"
            link.symlink_to(target)
            with self.assertRaises(profile_index.IndexError_):
                profile_index.read_index(link)

    def test_check_exit_code_separates_warning_from_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile-index.json"
            document = example_index()
            document["accepted_exceptions"] = []
            path.write_text(json.dumps(document), encoding="utf-8")
            self.assertEqual(profile_index.main(["--index", str(path), "--workspace-root", str(EXAMPLE), "--check"]), 1)
            document["accepted_exceptions"] = [
                {"code": "project-absent", "project": "planned-study", "reason": "Accepted until approval."}
            ]
            path.write_text(json.dumps(document), encoding="utf-8")
            self.assertEqual(profile_index.main(["--index", str(path), "--workspace-root", str(EXAMPLE), "--check", "--json"]), 0)

    def test_absolute_project_path_needs_a_declared_anchor_and_date(self):
        anchor = Path(tempfile.gettempdir())
        document = example_index()
        document["projects"][0]["path"] = str(anchor / "some-study")
        with self.assertRaises(profile_index.IndexError_):
            profile_index.validate(document)
        document["project_anchor"] = str(anchor)
        with self.assertRaises(profile_index.IndexError_):
            profile_index.validate(document)
        document["as_of_when"] = "2026-11-26"
        self.assertEqual(profile_index.validate(document)["project_anchor"], str(anchor))

    def test_absolute_path_outside_the_anchor_is_rejected(self):
        document = example_index()
        document["project_anchor"] = "~/Documents"
        document["as_of_when"] = "2026-11-26"
        document["projects"][0]["path"] = "~/Library/Mobile Documents/study"
        with self.assertRaises(profile_index.IndexError_):
            profile_index.validate(document)

    def test_anchored_project_is_checked_but_flagged_as_outside_the_workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "study"
            (study / "docs").mkdir(parents=True)
            (study / "docs" / "PROJECT_STATUS.md").write_text("state\n", encoding="utf-8")
            document = example_index()
            document["accepted_exceptions"] = []
            document["project_anchor"] = tmp
            document["as_of_when"] = "2026-11-26"
            document["projects"] = [{"id": "outside-study", "path": str(study), "step": "local", "docs_root": "docs"}]
            findings = profile_index.scan(profile_index.validate(document), EXAMPLE)
            codes = [item["code"] for item in findings]
            self.assertIn("project-outside-workspace", codes)
            self.assertNotIn("records-absent", codes)
            self.assertEqual(codes.count("record-missing"), 2)  # DECISION_LOG.md and TODO.md are absent

    def test_anchored_project_that_disappeared_is_still_a_warning(self):
        document = example_index()
        document["accepted_exceptions"] = []
        document["project_anchor"] = tempfile.gettempdir()
        document["as_of_when"] = "2026-11-26"
        document["projects"] = [{"id": "gone-study", "path": f"{tempfile.gettempdir()}/definitely-absent-study", "step": "ask"}]
        findings = profile_index.scan(profile_index.validate(document), EXAMPLE)
        self.assertIn("project-absent", [item["code"] for item in findings])


if __name__ == "__main__":
    unittest.main()
