#!/usr/bin/env python3
"""Map verified RNAseq or TCGA native metadata to the generic project registry."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re


REFERENCE_ROLES = {"annotation_db", "go_reference", "kegg_reference", "ortholog_cache", "iobr_references"}


def local_file(root: Path, path: Path) -> Path:
    # Native inputs can be relative to the run (including ../), but the final
    # normalized file must be inside the project and have no symlink component.
    absolute = Path(os.path.abspath(path))
    relative = absolute.relative_to(root)
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("Symlink component: " + relative.as_posix())
    if not absolute.is_file():
        raise ValueError("Missing regular file: " + relative.as_posix())
    return absolute


def read_rows(path: Path, delimiter: str = ",") -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))


def checksum(path: Path, algorithm: str = "md5") -> str:
    digest = hashlib.new(algorithm)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def native_file(root: Path, run_dir: Path, raw: str, *, digest: str | None = None,
                path_base: str = "", allow_external: bool = False, label: str = "Native file") -> Path:
    if not raw or path_base not in {"", "run"}:
        raise ValueError("Native path is missing or path_base is unsupported")
    if path_base == "run" and Path(raw).is_absolute():
        raise ValueError("path_base=run requires a run-relative path: " + label)
    bases = [run_dir] if path_base == "run" else [run_dir, root]
    candidates = list(dict.fromkeys(Path(os.path.abspath(base / raw)) for base in bases))
    matches, found, external_disallowed = [], False, False
    for candidate in candidates:
        if not candidate.is_file():
            continue
        found = True
        if candidate.is_relative_to(root):
            path = local_file(root, candidate)
        elif allow_external:
            path = candidate.resolve(strict=True)
        else:
            external_disallowed = True
            continue
        if digest is None or checksum(path) == digest:
            if path not in matches:
                matches.append(path)
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise ValueError("Ambiguous legacy native path; run/project candidates both match: " + label)
    if external_disallowed:
        raise ValueError("External non-reference input must be registered in the project: " + label)
    if found:
        raise ValueError(label + " checksum mismatch")
    if path_base == "run":
        raise ValueError("Native run-relative path cannot be resolved: " + label)
    raise ValueError("Native path cannot be resolved: " + label +
                     "; legacy basename-only references may have lost their location. "
                     "Restore explicit provenance; do not guess a file by basename.")


def build_rnaseq(root: Path, run_dir: Path, entry_point: str, delivery: Path | None = None,
                 parent_run_dir: Path | None = None) -> dict:
    native = read_rows(local_file(root, run_dir / "run_manifest.csv"))
    if len(native) != 1 or native[0].get("manifest_schema_version") != "2":
        raise ValueError("Expected one schema-v2 native run manifest row")
    native = native[0]
    if native.get("run_id") != run_dir.name:
        raise ValueError("Native run_id does not match the run directory")
    source_roots = {native["run_id"]: run_dir}
    parent_reference, parent_note = None, ""
    if native.get("parent_run_id") and not parent_run_dir:
        raise ValueError("Derivative registration requires --parent-run-dir, including without delivery")
    if (run_dir / "derivative_manifest.csv").exists() and not native.get("parent_run_id"):
        raise ValueError("Derivative manifest requires a native parent_run_id")
    if parent_run_dir:
        parent_run_dir = Path(os.path.abspath(parent_run_dir))
        parent = read_rows(local_file(root, parent_run_dir / "run_manifest.csv"))
        if (len(parent) != 1 or parent[0].get("manifest_schema_version") != "2"
                or parent[0].get("run_id") != parent_run_dir.name
                or native.get("parent_run_id") != parent[0]["run_id"]
                or parent_run_dir == run_dir):
            raise ValueError("Parent native manifest does not match derivative parent_run_id")
        source_roots[parent[0]["run_id"]] = parent_run_dir
        lineage_path = run_dir / "derivative_manifest.csv"
        if lineage_path.exists():
            lineage = read_rows(local_file(root, lineage_path))
            parent_reference = local_file(root, parent_run_dir / "workflow_state.rds")
            if (len(lineage) != 1 or lineage[0].get("status") != "completed"
                    or lineage[0].get("parent_run_id") != parent[0]["run_id"]
                    or lineage[0].get("parent_state_md5") != checksum(parent_reference)):
                raise ValueError("Derivative lineage does not match the parent run state")
        else:
            parent_reference = local_file(root, parent_run_dir / "run_manifest.csv")
            parent_note = "Parent manifest dependency retained; saved-state binding was not recorded."
    path_base = native.get("path_base", "")
    inputs_file = native_file(root, run_dir, native["input_manifest_file"],
                              digest=native["input_manifest_md5"], path_base=path_base,
                              label="Native input manifest")
    config = native_file(root, run_dir, native["config_file"], digest=native["config_md5"],
                        path_base=path_base, label="Native config")
    if entry_point.startswith("backend:rnaseq-templates/"):
        # Preserve the caller's actual locked-backend entry identity without
        # forcing a project wrapper. This does not satisfy a scientific code
        # coverage assessment; that remains a separate domain contract.
        entry = entry_point.removeprefix("backend:rnaseq-templates/")
        if Path(entry).is_absolute() or ".." in Path(entry).parts or "\\" in entry:
            raise ValueError("Invalid backend-relative entry point")
    else:
        entry_point = local_file(root, root / entry_point).relative_to(root).as_posix()
    runtime = native_file(root, run_dir, native["runtime_manifest_file"], path_base=path_base,
                         label="Native runtime manifest")
    relative = lambda path: path.relative_to(root).as_posix()
    rows, seen, reference_paths, warnings = [], set(), set(), []
    for row_number, item in enumerate(read_rows(inputs_file), start=2):
        if item["status"] != "present":
            warnings.append("Unresolved native input: " + item["role"])
            continue
        candidate = native_file(root, run_dir, item["path"], digest=item["md5"],
                                path_base=item.get("path_base") or path_base,
                                allow_external=item["role"] in REFERENCE_ROLES,
                                label="External reference" if item["role"] in REFERENCE_ROLES else "Native input")
        if not candidate.is_relative_to(root):
            # Installed annotation resources are dependencies, not project
            # source artifacts. Their original location remains in run_inputs.
            warnings.append(f"Verified external reference {item['role']} (MD5 {item['md5']}); "
                            f"location retained in {relative(inputs_file)} row {row_number}, not copied/registered as a project artifact")
            continue
        path = local_file(root, candidate)
        if relative(path) not in seen:
            rows.append({"path": relative(path), "role": item["role"], "direction": "input"})
            seen.add(relative(path))
            if item["role"] in REFERENCE_ROLES:
                reference_paths.add(relative(path))
    for path in sorted(run_dir.rglob("*")):
        if path.is_symlink():
            raise ValueError("Native run contains symlinks")
        if path.is_file():
            path = local_file(root, path)
            if relative(path) in seen:
                if relative(path) in reference_paths:
                    continue
                raise ValueError("An input is also inside the output run: " + relative(path))
            rows.append({"path": relative(path), "role": "native_result", "direction": "output"})
            seen.add(relative(path))
    if parent_reference:
        if relative(parent_reference) in seen:
            raise ValueError("Parent reference collides with derivative inputs or outputs")
        rows.append({"path": relative(parent_reference), "direction": "reference"})
        seen.add(relative(parent_reference))
        inputs = [row["path"] for row in rows if row["direction"] == "input"]
        for row in rows:
            if row["direction"] == "output":
                row["parent_paths"] = inputs + [relative(parent_reference)]
        if parent_note:
            warnings.append(parent_note)
    if delivery:
        manifest = local_file(root, delivery / "MANIFEST.tsv")
        for item in read_rows(manifest, "\t"):
            source_id = item.get("source_run_id")
            if source_id not in source_roots:
                raise ValueError("Delivery source run is unknown; supply --parent-run-dir for the registered parent")
            destination = local_file(root, delivery / item["path"])
            source = local_file(root, source_roots[source_id] / item["source_path"])
            destination.relative_to(Path(os.path.abspath(delivery)))
            source.relative_to(Path(os.path.abspath(source_roots[source_id])))
            if checksum(destination) != item["md5"] or checksum(source) != item["md5"]:
                raise ValueError("Delivery/source byte mismatch: " + item["path"])
            if source_id != native["run_id"] and relative(source) not in seen:
                rows.append({"path": relative(source), "direction": "reference"})
                seen.add(relative(source))
            if relative(source) not in seen or relative(destination) in seen:
                raise ValueError("Delivery source is outside the native inventory or path is duplicated")
            rows.append({"path": relative(destination), "role": "delivery", "direction": "delivery",
                         "parent_paths": [relative(source)]})
            seen.add(relative(destination))
        # Navigation/manifest are delivery artifacts even when generated by
        # the exporter and consequently lacking a byte-identical native parent.
        for name in ("MANIFEST.tsv", "README.html"):
            path = local_file(root, delivery / name)
            if relative(path) not in seen:
                rows.append({"path": relative(path), "role": "delivery_index", "direction": "delivery",
                             "parent_paths": [relative(run_dir / "run_manifest.csv")]})
    for row in rows:
        row["sha256"] = checksum(local_file(root, root / row["path"]), "sha256")
    return {
        "run": {
            "run_id": native["run_id"], "analysis_id": native["run_id"],
            "implementation_status": "implemented", "execution_status": native["status"],
            "technical_validation_status": "not_assessed", "entry_point": entry_point,
            "config_path": relative(config), "config_sha256": checksum(config, "sha256"),
            "backend_revision": native["backend_revision"],
            "environment_ref": relative(runtime), "completed_at": native["completed_at"],
            "notes": "Mapped native provenance only; scientific readiness not assessed. " + "; ".join(warnings),
        },
        "artifacts": rows,
    }


def tcga_run_file(root: Path, run_dir: Path, raw: str) -> Path:
    """TCGA outputs never escape their immutable run or follow symlinks."""
    if (not isinstance(raw, str) or not raw or Path(raw).is_absolute()
            or ".." in Path(raw).parts or "\\" in raw):
        raise ValueError("TCGA artifact must have a safe run-relative path")
    return local_file(root, run_dir / raw)


def verify_recorded_file(path: Path, item: dict, label: str) -> None:
    digest, size = item.get("md5", ""), item.get("bytes", "")
    if not re.fullmatch(r"[0-9a-f]{32}", digest):
        raise ValueError(label + " has no valid MD5")
    if not re.fullmatch(r"[0-9]+", size):
        raise ValueError(label + " has no valid byte count")
    if path.stat().st_size != int(size) or checksum(path) != digest:
        raise ValueError(label + " checksum/size mismatch")


def tcga_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if reader.fieldnames != ["path", "role", "md5", "bytes", "status"]:
            raise ValueError("TCGA manifest header differs from schema v1: " + path.name)
        rows = list(reader)
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError("Malformed TCGA manifest row: " + path.name)
    return rows


def build_tcga(root: Path, run_dir: Path, entry_point: str) -> dict:
    metadata_path = local_file(root, run_dir / "run_metadata.json")
    native = json.loads(metadata_path.read_text(encoding="utf-8"))
    if (not isinstance(native, dict) or type(native.get("manifest_schema_version")) is not int
            or native.get("manifest_schema_version") != 1
            or native.get("backend") != "tcga-toolkit"):
        raise ValueError("TCGA registration requires schema-v1 native provenance. "
                         "Preserve legacy results as unverified; rerun with a contract-aware "
                         "backend when needed. Do not invent historical input hashes.")
    fields = ("task_id", "status", "provenance_status", "backend_revision", "environment_file",
              "completed_at", "config_file", "input_manifest_file", "artifact_manifest_file")
    if any(not isinstance(native.get(key), str) or not native[key] for key in fields):
        raise ValueError("TCGA metadata requires non-empty string fields: " + ", ".join(fields))
    if native.get("task_id") != run_dir.name:
        raise ValueError("TCGA task_id does not match the run directory")
    if native.get("provenance_status") != "complete":
        raise ValueError("TCGA provenance_status must be complete; retain failed provenance for review")
    statuses = {"success": "completed", "failed": "failed"}
    if native.get("status") not in statuses:
        raise ValueError("TCGA status must be success or failed")
    controls = {}
    for kind in ("config", "input_manifest", "artifact_manifest"):
        path = tcga_run_file(root, run_dir, native[kind + "_file"])
        digest = native.get(kind + "_md5", "")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{32}", digest) or checksum(path) != digest:
            raise ValueError("TCGA " + kind + " checksum mismatch")
        controls[kind] = path
    if len({metadata_path, *controls.values()}) != 4:
        raise ValueError("TCGA control paths collide")
    runtime = tcga_run_file(root, run_dir, native["environment_file"])
    if entry_point.startswith("backend:tcga-toolkit/"):
        entry = entry_point.removeprefix("backend:tcga-toolkit/")
        if not entry or Path(entry).is_absolute() or ".." in Path(entry).parts or "\\" in entry:
            raise ValueError("Invalid backend-relative entry point")
    elif entry_point.startswith("backend:"):
        raise ValueError("Entry point backend does not match tcga-toolkit")
    else:
        entry_point = local_file(root, root / entry_point).relative_to(root).as_posix()
    relative = lambda path: path.relative_to(root).as_posix()
    rows, seen, warnings = [], set(), []
    output_paths = set()
    control_only = {metadata_path, controls["input_manifest"], controls["artifact_manifest"]}
    for item in tcga_rows(controls["artifact_manifest"]):
        if item.get("status") != "recorded" or not item.get("role"):
            raise ValueError("TCGA artifact must have recorded status and a role")
        path = tcga_run_file(root, run_dir, item["path"])
        if path in output_paths or path in control_only:
            raise ValueError("TCGA duplicate/colliding artifact path: " + item["path"])
        verify_recorded_file(path, item, "TCGA artifact " + item["path"])
        output_paths.add(path)
        rows.append({"path": relative(path), "role": item["role"], "direction": "output"})
    if not {controls["config"], runtime}.issubset(output_paths):
        raise ValueError("TCGA artifact manifest must bind config and environment files")
    for path in sorted(run_dir.rglob("*")):
        if path.is_symlink():
            raise ValueError("TCGA native run contains symlinks")
        if path.is_file() and path not in output_paths | control_only:
            raise ValueError("Uninventoried TCGA native file: " + relative(path))
    for path in sorted(control_only):
        rows.append({"path": relative(path), "role": "provenance", "direction": "output"})
    for row_number, item in enumerate(tcga_rows(controls["input_manifest"]), start=2):
        status = item.get("status")
        if not item.get("path") or not item.get("role"):
            raise ValueError("TCGA input must have a path and a role")
        if status in {"missing", "unresolved", "directory_empty"}:
            if item.get("md5") or item.get("bytes"):
                raise ValueError("Unresolved TCGA input must not claim a checksum or byte count")
            warnings.append(f"Unverified TCGA input {item['role']} ({status}); "
                            f"retained in {relative(controls['input_manifest'])} row {row_number}")
            continue
        if status != "recorded":
            raise ValueError("Unknown TCGA input status: " + str(status))
        path = Path(item["path"])
        if not path.is_absolute() or ".." in path.parts:
            raise ValueError("Recorded TCGA input must use an absolute normalized path")
        # Shared cohort caches may be outside the study; verify their bytes but
        # retain them in the native input manifest instead of creating fake
        # project-local ARTIFACTS rows. Reject links even for external inputs.
        path = local_file(Path(path.anchor), path)
        verify_recorded_file(path, item, "TCGA input " + item["role"])
        if path in output_paths | control_only:
            raise ValueError("TCGA input collides with native output")
        if not path.is_relative_to(root):
            warnings.append(f"Verified external TCGA input {item['role']} (MD5 {item['md5']}); "
                            f"location retained in {relative(controls['input_manifest'])} row {row_number}, "
                            "not copied/registered as a project artifact")
        elif path not in seen:
            rows.append({"path": relative(path), "role": item["role"], "direction": "input"})
            seen.add(path)
    dependencies = native.get("dependency_run_ids", [])
    if (not isinstance(dependencies, list) or any(not isinstance(item, str) or not item
            or item in {".", "..", run_dir.name} or Path(item).name != item or "\\" in item
            for item in dependencies) or len(dependencies) != len(set(dependencies))):
        raise ValueError("TCGA dependency_run_ids must be unique sibling run names")
    dependency_paths = []
    for run_id in dependencies:
        path = local_file(root, run_dir.parent / run_id / "run_metadata.json")
        child = json.loads(path.read_text(encoding="utf-8"))
        if (not isinstance(child, dict) or type(child.get("manifest_schema_version")) is not int
                or child.get("manifest_schema_version") != 1 or child.get("backend") != "tcga-toolkit"
                or child.get("task_id") != run_id or child.get("provenance_status") != "complete"
                or child.get("status") not in statuses
                or (native["status"] == "success" and child["status"] != "success")):
            raise ValueError("TCGA dependency metadata is inconsistent: " + run_id)
        dependency_paths.append(relative(path))
        matching = [row for row in rows if row["path"] == relative(path)]
        if matching:
            # A report task can explicitly name the same metadata as an input.
            # Preserve one reference row with the previously registered origin.
            matching[0]["direction"] = "reference"
        else:
            rows.append({"path": relative(path), "direction": "reference"})
    if dependency_paths:
        parents = [row["path"] for row in rows if row["direction"] == "input"] + dependency_paths
        for row in rows:
            if row["direction"] == "output":
                row["parent_paths"] = parents
    for row in rows:
        row["sha256"] = checksum(local_file(root, root / row["path"]), "sha256")
    return {
        "run": {
            "run_id": native["task_id"], "analysis_id": native["task_id"],
            "implementation_status": "implemented", "execution_status": statuses[native["status"]],
            "technical_validation_status": "not_assessed", "entry_point": entry_point,
            "config_path": relative(controls["config"]),
            "config_sha256": checksum(controls["config"], "sha256"),
            "backend_revision": native["backend_revision"], "environment_ref": relative(runtime),
            "completed_at": native["completed_at"],
            "notes": "Mapped native provenance only; scientific readiness not assessed. "
                     "TCGA provenance covers declared paths and known local cohort candidates, "
                     "not a full runtime IO audit. " + "; ".join(warnings),
        },
        "artifacts": rows,
    }


def build(root: Path, run_dir: Path, entry_point: str, delivery: Path | None = None,
          parent_run_dir: Path | None = None, backend: str = "auto") -> dict:
    run_dir = Path(os.path.abspath(run_dir))
    run_dir.relative_to(root)
    if backend == "auto":
        found = [name for name, marker in (("rnaseq-templates", "run_manifest.csv"),
                                          ("tcga-toolkit", "run_metadata.json"))
                 if (run_dir / marker).exists()]
        if len(found) != 1:
            raise ValueError("Expected exactly one native backend marker; select --backend explicitly")
        backend = found[0]
    if backend == "rnaseq-templates":
        if entry_point.startswith("backend:") and not entry_point.startswith("backend:rnaseq-templates/"):
            raise ValueError("Entry point backend does not match rnaseq-templates")
        return build_rnaseq(root, run_dir, entry_point, delivery, parent_run_dir)
    if backend == "tcga-toolkit":
        if delivery or parent_run_dir:
            raise ValueError("TCGA registration accepts the native task bundle only. "
                             "Register each source run separately, then use artifact selections "
                             "for mixed-source delivery with the project manager.")
        return build_tcga(root, run_dir, entry_point)
    raise ValueError("Unsupported backend: " + backend)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--backend", choices=("auto", "rnaseq-templates", "tcga-toolkit"), default="auto")
    parser.add_argument("--run", required=True, help="Project-relative native run")
    parser.add_argument("--entry-point", required=True,
                        help="Actual project-relative source or backend:<backend-id>/<runner path>")
    parser.add_argument("--analysis-id", required=True)
    parser.add_argument("--delivery", help="Optional project-relative exported delivery")
    parser.add_argument("--parent-run-dir", help="Required registered parent for an RNAseq derivative")
    parser.add_argument("--output", required=True, help="New project-relative JSON; parent must exist")
    args = parser.parse_args()
    try:
        if args.project.is_symlink():
            raise ValueError("Project root must not be a symlink")
        root = args.project.resolve(strict=True)
        document = build(root, root / args.run, args.entry_point,
                         root / args.delivery if args.delivery else None,
                         root / args.parent_run_dir if args.parent_run_dir else None, args.backend)
        document["run"]["analysis_id"] = args.analysis_id
        output = root / args.output
        # Validate the parent without creating extra project directories.
        current = root
        for part in output.relative_to(root).parts:
            if part == "..":
                raise ValueError("Output parent traversal is not allowed")
            current = current / part
            if current.is_symlink():
                raise ValueError("Output contains a symlink")
        with output.open("x", encoding="utf-8") as handle:
            json.dump(document, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        print(json.dumps({"output": args.output, "artifacts": len(document["artifacts"]),
                          "scientific_readiness": "not_assessed"}))
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps({"error": str(exc)}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
