#!/usr/bin/env python3
"""Verify that a completed RNAseq-Templates run covers its declared workflow.

This checks native stage accounting and requested comparison/threshold/collection
coverage. It does not assess scientific interpretation or make a run canonical.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analysis_contract import checked_handoff


VALID_TERMINAL = {"completed", "empty", "not_applicable"}
MODULE_STAGES = {
    "qc": ("qc",),
    "deg": ("model", "thresholds", "deg_plots"),
    "ora": ("ora",),
    "gsea": ("gsea",),
    "gsva": ("gsva",),
    "single-genes": ("single_genes",),
    "overlap": ("overlap",),
    "tf": ("tf",),
    "tme": ("tme",),
    "report": ("report", "finalize"),
}


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def require_columns(rows: list[dict[str, str]], required: set[str], label: str,
                    errors: list[str]) -> bool:
    if not rows:
        errors.append(f"missing or empty {label}")
        return False
    missing = required - set(rows[0])
    if missing:
        errors.append(f"{label} is missing columns: {', '.join(sorted(missing))}")
        return False
    return True


def audit_grid(rows: list[dict[str, str]], expected: set[tuple[str, ...]],
               fields: tuple[str, ...], label: str, errors: list[str]) -> None:
    if not require_columns(rows, set(fields) | {"status"}, label, errors):
        return
    observed: dict[tuple[str, ...], str] = {}
    for row in rows:
        key = tuple(row[field] for field in fields)
        if key in observed:
            errors.append(f"duplicate {label} row: {' | '.join(key)}")
        observed[key] = row["status"]
    for key in sorted(expected - set(observed)):
        errors.append(f"missing {label} coverage: {' | '.join(key)}")
    for key in sorted(expected.intersection(observed)):
        if observed[key] not in VALID_TERMINAL:
            errors.append(f"unsuccessful {label} job ({' | '.join(key)}): {observed[key]}")


def audit_handoff(spec, spec_dir, run_dir):
    manifest, data = checked_handoff(spec, spec_dir)
    receipt = run_dir / "0-Config/upstream_handoff.json"
    if receipt.is_symlink() or receipt.read_bytes() != manifest.read_bytes():
        raise ValueError("General upstream receipt differs from the declared manifest")
    inventory = read_csv(run_dir / "run_inputs.csv")
    inputs = {r["role"]: r for r in inventory}
    if len(inputs) != len(inventory):
        raise ValueError("duplicate native input roles")
    roles = {"counts.tsv": "primary", "samples.tsv": "sample_metadata"}
    expected = {roles.get(name, name): manifest.parent / name for name in data["files"]}
    expected["upstream_handoff"] = manifest
    for role, file in expected.items():
        row = inputs.get(role)
        if (not row or row.get("status") != "present" or row.get("path_base") != "run" or
                (run_dir / row["path"]).resolve() != file.resolve() or
                row.get("md5") != hashlib.md5(file.read_bytes()).hexdigest()):
            raise ValueError(f"native handoff input mismatch: {role}")


def audit_native_run(spec: dict, run_dir: Path, spec_dir: Path | None = None) -> dict:
    run_dir = run_dir.resolve()
    workflow = spec.get("workflow", {})
    errors: list[str] = []
    if "handoff" in spec.get("inputs", {}):
        try:
            audit_handoff(spec, spec_dir or Path.cwd(), run_dir)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            errors.append(f"handoff audit failed: {exc}")

    if workflow.get("require_native_bundle"):
        for name in ("workflow_state.rds", "workflow_status.csv", "run_manifest.csv"):
            if not (run_dir / name).is_file():
                errors.append(f"missing native marker: {name}")

    statuses = read_csv(run_dir / "workflow_status.csv")
    if require_columns(statuses, {"stage", "status"}, "workflow_status.csv", errors):
        by_stage = {row["stage"]: row["status"] for row in statuses}
        if len(by_stage) != len(statuses):
            errors.append("workflow_status.csv contains duplicate stages")
        if workflow.get("require_native_bundle") and by_stage.get("finalize") != "completed":
            errors.append("native bundle finalize stage is not completed")
        for module in workflow.get("requested_modules", []):
            for stage in MODULE_STAGES[module]:
                status = by_stage.get(stage)
                if status is None:
                    errors.append(f"requested module {module} has no stage record: {stage}")
                elif status not in VALID_TERMINAL:
                    errors.append(f"requested module {module} stage {stage} is {status}")

    comparisons = workflow.get("comparison_names", [])
    thresholds = workflow.get("threshold_names", [])
    collections = workflow.get("enrichment_collections", [])
    requested = set(workflow.get("requested_modules", []))
    if "ora" in requested:
        expected = {(threshold, comparison, collection, direction)
                    for threshold in thresholds for comparison in comparisons
                    for collection in collections for direction in ("all", "up", "down")}
        audit_grid(read_csv(run_dir / "2-GSEA" / "ORA_collection_status.csv"), expected,
                   ("threshold", "comparison", "collection", "direction"),
                   "ORA collection status", errors)
    if "gsea" in requested:
        expected = {(comparison, collection) for comparison in comparisons for collection in collections}
        audit_grid(read_csv(run_dir / "2-GSEA" / "GSEA_collection_status.csv"), expected,
                   ("comparison", "collection"), "GSEA collection status", errors)

    if workflow.get("display_label") == "symbol":
        all_gene_dir = run_dir / "1-DEG" / "all_genes"
        for comparison in comparisons:
            table = all_gene_dir / f"DESeq2_all_genes_{comparison}.csv"
            rows = read_csv(table)
            if require_columns(rows, {"feature_id", "gene_symbol"}, str(table.relative_to(run_dir)), errors):
                if not any(row.get("gene_symbol", "").strip() for row in rows):
                    errors.append(f"{table.relative_to(run_dir)} has no mapped gene symbols")

    return {"complete": not errors, "run_dir": str(run_dir), "errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--run", type=Path, required=True)
    args = parser.parse_args()
    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    result = audit_native_run(spec, args.run, args.spec.resolve().parent)
    print(json.dumps(result, indent=2))
    return 0 if result["complete"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
