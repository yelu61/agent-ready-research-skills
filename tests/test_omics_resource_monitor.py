from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "omics-resource-monitor"
SCRIPT = SKILL / "scripts" / "monitor_resources.py"
SPEC = importlib.util.spec_from_file_location("omics_resource_monitor", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def snapshot(resources):
    return {
        "schema_version": "omics-resource-snapshot/v1",
        "generated_at": "2026-11-11T00:00:00Z",
        "resources": resources,
    }


def resource(resource_id="geo", value=100, **overrides):
    item = {
        "id": resource_id,
        "name": resource_id.upper(),
        "homepage": "https://example.test/resource",
        "modalities": ["transcriptomics"],
        "access": "public",
        "access_reference": "https://example.test/access",
        "status": "ok",
        "metric": {
            "value": value,
            "unit": "series",
            "definition": "Number of GEO Series records returned by the query.",
        },
        "source": {
            "url": "https://example.test/api",
            "retrieved_at": "2026-11-11T00:00:00Z",
            "http_status": 200,
            "parser": "json_path:esearchresult.count",
            "response_sha256": "a" * 64,
        },
        "resource_updated_at": None,
        "error": None,
    }
    item.update(overrides)
    return item


class OmicsResourceMonitorTests(unittest.TestCase):
    def test_bundled_registry_has_six_traceable_resources(self):
        registry = MODULE.load_registry()
        adapters = [item for item in registry["resources"] if item.get("statistics")]
        self.assertEqual(
            {item["id"] for item in adapters},
            {"geo", "sra", "biostudies", "gdc", "pride", "metabolights"},
        )
        for item in adapters:
            with self.subTest(resource=item["id"]):
                self.assertTrue(item["statistics"]["url"].startswith("https://"))
                self.assertTrue(item["statistics"]["definition"])
                self.assertIn(item["access"], {"public", "mixed", "controlled"})
                self.assertTrue(item["access_reference"].startswith("https://"))

    def test_collect_uses_transport_and_preserves_failed_resources(self):
        registry = MODULE.load_registry()
        selected = [item for item in registry["resources"] if item["id"] == "geo"]

        def fetch(url, timeout):
            self.assertIn("eutils.ncbi.nlm.nih.gov", url)
            return MODULE.HttpPayload(
                body=b'{"esearchresult":{"count":"12345"}}',
                status=200,
                retrieved_at="2026-11-11T00:00:00Z",
            )

        result = MODULE.collect_snapshot(selected, fetch=fetch)
        self.assertEqual(result["resources"][0]["metric"]["value"], 12345)
        self.assertEqual(result["resources"][0]["status"], "ok")

        def fail(url, timeout):
            raise MODULE.CollectionError("http_error", "simulated outage")

        failed = MODULE.collect_snapshot(selected, fetch=fail)
        self.assertEqual(failed["resources"][0]["status"], "error")
        self.assertIsNone(failed["resources"][0]["metric"])
        self.assertEqual(failed["resources"][0]["error"]["code"], "http_error")

    def test_all_six_response_parsers_have_deterministic_fixtures(self):
        fixtures = {
            "geo": ({"esearchresult": {"count": "10"}}, 10),
            "sra": ({"esearchresult": {"count": "20"}}, 20),
            "biostudies": ({"totalHits": 30}, 30),
            "gdc": ({"data": {"pagination": {"total": 40}}}, 40),
            "pride": ({"page": {"totalElements": 50}}, 50),
            "metabolights": ({"studies": ["MTBLS1", "MTBLS2"]}, 2),
        }
        registry = {item["id"]: item for item in MODULE.load_registry()["resources"]}
        for resource_id, (payload, expected) in fixtures.items():
            with self.subTest(resource=resource_id):
                body = json.dumps(payload).encode("utf-8")
                value = MODULE.parse_metric(registry[resource_id]["statistics"], body)
                self.assertEqual(value, expected)

    def test_expanded_registry_preserves_kind_scope_and_provenance(self):
        registry = MODULE.load_registry()
        resources = {item["id"]: item for item in registry["resources"]}
        self.assertIn("tisch2", resources)
        self.assertIn("perturbase", resources)
        self.assertIn("cptac", resources)
        self.assertIn("pdc", resources)
        self.assertIn("depmap", resources)
        self.assertIn("hubmap", resources)
        self.assertEqual(resources["tisch2"]["source_basis"], "user_screenshot")
        self.assertEqual(resources["pdc"]["source_basis"], "assistant_recommendation")
        self.assertEqual(resources["tisch2"]["verification_status"], "unverified")
        self.assertEqual(resources["hupo-hpp"]["resource_kind"], "consortium")
        self.assertIn("pride", resources["proteomexchange"]["upstream_resources"])
        adapters = [item["id"] for item in registry["resources"] if item.get("statistics")]
        self.assertEqual(
            set(adapters), {"geo", "sra", "biostudies", "gdc", "pride", "metabolights"}
        )

    def test_metadata_only_resource_fails_explicitly_without_fetching(self):
        registry = MODULE.load_registry()
        selected = [item for item in registry["resources"] if item["id"] == "tisch2"]

        def unexpected_fetch(url, timeout):
            raise AssertionError("A metadata-only resource must not be fetched.")

        result = MODULE.collect_snapshot(selected, fetch=unexpected_fetch)
        item = result["resources"][0]
        self.assertEqual(item["status"], "error")
        self.assertIsNone(item["metric"])
        self.assertIsNone(item["source"])
        self.assertEqual(item["error"]["code"], "collector_unavailable")
        self.assertEqual(item["category"], "tumor_single_cell")

    def test_report_rejects_error_as_zero_and_writes_all_formats(self):
        data = snapshot([
            resource(),
            resource("sra", status="error", metric=None, source=None, error={
                "code": "timeout", "message": "The request timed out."
            }),
        ])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "snapshot.json"
            source.write_text(json.dumps(data), encoding="utf-8")
            for extension in ("md", "csv", "json"):
                output = root / f"report.{extension}"
                result = subprocess.run(
                    [sys.executable, "-B", str(SCRIPT), "report", str(source),
                     "--format", {"md": "markdown"}.get(extension, extension),
                     "--output", str(output)],
                    capture_output=True, text=True, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(output.is_file())
            markdown = (root / "report.md").read_text(encoding="utf-8")
            self.assertIn("采集失败", markdown)
            self.assertNotIn("| SRA | 0 |", markdown)
            with (root / "report.csv").open(encoding="utf-8", newline="") as handle:
                rows = list(MODULE.csv.DictReader(handle))
            self.assertEqual(rows[1]["metric_value"], "")
            rendered = json.loads((root / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(rendered["schema_version"], "omics-resource-report/v1")

    def test_compare_distinguishes_changes_failures_and_incompatible_metrics(self):
        old = snapshot([resource(value=100), resource("pride", value=50)])
        new = snapshot([
            resource(value=110),
            resource("pride", value=60, metric={
                "value": 60, "unit": "datasets", "definition": "A changed denominator."
            }),
            resource("gdc", status="error", metric=None, source=None, error={
                "code": "http_error", "message": "Unavailable."
            }),
        ])
        result = MODULE.compare_snapshots(old, new)
        changes = {item["id"]: item for item in result["changes"]}
        self.assertEqual(changes["geo"]["change"], 10)
        self.assertEqual(changes["geo"]["comparison"], "comparable")
        self.assertEqual(changes["pride"]["comparison"], "not_comparable")
        self.assertIsNone(changes["pride"]["change"])
        self.assertEqual(changes["gdc"]["comparison"], "added")
        self.assertIsNone(changes["gdc"]["old_status"])
        self.assertEqual(changes["gdc"]["new_status"], "error")
        self.assertIsNone(changes["gdc"]["change"])
        self.assertEqual(result["summary"]["added"], 1)
        self.assertEqual(result["summary"]["removed"], 0)

    def test_compare_keeps_membership_and_collection_status_distinct(self):
        failed = resource("gdc", status="error", metric=None, source=None, error={
            "code": "http_error", "message": "Unavailable."
        })
        successful = resource("gdc", value=40)
        cases = [
            ([], [failed], "added", None, "error"),
            ([failed], [], "removed", "error", None),
            ([successful], [failed], "status_changed", "ok", "error"),
            ([failed], [successful], "status_changed", "error", "ok"),
            ([failed], [failed], "unavailable", "error", "error"),
        ]
        for before, after, expected, old_status, new_status in cases:
            with self.subTest(expected=expected, old=old_status, new=new_status):
                result = MODULE.compare_snapshots(snapshot(before), snapshot(after))
                change = result["changes"][0]
                self.assertEqual(change["comparison"], expected)
                self.assertEqual(change["old_status"], old_status)
                self.assertEqual(change["new_status"], new_status)
                self.assertIsNone(change["change"])
                self.assertEqual(result["summary"][expected], 1)

    def test_validation_rejects_duplicate_ids_and_invalid_success_values(self):
        duplicate = snapshot([resource(), resource()])
        with self.assertRaisesRegex(MODULE.SnapshotError, "duplicate"):
            MODULE.validate_snapshot(duplicate)
        invalid = snapshot([resource(value=-1)])
        with self.assertRaisesRegex(MODULE.SnapshotError, "nonnegative"):
            MODULE.validate_snapshot(invalid)
        missing_error = snapshot([resource(status="error", metric=None, source=None)])
        with self.assertRaisesRegex(MODULE.SnapshotError, "error detail"):
            MODULE.validate_snapshot(missing_error)

    def test_compare_cli_does_not_modify_input_snapshots(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            old = root / "old.json"
            new = root / "new.json"
            old.write_text(json.dumps(snapshot([resource(value=100)])), encoding="utf-8")
            new.write_text(json.dumps(snapshot([resource(value=90)])), encoding="utf-8")
            before = (old.read_bytes(), new.read_bytes())
            result = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "compare", str(old), str(new),
                 "--format", "markdown"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("-10", result.stdout)
            self.assertEqual(before, (old.read_bytes(), new.read_bytes()))


if __name__ == "__main__":
    unittest.main()
