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
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
import monitor_resources as core

SPEC = importlib.util.spec_from_file_location("extended_monitor", SCRIPTS / "extended_monitor.py")
assert SPEC is not None and SPEC.loader is not None
EXT = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = EXT
SPEC.loader.exec_module(EXT)


def snapshot(resources, generated_at="2026-11-11T00:00:00Z"):
    return {
        "schema_version": "omics-resource-snapshot/v1",
        "generated_at": generated_at,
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
        "category": "general_omics",
        "resource_kind": "archive",
        "scope": "Synthetic test resource",
        "verification_status": "adapter_implemented",
        "status": "ok",
        "metric": {
            "value": value,
            "unit": "series",
            "definition": "Synthetic series count with a fixed denominator.",
        },
        "source": {
            "url": "https://example.test/api",
            "retrieved_at": "2026-11-11T00:00:00Z",
            "http_status": 200,
            "parser": "json_path:count",
            "response_sha256": "a" * 64,
        },
        "resource_updated_at": None,
        "error": None,
    }
    item.update(overrides)
    return item


def failed(resource_id="geo"):
    return resource(
        resource_id,
        status="error",
        metric=None,
        source=None,
        error={"code": "timeout", "message": "Synthetic timeout."},
    )


class OmicsResourceExtensionTests(unittest.TestCase):
    def test_stratified_collection_preserves_dimensions_and_failures(self):
        plan = {
            "schema_version": "omics-stratified-plan/v1",
            "queries": [
                {
                    "id": "human-cancer",
                    "resource_id": "geo",
                    "dimensions": {
                        "disease": "cancer keyword",
                        "species": "Homo sapiens",
                        "omics_type": "expression",
                    },
                    "statistics": {
                        "url": "https://example.test/human",
                        "unit": "series",
                        "definition": "Series matching the complete supplied query.",
                        "parser": "json_path:count",
                    },
                },
                {
                    "id": "mouse-cancer",
                    "resource_id": "geo",
                    "dimensions": {"disease": "cancer keyword", "species": "Mus musculus"},
                    "statistics": {
                        "url": "https://example.test/mouse",
                        "unit": "series",
                        "definition": "Series matching the complete supplied query.",
                        "parser": "json_path:count",
                    },
                },
            ],
        }

        def fetch(url, timeout):
            if url.endswith("/human"):
                return core.HttpPayload(b'{"count": 7}', 200, "2026-11-11T00:00:00Z")
            raise core.CollectionError("timeout", "Synthetic timeout.")

        result = EXT.collect_stratified(plan, fetch=fetch)
        self.assertEqual(result["queries"][0]["metric"]["value"], 7)
        self.assertEqual(result["queries"][0]["dimensions"]["species"], "Homo sapiens")
        self.assertEqual(result["queries"][1]["status"], "error")
        self.assertIsNone(result["queries"][1]["metric"])
        EXT.validate_stratified_snapshot(result)

    def test_dashboard_has_table_gaps_and_escaped_labels(self):
        old = snapshot([resource(value=100)], "2026-11-01T00:00:00Z")
        middle = snapshot([failed()], "2026-11-06T00:00:00Z")
        new = snapshot([
            resource(value=110, name="<script>alert(1)</script>")
        ], "2026-11-11T00:00:00Z")
        html = EXT.dashboard_html([old, middle, new])
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("<table", html)
        self.assertIn("data-missing=\"1\"", html)
        self.assertIn("未获得", html)
        self.assertNotIn("cdn.", html)

        incompatible = snapshot([
            resource(value=110, metric={
                "value": 110, "unit": "datasets", "definition": "Changed denominator."
            })
        ])
        changed = EXT.dashboard_html([old, incompatible])
        self.assertIn("口径变化", changed)

    def test_dashboard_cli_writes_offline_html_without_modifying_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            old = root / "old.json"
            new = root / "new.json"
            old.write_text(json.dumps(snapshot([resource(value=100)])), encoding="utf-8")
            new.write_text(json.dumps(snapshot([resource(value=105)])), encoding="utf-8")
            before = (old.read_bytes(), new.read_bytes())
            output = root / "dashboard.html"
            result = subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "extended_monitor.py"),
                 "dashboard", str(old), str(new), "--output", str(output)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("<!doctype html>", output.read_text(encoding="utf-8").lower())
            self.assertEqual(before, (old.read_bytes(), new.read_bytes()))

    def test_notification_plan_separates_events_and_never_sends(self):
        old = snapshot([resource(value=100), resource("pride", value=50)])
        new = snapshot([
            resource(value=110),
            resource("pride", value=60, metric={
                "value": 60, "unit": "datasets", "definition": "Changed denominator."
            }),
        ])
        plan = EXT.notification_plan(old, new)
        self.assertEqual(plan["delivery_status"], "not_sent")
        self.assertFalse(plan["external_delivery"])
        kinds = {event["kind"] for event in plan["events"]}
        self.assertIn("metric_definition_changed", kinds)
        self.assertNotIn("metric_changed", kinds)
        opted_in = EXT.notification_plan(old, new, include_numeric_changes=True)
        self.assertIn("metric_changed", {event["kind"] for event in opted_in["events"]})

    def test_handoff_preserves_accessions_without_executing_downstream(self):
        data = snapshot([resource()])
        result = EXT.build_handoff(data, ["geo"], ["GSE123"], "dataset_search")
        self.assertEqual(result["schema_version"], "omics-resource-handoff/v1")
        self.assertEqual(result["dataset_accessions"], ["GSE123"])
        self.assertEqual(result["accession_verification"], "not_checked")
        self.assertEqual(result["downstream_execution"], "not_started")
        self.assertEqual(result["resources"][0]["id"], "geo")
        with self.assertRaisesRegex(core.SnapshotError, "Unknown resource"):
            EXT.build_handoff(data, ["unknown"], [], "project_review")


if __name__ == "__main__":
    unittest.main()
