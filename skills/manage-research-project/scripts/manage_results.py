#!/usr/bin/env python3
"""Select portable current results, roll back one update, and freeze releases.

Registries remain append-only and are never edited here. All mutations are
explicit (--apply); archive-plan only reports references and never deletes.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

from project_contracts import (ContractError, collect_scope_files, load_json_object,
    portable_project_relative, resolve_project_relative, sha256_regular_file)
from project_map import load_map, overlaps, path_key
from register_run import append_runtime, read_registry

SCHEMA = "research-results-selection/v1"
MANIFEST = "RESULTS_MANIFEST.json"
BUNDLE_SCHEMA = "research-results-bundle/v1"
META = ".result-provenance"
STATE = "provenance/result-lifecycle"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
        separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def roots(root):
    mapping = load_map(root)
    result, native = "results", "analysis/runs"
    if mapping:
        result, native = mapping["results_root"], mapping["run_root"]
    else:
        layout = resolve_project_relative(root, "provenance/PROJECT_LAYOUT.json")
        if layout.exists():
            document = load_json_object(layout)
            if document.get("schema_version") != "research-project-layout/v2":
                raise ContractError("Unsupported project layout schema")
            result = document["curated_results_root"]
            native = document["native_run_root"]
    for value in (result, native):
        if portable_project_relative(value) != value or value == ".":
            raise ContractError("Layout roots must be normalized non-root paths")
        resolve_project_relative(root, value)
    if overlaps(result, native) or any(overlaps(result, name) for name in ("provenance", "releases")):
        raise ContractError("Results ownership overlaps native runs, provenance or releases")
    return result, native


def registry(root):
    result = []
    for name, key in (("ARTIFACTS.tsv", "artifact_id"), ("RUNS.tsv", "run_id")):
        _, rows = read_registry(root, name)
        rows = [r for r in rows if r[key] and r[key] != "TODO"]
        if len({r[key] for r in rows}) != len(rows):
            raise ContractError("Duplicate immutable registry identity: " + name)
        result.append({r[key]: r for r in rows})
    return tuple(result)


def ids(value):
    return [x for x in value.split(";") if x and x != "not_applicable"]


def closure(selected, artifacts, runs):
    artifact_ids, run_ids, pending = set(), set(), list(selected)
    while pending:
        aid = pending.pop()
        if aid in artifact_ids:
            continue
        if aid not in artifacts:
            raise ContractError("Unknown referenced artifact: " + aid)
        artifact_ids.add(aid)
        row = artifacts[aid]
        pending.extend(ids(row.get("parent_artifact_ids", "")))
        rid = row.get("run_id", "")
        if rid and rid not in run_ids:
            if rid not in runs:
                raise ContractError("Unknown referenced run: " + rid)
            run_ids.add(rid)
            pending.extend(ids(runs[rid].get("input_artifact_ids", "")))
    return artifact_ids, run_ids


def file_check(path, sha, size=None):
    actual_sha, actual_size = sha256_regular_file(path)
    if actual_sha != sha or (size is not None and actual_size != int(size)):
        raise ContractError("Checksum or size mismatch: " + str(path))
    return actual_sha, actual_size


def safe_copy(source, destination, sha, size):
    file_check(source, sha, size)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination, follow_symlinks=False)
    file_check(destination, sha, size)
    file_check(source, sha, size)


def normalized_destination(value):
    normalized = portable_project_relative(value)
    if value != normalized or normalized == ".":
        raise ContractError("Destination must be a normalized relative file path")
    if overlaps(normalized, MANIFEST) or overlaps(normalized, META):
        raise ContractError("Destination overlaps reserved results metadata")
    return normalized


def prepare(root, selection):
    if set(selection) != {"schema_version", "items"} or selection["schema_version"] != SCHEMA:
        raise ContractError("Expected research-results-selection/v1 and items")
    if not isinstance(selection["items"], list) or not selection["items"]:
        raise ContractError("Select at least one artifact")
    artifacts, runs = registry(root)
    items, paths = [], []
    for raw in selection["items"]:
        if not isinstance(raw, dict) or set(raw) - {"artifact_id", "destination", "collection", "label"}:
            raise ContractError("Invalid selection item")
        if not isinstance(raw.get("artifact_id"), str) or raw["artifact_id"] not in artifacts:
            raise ContractError("Unknown selected artifact")
        destination = normalized_destination(raw.get("destination"))
        if any(overlaps(destination, other) for other in paths):
            raise ContractError("Selected destinations overlap or alias")
        paths.append(destination)
        for name in ("collection", "label"):
            if name in raw and not isinstance(raw[name], str):
                raise ContractError(name + " must be text")
        artifact = artifacts[raw["artifact_id"]]
        run = runs.get(artifact["run_id"])
        if not run or run["execution_status"] != "completed" or run["exit_code"] not in ("", "0"):
            raise ContractError("Selected output requires a completed successful producing run")
        if artifact["artifact_id"] not in ids(run["output_artifact_ids"]):
            raise ContractError("Selected artifact is not a registered run output")
        source = resolve_project_relative(root, artifact["path"], must_exist=True)
        sha, size = file_check(source, artifact["sha256"], artifact["size_bytes"])
        items.append(dict(raw, destination=destination, source_path=artifact["path"],
            run_id=artifact["run_id"], sha256=sha, size_bytes=size))
    aids, rids = closure([i["artifact_id"] for i in items], artifacts, runs)
    # Ancestor input bytes are verified locally, but not duplicated into a
    # delivery. Their identities and hashes travel with the frozen registry rows.
    for aid in aids:
        row = artifacts[aid]
        file_check(resolve_project_relative(root, row["path"], must_exist=True), row["sha256"], row["size_bytes"])
    metadata, copies = [], []
    for rid in sorted(rids):
        run = runs[rid]
        for field in ("config_path", "invocation_path", "analysis_spec_path", "readiness_report_path", "log_path"):
            value = run.get(field, "")
            if not value or value == "not_applicable":
                continue
            source = resolve_project_relative(root, value, must_exist=True)
            sha, size = sha256_regular_file(source)
            expected = run.get(field.removesuffix("_path") + "_sha256", "")
            if expected and expected != sha:
                raise ContractError("Run metadata checksum mismatch: " + value)
            destination = f"{META}/{hashlib.sha256(rid.encode()).hexdigest()[:20]}/{field}"
            metadata.append({"destination": destination, "source_path": value,
                "run_id": rid, "sha256": sha, "size_bytes": size})
    manifest = {"schema_version": BUNDLE_SCHEMA, "items": sorted(items, key=lambda i: i["destination"]),
        "metadata_files": metadata, "artifacts": [artifacts[i] for i in sorted(aids)],
        "runs": [runs[i] for i in sorted(rids)], "scientific_readiness": "not_assessed"}
    manifest["manifest_sha256"] = digest(manifest)
    for item in manifest["items"] + metadata:
        copies.append((resolve_project_relative(root, item["source_path"], must_exist=True), item))
    return manifest, copies


def read_bundle(directory):
    path = resolve_project_relative(directory, MANIFEST, must_exist=True)
    document = load_json_object(path)
    claimed = document.get("manifest_sha256")
    if document.get("schema_version") != BUNDLE_SCHEMA or claimed != digest({k: v for k, v in document.items() if k != "manifest_sha256"}):
        raise ContractError("Results manifest digest or schema mismatch")
    required = {"schema_version", "items", "metadata_files", "artifacts", "runs", "scientific_readiness", "manifest_sha256"}
    if not required <= set(document) or set(document) - required - {"manual_files"}:
        raise ContractError("Unsupported results manifest fields")
    if not isinstance(document["items"], list) or not document["items"]:
        raise ContractError("Results manifest needs selected items")
    frozen_artifacts = {r["artifact_id"]: r for r in document["artifacts"]}
    frozen_runs = {r["run_id"]: r for r in document["runs"]}
    if len(frozen_artifacts) != len(document["artifacts"]) or len(frozen_runs) != len(document["runs"]):
        raise ContractError("Duplicate frozen registry identity")
    closure([i["artifact_id"] for i in document["items"]], frozen_artifacts, frozen_runs)
    for item in document["items"]:
        normalized_destination(item["destination"])
        row = frozen_artifacts[item["artifact_id"]]
        if item["source_path"] != row["path"] or item["sha256"] != row["sha256"] or str(item["size_bytes"]) != row["size_bytes"] or item["run_id"] != row["run_id"]:
            raise ContractError("Selected result differs from its frozen artifact identity")
    for item in document["metadata_files"]:
        if not item["destination"].startswith(META + "/"):
            raise ContractError("Metadata copy is outside reserved provenance directory")
    for item in document.get("manual_files", []):
        normalized_destination(item["destination"])
        if set(item) != {"destination", "sha256", "size_bytes", "origin"} or item["origin"] != "manual_unregistered":
            raise ContractError("Invalid manual file inventory")
    files, seen = file_records(document), []
    for item in files:
        destination = portable_project_relative(item["destination"])
        if destination == "." or overlaps(destination, MANIFEST) or any(overlaps(destination, p) for p in seen):
            raise ContractError("Invalid bundle file ownership")
        seen.append(destination)
        file_check(resolve_project_relative(directory, destination, must_exist=True), item["sha256"], item["size_bytes"])
    return document


def tree_files(directory):
    return collect_scope_files(directory, ["."], []) if directory.exists() else {}


def fingerprints(directory):
    return {name: sha256_regular_file(path) for name, path in tree_files(directory).items()}


def bundle_files(manifest):
    return [MANIFEST] + [x["destination"] for x in file_records(manifest)]


def file_records(manifest):
    return manifest["items"] + manifest["metadata_files"] + manifest.get("manual_files", [])


def build_stage(stage, current, old, manifest, copies):
    existing = tree_files(current)
    managed = set(bundle_files(old)) if old else set()
    unmanaged = set(existing) - managed
    wanted = bundle_files(manifest)
    for destination in wanted:
        if any(overlaps(destination, p) for p in unmanaged):
            raise ContractError("Refusing unmanaged file collision: " + destination)
    stage.mkdir()
    if current.exists():
        for directory in current.rglob("*"):
            if directory.is_dir():
                relative = directory.relative_to(current).as_posix()
                # Keep truly empty manual directories, not emptied managed
                # hierarchies left behind by earlier selections.
                contains_managed = any(Path(relative) in Path(p).parents for p in managed)
                if not contains_managed:
                    (stage / relative).mkdir(parents=True, exist_ok=True)
    for name in sorted(unmanaged):
        sha, size = sha256_regular_file(existing[name])
        safe_copy(existing[name], stage / name, sha, size)
    for source, item in copies:
        safe_copy(source, stage / item["destination"], item["sha256"], item["size_bytes"])
    write_json(stage / MANIFEST, manifest)
    read_bundle(stage)


def snapshot(source, destination, manifest):
    destination.mkdir()
    for item in file_records(manifest):
        safe_copy(resolve_project_relative(source, item["destination"], must_exist=True),
            destination / item["destination"], item["sha256"], item["size_bytes"])
    write_json(destination / MANIFEST, manifest)
    read_bundle(destination)


@contextmanager
def lock(root, apply):
    if not apply:
        yield
        return
    fcntl = append_runtime()
    provenance = resolve_project_relative(root, "provenance")
    provenance.mkdir(exist_ok=True)
    fd = os.open(provenance, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def publish(root, selection, apply=False, rollback=False):
    results, _ = roots(root)
    current = resolve_project_relative(root, results)
    state = resolve_project_relative(root, STATE)
    pending = state / "transaction.json"
    if pending.exists():
        raise ContractError("Interrupted result transaction: inspect provenance/result-lifecycle/transaction.json before restoring the saved tree")
    old = read_bundle(current) if (current / MANIFEST).exists() else None
    if rollback:
        previous = resolve_project_relative(root, STATE + "/previous", must_exist=True)
        manifest = read_bundle(previous)
        copies = [(resolve_project_relative(previous, i["destination"], must_exist=True), i)
            for i in file_records(manifest)]
    else:
        manifest, copies = prepare(root, selection)
    if not rollback:
        for source, _ in copies:
            if overlaps(source.relative_to(root).as_posix(), results):
                raise ContractError("Immutable result sources cannot live inside the current delivery directory")
    if old == manifest:
        return {"status": "unchanged", "apply": apply, "manifest_sha256": manifest["manifest_sha256"]}
    before = fingerprints(current)
    previous = resolve_project_relative(root, STATE + "/previous")
    if previous.exists():
        saved = read_bundle(previous)
        if set(tree_files(previous)) != set(bundle_files(saved)):
            raise ContractError("Rollback snapshot contains untracked files; preserve them before updating")
    # Check every unmanaged collision in a write-free dry run too.
    managed = set(bundle_files(old)) if old else set()
    for name in bundle_files(manifest):
        if (current / name).is_dir():
            raise ContractError("Refusing to replace an existing directory with a managed file: " + name)
        if any(overlaps(name, p) for p in set(before) - managed):
            raise ContractError("Refusing unmanaged file collision: " + name)
    if not apply:
        return {"status": "planned", "apply": False, "selected_files": len(manifest["items"]),
            "preserved_manual_files": len(set(before) - managed), "results_root": results}
    state.mkdir(parents=True, exist_ok=True)
    current.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=".results-stage-", dir=current.parent))
    stage, backup, previous_stage = work / "new", work / "old", work / "previous"
    try:
        build_stage(stage, current, old, manifest, copies)
        if old:
            snapshot(current, previous_stage, old)
        if fingerprints(current) != before:
            raise ContractError("Results changed during staging; refusing replacement")
        write_json(pending, {"results": results, "work": work.relative_to(root).as_posix(),
            "old_existed": current.exists(), "old_manifest_sha256": old.get("manifest_sha256") if old else None})
        if current.exists():
            os.replace(current, backup)
        try:
            os.replace(stage, current)
            if old:
                if previous.exists():
                    # Previous is generated, validated rollback content, never arbitrary user files.
                    read_bundle(previous)
                    shutil.rmtree(previous)
                os.replace(previous_stage, previous)
        except BaseException:
            if current.exists():
                os.replace(current, stage)
            if backup.exists():
                os.replace(backup, current)
            raise
        pending.unlink()
    finally:
        # Leave recovery bytes and journal on failure after mutation; ordinary
        # preflight failures and successful transactions leave no version pileup.
        if not pending.exists():
            shutil.rmtree(work)
    return {"status": "rolled_back" if rollback else "published", "apply": True,
        "selected_files": len(manifest["items"]), "results_root": results,
        "manifest_sha256": manifest["manifest_sha256"], "scientific_readiness": "not_assessed"}


def release(root, name, apply=False):
    if not isinstance(name, str) or portable_project_relative(name) != name or "/" in name or name.startswith("."):
        raise ContractError("Release name must be one non-hidden path component")
    results, _ = roots(root)
    current = resolve_project_relative(root, results, must_exist=True)
    original = read_bundle(current)
    manifest = dict(original)
    managed = {MANIFEST} | {i["destination"] for i in original["items"] + original["metadata_files"]}
    manual = []
    for relative, path in tree_files(current).items():
        if relative not in managed:
            normalized_destination(relative)
            sha, size = sha256_regular_file(path)
            manual.append({"destination": relative, "sha256": sha, "size_bytes": size, "origin": "manual_unregistered"})
    manifest["manual_files"] = manual
    manifest["manifest_sha256"] = digest({k: v for k, v in manifest.items() if k != "manifest_sha256"})
    before = fingerprints(current)
    destination = resolve_project_relative(root, "releases/" + name)
    if destination.exists():
        if read_bundle(destination) == manifest:
            return {"status": "unchanged", "apply": apply}
        raise ContractError("Release exists; immutable snapshots cannot be overwritten")
    if apply:
        if resolve_project_relative(root, STATE + "/transaction.json").exists():
            raise ContractError("Interrupted result transaction requires recovery first")
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = Path(tempfile.mkdtemp(prefix=".release-stage-", dir=destination.parent))
        try:
            snapshot(current, temporary / "bundle", manifest)
            if read_bundle(current) != original or fingerprints(current) != before:
                raise ContractError("Current selection changed during release")
            os.replace(temporary / "bundle", destination)
        finally:
            shutil.rmtree(temporary)
    return {"status": "released" if apply else "planned", "apply": apply,
        "release": destination.relative_to(root).as_posix(), "selected_files": len(manifest["items"]),
        "manual_files": len(manual)}


def native_directory(path, native_root):
    parts = Path(portable_project_relative(path)).parts
    root_parts = Path(native_root).parts
    if parts[:len(root_parts)] == root_parts and len(parts) > len(root_parts) + 1:
        return Path(*parts[:len(root_parts) + 1]).as_posix()
    for index, part in enumerate(parts[:-2]):
        if part in {"runs", "tcga_runs"}:
            return Path(*parts[:index + 2]).as_posix()
    return None


def archive_plan(root):
    root = root.resolve(strict=True)
    results, native = roots(root)
    if resolve_project_relative(root, STATE + "/transaction.json").exists():
        raise ContractError("Interrupted result transaction requires recovery before archive planning")
    artifacts, runs = registry(root)
    bundles, unresolved = [], []
    for relative in (results, STATE + "/previous"):
        directory = resolve_project_relative(root, relative)
        if (directory / MANIFEST).exists():
            document = read_bundle(directory)
            bundles.append((relative, document))
            unknown = set(tree_files(directory)) - set(bundle_files(document))
            unresolved.extend(relative + "/" + p for p in sorted(unknown))
        elif tree_files(directory):
            unresolved.append(relative + ": legacy contents have no results manifest")
    releases = resolve_project_relative(root, "releases")
    if releases.exists():
        for directory in sorted(releases.iterdir()):
            if directory.name.startswith(".release-stage-"):
                raise ContractError("Interrupted release staging requires review")
            if not directory.is_dir() or directory.is_symlink():
                raise ContractError("Unknown or unsafe release entry; review before archive planning")
            relative = directory.relative_to(root).as_posix()
            document = read_bundle(directory)
            bundles.append((relative, document))
            unknown = set(tree_files(directory)) - set(bundle_files(document))
            unresolved.extend(relative + "/" + p for p in sorted(unknown))
    protected_artifacts, protected_runs, protected_paths = set(), set(), set()
    for _, document in bundles:
        # Frozen rows are protected even if local registries were later damaged.
        frozen_artifacts = {r["artifact_id"]: r for r in document["artifacts"]}
        frozen_runs = {r["run_id"]: r for r in document["runs"]}
        aids, rids = closure([i["artifact_id"] for i in document["items"]], frozen_artifacts, frozen_runs)
        protected_artifacts.update(aids)
        protected_runs.update(rids)
        unresolved.extend("release manual file: " + i["destination"] for i in document.get("manual_files", []))
        for aid in aids:
            candidate = native_directory(frozen_artifacts[aid]["path"], native)
            if candidate:
                protected_paths.add(candidate)
    known = {}
    for artifact in artifacts.values():
        rid = artifact.get("run_id")
        candidate = native_directory(artifact["path"], native)
        if candidate:
            resolve_project_relative(root, candidate)
            known.setdefault(candidate, set()).add(rid)
            if rid in protected_runs:
                protected_paths.add(candidate)
    for rid, run in runs.items():
        for field in ("config_path", "log_path", "invocation_path"):
            value = run.get(field)
            if not value or value == "not_applicable":
                continue
            candidate = native_directory(value, native)
            if candidate:
                resolve_project_relative(root, candidate)
                known.setdefault(candidate, set()).add(rid)
                if rid in protected_runs:
                    protected_paths.add(candidate)
    candidates = [p for p in sorted(known) if not any(overlaps(p, q) for q in protected_paths)
        and not any(overlaps(p, q) for q in (results, "releases", "provenance"))]
    freshness = {"sha256": {}, "scope_files": {}}
    for relative in (results, STATE + "/previous", "releases"):
        directory = resolve_project_relative(root, relative)
        names = []
        for _, path in tree_files(directory).items():
            name = path.relative_to(root).as_posix()
            names.append(name)
            freshness["sha256"][name] = sha256_regular_file(path)[0]
        freshness["scope_files"][relative] = sorted(names)
    for name in ("provenance/ARTIFACTS.tsv", "provenance/RUNS.tsv"):
        path = resolve_project_relative(root, name, must_exist=True)
        freshness["sha256"][name] = sha256_regular_file(path)[0]
    return {"status": "plan_only", "project_root": str(root), "freshness": freshness,
        "protected_run_ids": sorted(protected_runs),
        "protected_native_directories": sorted(protected_paths), "candidate_native_directories": [] if unresolved else candidates,
        "unreferenced_registered_directories": candidates, "unresolved_manual_dependencies": unresolved,
        "archive_eligibility": "requires_manual_dependency_review" if unresolved else "registered_unreferenced_only",
        "protected_artifact_ids": sorted(protected_artifacts), "protected_bundles": [p for p, _ in bundles],
        "unknown_directories": "not selected; manual review required", "deleted_files": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    publish_parser = commands.add_parser("publish")
    publish_parser.add_argument("--selection", required=True)
    publish_parser.add_argument("--apply", action="store_true")
    rollback_parser = commands.add_parser("rollback")
    rollback_parser.add_argument("--apply", action="store_true")
    release_parser = commands.add_parser("release")
    release_parser.add_argument("--name", required=True)
    release_parser.add_argument("--apply", action="store_true")
    verify_parser = commands.add_parser("verify")
    verify_parser.add_argument("--bundle", help="Project-relative portable bundle; defaults to current results")
    commands.add_parser("archive-plan")
    args = parser.parse_args()
    try:
        if args.project.is_symlink():
            raise ContractError("Project root cannot be a symlink")
        root = args.project.resolve(strict=True)
        apply = getattr(args, "apply", False)
        with lock(root, apply):
            if args.command == "publish":
                selection = load_json_object(resolve_project_relative(root, args.selection, must_exist=True))
                outcome = publish(root, selection, apply)
            elif args.command == "rollback":
                outcome = publish(root, None, apply, rollback=True)
            elif args.command == "release":
                outcome = release(root, args.name, apply)
            elif args.command == "archive-plan":
                outcome = archive_plan(root)
            else:
                relative = args.bundle or roots(root)[0]
                document = read_bundle(resolve_project_relative(root, relative, must_exist=True))
                outcome = {"status": "verified", "selected_files": len(document["items"]),
                    "manifest_sha256": document["manifest_sha256"], "scientific_readiness": "not_assessed"}
        print(json.dumps(outcome, ensure_ascii=False, indent=2))
        return 0
    except (ContractError, OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
