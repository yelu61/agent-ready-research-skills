from __future__ import annotations

import csv
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "bulk-rnaseq-analysis"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PREFLIGHT = load_module("workflow_contract_preflight", SKILL / "scripts" / "preflight.py")
AUDIT = load_module("workflow_contract_audit", SKILL / "scripts" / "audit_native_run.py")
CAPS = json.loads((SKILL / "assets" / "backend-capabilities.json").read_text())


def workflow_spec() -> dict:
    return {
        "question": "Profile treatment-associated expression and pathways",
        "claim_class": "exploratory",
        "backend": "rnaseq-templates",
        "task": "deg",
        "input_scale": "raw-counts",
        "experimental_unit": "sample",
        "design": {"formula": "~ condition", "contrast": ["Treat", "Ctrl"]},
        "inputs": {"counts": "counts.tsv"},
        "workflow": {
            "requested_modules": ["deg", "ora", "gsea", "gsva"],
            "comparison_names": ["Treat_vs_Ctrl"],
            "threshold_names": ["strict", "nominal"],
            "enrichment_collections": ["GO_BP", "Hallmark"],
            "feature_id_type": "ensembl",
            "display_label": "symbol",
            "entry_interface": "general-shared-stages",
            "require_native_bundle": True,
        },
    }


def write_csv(path: Path, rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


class WorkflowContractTests(unittest.TestCase):
    def test_schema_and_capability_accept_complete_general_contract(self):
        spec = workflow_spec()
        self.assertEqual(PREFLIGHT.validate_spec(spec), [])
        verdict = PREFLIGHT.evaluate(spec, CAPS)
        self.assertEqual(verdict["verdict"], "compatible")
        self.assertEqual(verdict["requested_modules"], spec["workflow"]["requested_modules"])

    def test_capability_blocks_a_requested_module_it_does_not_cover(self):
        caps = json.loads(json.dumps(CAPS))
        gate = next(g for g in caps["gates"] if g["gate_id"] == "rnaseq.deg")
        gate["modules"].remove("gsea")
        verdict = PREFLIGHT.evaluate(workflow_spec(), caps)
        self.assertEqual(verdict["verdict"], "blocked")
        self.assertIn("gsea", " ".join(verdict["reasons"]))

    def test_native_audit_requires_every_declared_module_and_collection(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            write_csv(run / "workflow_status.csv", [
                {"stage": stage, "status": "completed", "reason": ""}
                for stage in ("model", "thresholds", "deg_plots", "ora", "gsea", "gsva", "finalize")
            ])
            write_csv(run / "2-GSEA" / "ORA_collection_status.csv", [
                {"threshold": threshold, "comparison": "Treat_vs_Ctrl", "collection": collection,
                 "direction": direction, "status": "completed", "reason": ""}
                for threshold in ("strict", "nominal")
                for collection in ("GO_BP", "Hallmark")
                for direction in ("all", "up", "down")
            ])
            write_csv(run / "2-GSEA" / "GSEA_collection_status.csv", [
                {"comparison": "Treat_vs_Ctrl", "collection": collection,
                 "status": "completed", "reason": ""}
                for collection in ("GO_BP", "Hallmark")
            ])
            write_csv(run / "1-DEG" / "all_genes" / "DESeq2_all_genes_Treat_vs_Ctrl.csv", [
                {"feature_id": "ENSG1", "gene_symbol": "GENE1", "stat": "1"}
            ])
            (run / "workflow_state.rds").write_bytes(b"fixture")
            (run / "run_manifest.csv").write_text("run_id,status\nfixture,completed\n")
            result = AUDIT.audit_native_run(workflow_spec(), run)
            self.assertTrue(result["complete"])
            self.assertEqual(result["errors"], [])

            with (run / "workflow_status.csv").open(newline="") as handle:
                rows = list(csv.DictReader(handle))
            next(row for row in rows if row["stage"] == "gsea")["status"] = "disabled"
            write_csv(run / "workflow_status.csv", rows)
            result = AUDIT.audit_native_run(workflow_spec(), run)
            self.assertFalse(result["complete"])
            self.assertTrue(any("gsea" in error for error in result["errors"]))


if __name__ == "__main__":
    unittest.main()
