#!/usr/bin/env python3
"""Create, verify, and materialize immutable external backend locks."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit


LOCK_SCHEMA = "research-backend-lock/v1"
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
SCP_GIT_RE = re.compile(r"^[A-Za-z0-9._-]+@[A-Za-z0-9.-]+:.+$")
BACKEND_SENTINELS = {
    "upstream-pipelines": ("bulk-rnaseq/hisat2-featurecounts/scripts/run_bulk_rnaseq_hisat2.sh",
                           "bulk-rnaseq/hisat2-featurecounts/scripts/build_bulk_handoff.py"),
    "rnaseq-templates": (
        "RNAseq_lib",
        "notebooks",
        "references/TEMPLATE_SELECTION.md",
    ),
    "tcga-toolkit": (
        "tcga_toolkit/VERSION",
        "tcga_toolkit/scripts/run_task.R",
        "tcga_toolkit/specs/README.md",
    ),
}


class BackendLockError(RuntimeError):
    pass


# Local runtime releases are identified by their bytes, never by a Git HEAD.
SNAPSHOT_SCHEMA = "research-backend-lock/v2"
UP = "bulk-rnaseq/hisat2-featurecounts/scripts/"
TCGA = "tcga_toolkit/"
PROFILES = {
    "tcga-toolkit": tuple(TCGA + pattern for pattern in (
        "VERSION", "scripts/*.R", "adapters/python/*.py", "specs/*.md", "references/*.md",
        "templates/*.json", "templates/*.txt", "templates/*.tsv",
    )),
    "rnaseq-templates": ("RNAseq_lib/*.R", "RNAseq_lib/resources/*", "templates/General/*.R",
                         "reports/*.Rmd", "reports/*.qmd", "tools/locked_general.R",
                         "tools/bulk_handoff.py", "tools/export_results.R", "environment/renv.lock"),
    "upstream-pipelines": (UP+"*.sh", UP+"*.py", UP+"lib/*.sh", "environment-bulk.yml",
                           "environment-bulk-core-osx-arm64.yml", "environment-bulk-osx-arm64.yml",
                           "environment-xengsort.yml"),
}
REQUIRED = {
    "tcga-toolkit": tuple(TCGA + name for name in (
        "VERSION", "references/task_index.md", "specs/README.md", "adapters/python/survival.py",
        "scripts/run_task.R", "scripts/common.R", "scripts/registry.R", "scripts/cohort.R",
        "scripts/inputs.R", "scripts/risk_core.R", "scripts/survival_core.R",
        "scripts/run_provenance.R", "scripts/task_audit_data.R", "scripts/validate_config.R",
        "scripts/list_tasks.R",
    )),
    "rnaseq-templates": ("RNAseq_lib/general_workflow.R", "RNAseq_lib/design_utils.R",
                         "templates/General/config.R", "templates/General/pipeline.R",
                         "templates/General/run_analysis.R","tools/bulk_handoff.py",
                         "tools/export_results.R", "tools/locked_general.R", "environment/renv.lock"),
    "upstream-pipelines": tuple(UP+f for f in ("run_bulk_rnaseq_hisat2.sh", "lib/common.sh",
                         "bulk_handoff.py", "build_bulk_handoff.py", "verify_reference_fingerprints.py",
                         "hisat2_paths.py", "check_reference_layout.sh")),
}


def digest_file(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def snapshot_lock(backend, files):
    if (not isinstance(backend,str) or backend not in PROFILES or not isinstance(files,dict)
            or not set(REQUIRED[backend]).issubset(files)):
        raise BackendLockError("Incomplete local runtime profile")
    for name,digest in files.items():
        if (not isinstance(name,str) or any(not p or p.startswith(".") for p in name.split("/"))
                or "\\" in name or not any(Path(name).match(pattern) and len(Path(name).parts) == len(Path(pattern).parts)
                                              for pattern in PROFILES[backend])
                or not isinstance(digest,str) or not re.fullmatch("[a-f0-9]{64}",digest)):
            raise BackendLockError("Invalid runtime member or fingerprint")
    payload = {"schema_version": SNAPSHOT_SCHEMA, "backend": backend, "files": files}
    key = hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return {**payload, "revision": "sha256:" + key, "source_url": "urn:sha256:" + key}


def verify_snapshot(lock, root):
    if lock != snapshot_lock(lock["backend"],lock["files"]):
        raise BackendLockError("Invalid runtime lock")
    if root.is_symlink() or not root.is_dir():
        raise BackendLockError("Expected an external release directory")
    actual = {}
    for path in root.rglob("*"):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise BackendLockError("Release contains a link or special file")
        # Finder may add this regular metadata file at any depth. Never skip links,
        # directories, executable dotfiles or other names sharing the prefix.
        if path.name == ".DS_Store":
            if not path.is_file():
                raise BackendLockError("Unexpected metadata directory in release")
            continue
        if path.is_file():
            actual[path.relative_to(root).as_posix()] = digest_file(path)
    if actual != lock["files"]:
        raise BackendLockError("Runtime release drift: changed, missing or additional files")
    return {"status":"verified","backend":lock["backend"],"revision":lock["revision"],"root":str(root.resolve())}


def source_lock(backend, root):
    """Identify selected source files without copying working data or creating a lockfile."""
    files = {}
    for pattern in PROFILES[backend]:
        for file in root.glob(pattern):
            if file.name.startswith("."):
                continue
            if file.resolve() != file or not file.is_file():
                raise BackendLockError("Source must be a regular file without linked components")
            files[file.relative_to(root).as_posix()] = digest_file(file)
    return snapshot_lock(backend, files)


def freeze(backend, root, cache):
    """Publish an allowlisted runtime in an external content-addressed directory."""
    root, cache = root.resolve(strict=True), cache.resolve()
    if cache.is_relative_to(root) or backend not in PROFILES:
        raise BackendLockError("Select a supported backend and an external cache")
    lock = source_lock(backend, root)
    destination = cache / backend / lock["revision"].split(":")[1]
    if destination.parent.is_symlink():
        raise BackendLockError("Linked release parent is not allowed")
    destination.parent.mkdir(parents=True,exist_ok=True)
    if not destination.exists():
        with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
            stage = Path(tmp) / "runtime"
            for name in lock["files"]:
                target = stage / name
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(root / name,target)
            verify_snapshot(lock,stage)
            stage.rename(destination)
    verify_snapshot(lock,destination)
    return lock,destination


def unique_fields(pairs):
    obj = {}
    for key,value in pairs:
        if key in obj:
            raise BackendLockError("Duplicate lock field")
        obj[key]=value
    return obj


def run_git(root: Path | None, *args: str) -> str:
    command = ["git"]
    if root is not None:
        command.extend(["-C", str(root)])
    command.extend(args)
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip()
        raise BackendLockError(f"git {' '.join(args)} failed: {detail}")
    return result.stdout.strip()


def validate_backend_root(root: Path, backend: str) -> Path:
    resolved = root.expanduser().resolve()
    sentinels = BACKEND_SENTINELS[backend]
    if not resolved.is_dir() or not all((resolved / item).exists() for item in sentinels):
        raise BackendLockError(
            f"{resolved} is not a valid {backend} root; missing required sentinels."
        )
    if not (resolved / ".git").exists():
        raise BackendLockError(f"{resolved} is not a Git checkout.")
    return resolved


def validate_source_url(value: str) -> str:
    if SCP_GIT_RE.fullmatch(value):
        return value
    try:
        parsed = urlsplit(value)
    except ValueError as exc:
        raise BackendLockError(f"Invalid backend source URL: {exc}") from exc
    if parsed.scheme not in {"https", "ssh", "git"} or not parsed.hostname:
        raise BackendLockError(
            "Backend source must be a cloneable HTTPS, SSH, git, or SCP-style Git URL."
        )
    if parsed.password or (parsed.scheme == "https" and parsed.username) or parsed.query or parsed.fragment:
        raise BackendLockError("Backend source URL must not contain credentials.")
    return value


def build_lock(backend: str, root: Path) -> dict[str, object]:
    checkout = validate_backend_root(root, backend)
    revision = run_git(checkout, "rev-parse", "HEAD").lower()
    if not COMMIT_RE.fullmatch(revision):
        raise BackendLockError("Backend HEAD is not a full Git commit hash.")
    dirty = run_git(checkout, "status", "--porcelain", "--untracked-files=all")
    if dirty:
        raise BackendLockError(
            "Backend checkout is dirty; commit or remove local changes before locking."
        )
    source_url = run_git(checkout, "config", "--get", "remote.origin.url")
    if not source_url:
        raise BackendLockError("Backend has no remote.origin.url.")
    return {
        "schema_version": LOCK_SCHEMA,
        "backend": backend,
        "source_url": validate_source_url(source_url),
        "revision": revision,
    }


def validate_lock(document: object) -> dict[str, str]:
    if not isinstance(document, dict):
        raise BackendLockError("Backend lock root must be a JSON object.")
    if document.get("schema_version") == SNAPSHOT_SCHEMA:
        if document != snapshot_lock(document.get("backend"),document.get("files")):
            raise BackendLockError("Local release identity mismatch")
        return document
    expected = {"schema_version", "backend", "source_url", "revision"}
    if set(document) != expected:
        raise BackendLockError(
            "Backend lock must contain exactly schema_version, backend, source_url, and revision."
        )
    if document.get("schema_version") != LOCK_SCHEMA:
        raise BackendLockError(f"Unsupported lock schema: {document.get('schema_version')!r}")
    backend = document.get("backend")
    if backend not in BACKEND_SENTINELS:
        raise BackendLockError(f"Unsupported backend: {backend!r}")
    source_url = document.get("source_url")
    revision = document.get("revision")
    if not isinstance(source_url, str):
        raise BackendLockError("source_url must be a string.")
    if not isinstance(revision, str) or not COMMIT_RE.fullmatch(revision):
        raise BackendLockError("revision must be a lowercase 40-character Git commit.")
    validate_source_url(source_url)
    return {
        "schema_version": LOCK_SCHEMA,
        "backend": backend,
        "source_url": source_url,
        "revision": revision,
    }


def read_lock(path: Path) -> dict[str, str]:
    if path.is_symlink() or not path.is_file():
        raise BackendLockError(f"Backend lock must be a regular file: {path}")
    try:
        document = json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=unique_fields)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise BackendLockError(f"Cannot read backend lock: {exc}") from exc
    return validate_lock(document)


def write_lock(path: Path, document: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8") as handle:
            json.dump(document, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
    except FileExistsError as exc:
        raise BackendLockError(f"Refusing to overwrite existing lock: {path}") from exc


def verify_checkout(
    lock: dict[str, str], root: Path, *, verify_source: bool = True
) -> dict[str, str]:
    if lock.get("schema_version") == SNAPSHOT_SCHEMA:
        return verify_snapshot(lock,root)
    checkout = validate_backend_root(root, lock["backend"])
    revision = run_git(checkout, "rev-parse", "HEAD").lower()
    if revision != lock["revision"]:
        raise BackendLockError(
            f"Backend revision drift: expected {lock['revision']}, found {revision}."
        )
    dirty = run_git(checkout, "status", "--porcelain", "--untracked-files=all")
    if dirty:
        raise BackendLockError("Backend checkout has uncommitted or untracked changes.")
    source_url = run_git(checkout, "config", "--get", "remote.origin.url")
    if verify_source:
        validate_source_url(source_url)
    if verify_source and source_url != lock["source_url"]:
        raise BackendLockError("Backend source drift: origin differs from the locked source.")
    return {
        "status": "verified",
        "backend": lock["backend"],
        "revision": revision,
        "root": str(checkout),
    }


def default_cache_root() -> Path:
    configured = os.environ.get("XDG_CACHE_HOME")
    if configured:
        base = Path(configured).expanduser()
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Caches"
    else:
        base = Path.home() / ".cache"
    return base / "agent-ready-research" / "backends"


def project_root_from_lock(lock_path: Path) -> Path | None:
    resolved = lock_path.expanduser().resolve()
    if (
        resolved.name == "backend.lock.json"
        and resolved.parent.parent.name == "workflows"
    ):
        return resolved.parent.parent.parent
    return None


def ensure_external_cache(lock_path: Path, cache_root: Path) -> Path:
    resolved = cache_root.expanduser().resolve()
    project_root = project_root_from_lock(lock_path)
    if project_root is not None:
        try:
            resolved.relative_to(project_root)
        except ValueError:
            pass
        else:
            raise BackendLockError(
                "Backend cache must be outside the project containing the lock."
            )
    return resolved


def materialize_lock(
    lock: dict[str, str],
    cache_root: Path,
    *,
    clone_source: str | None = None,
) -> dict[str, str]:
    if lock.get("schema_version") == SNAPSHOT_SCHEMA:
        destination = cache_root / lock["backend"] / lock["revision"].split(":")[1]
        return {**verify_snapshot(lock,destination),"status":"reused"}
    destination = cache_root / lock["backend"] / lock["revision"]
    if destination.exists():
        report = verify_checkout(
            lock, destination, verify_source=clone_source is None
        )
        report["status"] = "reused"
        return report

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(
        tempfile.mkdtemp(prefix=f".{lock['backend']}-", dir=destination.parent)
    )
    try:
        run_git(
            None,
            "clone",
            "--no-checkout",
            clone_source or lock["source_url"],
            str(temporary),
        )
        run_git(temporary, "checkout", "--detach", lock["revision"])
        verify_checkout(lock, temporary, verify_source=clone_source is None)
        os.replace(temporary, destination)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise
    return {
        "status": "materialized",
        "backend": lock["backend"],
        "revision": lock["revision"],
        "root": str(destination),
    }


def emit(payload: dict[str, object], as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        for key, value in payload.items():
            print(f"{key}: {value}")


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)

    snapshot = commands.add_parser("freeze",help="Create an explicit, content-addressed local release")
    snapshot.add_argument("--backend",choices=sorted(PROFILES),required=True)
    snapshot.add_argument("--root",type=Path,required=True)
    snapshot.add_argument("--cache-root",type=Path)
    snapshot.add_argument("--output",type=Path,required=True)
    snapshot.add_argument("--json",action="store_true")

    create = commands.add_parser("create", help="Create a non-overwriting backend lock")
    create.add_argument("--backend", choices=sorted(BACKEND_SENTINELS), required=True)
    create.add_argument("--root", type=Path, required=True)
    create.add_argument(
        "--output",
        type=Path,
        default=Path("workflows/bulk-rnaseq/backend.lock.json"),
    )
    create.add_argument("--json", action="store_true")

    verify = commands.add_parser("verify", help="Verify a checkout against a lock")
    verify.add_argument("--lock", type=Path, required=True)
    verify.add_argument("--root", type=Path, required=True)
    verify.add_argument("--tcga-source", type=Path,
                        help="Also match TCGA runtime members in a separate data-bearing source tree")
    verify.add_argument("--json", action="store_true")

    materialize = commands.add_parser(
        "materialize", help="Clone and detach the locked backend in an external cache"
    )
    materialize.add_argument("--lock", type=Path, required=True)
    materialize.add_argument("--cache-root", type=Path)
    materialize.add_argument("--json", action="store_true")
    return root


def main() -> int:
    args = parser().parse_args()
    try:
        if args.command == "freeze":
            cache = ensure_external_cache(args.output,args.cache_root or default_cache_root())
            lock, release = freeze(args.backend,args.root,cache)
            write_lock(args.output,lock)
            emit({"status":"frozen","root":str(release),"revision":lock["revision"],
                  "members":len(lock["files"]),"path":str(args.output)},args.json)
            return 0
        if args.command == "create":
            lock = build_lock(args.backend, args.root)
            write_lock(args.output, lock)
            emit({"status": "created", "path": str(args.output), **lock}, args.json)
            return 0
        lock = read_lock(args.lock)
        if args.command == "verify":
            report = verify_checkout(lock, args.root)
            if args.tcga_source is not None:
                if lock["backend"] != "tcga-toolkit" or lock["schema_version"] != SNAPSHOT_SCHEMA:
                    raise BackendLockError("--tcga-source requires a local TCGA runtime lock")
                source = args.tcga_source.expanduser().resolve(strict=True)
                if source_lock("tcga-toolkit", source) != lock:
                    raise BackendLockError("TCGA source runtime differs from the locked release")
                report["tcga_source"] = "matched"
            emit(report, args.json)
            return 0
        cache_root = ensure_external_cache(
            args.lock, args.cache_root or default_cache_root()
        )
        emit(materialize_lock(lock, cache_root), args.json)
        return 0
    except (BackendLockError, OSError) as exc:
        if getattr(args, "json", False):
            emit({"status": "error", "error": str(exc)}, True)
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 4 if args.command == "verify" else 1


if __name__ == "__main__":
    raise SystemExit(main())
