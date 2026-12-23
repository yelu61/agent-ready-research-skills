#!/usr/bin/env python3
"""Build a machine-readable personal profile index without reading project records.

The index is a navigational projection: it lists declared workspace tools and at
most one step per named project, pointing to the records that already own each
fact. It is not a project database, does not copy task state and does not verify
that a project's records are correct or current.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

SCHEMA = "personal-profile-index/v1"
INDEX_FILE = "profile-index.json"
MAX_INDEX_BYTES = 256 * 1024
STEP_ORDER = ("ask", "frontier", "local", "deliver")
INDEX_FIELDS = {"schema_version", "workspace_root", "updated_at", "step_order", "tools", "projects", "accepted_exceptions"}
OPTIONAL_INDEX_FIELDS = {"project_anchor", "as_of_when"}
TOOL_FIELDS = {"id", "kind", "claims", "entitlement", "render", "notes"}
PROJECT_FIELDS = {"id", "path", "step", "tool", "docs_root", "notes"}
CLAIM_RANK = {"primary": 0, "support": 1}
TOOL_KINDS = {"model", "tool", "chat"}
PROJECT_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class IndexError_(ValueError):
    """Raised when the index cannot be read or is structurally invalid."""


def nfc(value: str) -> str:
    return unicodedata.normalize("NFC", value)


def check_relative(value, field, allow_absolute=False):
    """Accept a normalized, non-hidden, workspace-relative POSIX path."""
    if not isinstance(value, str) or not value.strip():
        raise IndexError_(f"{field} must be a nonempty string")
    text = nfc(value.strip())
    if text.startswith(("/", "~", "\\")) or "\\" in text or "://" in text:
        if not (allow_absolute and text.startswith(("/", "~/")) and "\\" not in text and "://" not in text):
            raise IndexError_(f"{field} must be a relative workspace path, not {value!r}")
    parts = PurePosixPath(text).parts
    if not parts or any(part in ("", ".") or part == ".." or part.startswith(".") for part in parts):
        raise IndexError_(f"{field} must be normalized without hidden or parent segments: {value!r}")
    return text


def read_index(path: Path):
    if path.is_symlink() or not path.is_file():
        raise IndexError_("the personal profile index must be a regular JSON file, not a symlink")
    if path.stat().st_size > MAX_INDEX_BYTES:
        raise IndexError_(f"the index exceeds {MAX_INDEX_BYTES} bytes; keep it an index, not a record store")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise IndexError_(f"cannot read the personal profile index: {exc}") from exc


def resolve(root: Path, relative: str):
    """Resolve a relative declared path inside the workspace without following symlinks."""
    current = root
    for part in PurePosixPath(relative).parts:
        current = current / part
        if current.is_symlink():
            return None, False
    try:
        current.resolve(strict=False).relative_to(root.resolve())
    except (OSError, ValueError):
        return None, False
    return current, current.exists()


def inspect_project(root: Path, project):
    """Locate a declared project and its records without reading any record.

    Returns (project_dir, docs_dir, outside, docs_label, present). A project
    under project_anchor is located through its own absolute path; a project
    relative to the workspace is resolved inside it and refuses symlinks.
    """
    text = nfc(project["path"])
    anchored = text.startswith(("/", "~/")) and "\\" not in text and "://" not in text
    if anchored:
        project_dir = Path(text).expanduser()
        present = project_dir.is_dir()
    else:
        if Path(text).is_absolute():
            return None, None, False, text, False
        current = root
        for part in PurePosixPath(text).parts:
            current = current / part
            if current.is_symlink():
                return None, None, False, text, False
        project_dir = Path(text)
        present = current.is_dir()
    docs_root = project.get("docs_root") or ""
    docs_label = f"{project['path']}/{docs_root}" if docs_root else project["path"]
    docs_dir = project_dir / docs_root if anchored else root / (docs_root or project_dir)
    return project_dir, docs_dir, anchored, docs_label, present


def validate(document):
    """Structural validation only; no path is resolved and no record is read."""
    if not isinstance(document, dict):
        raise IndexError_("the personal profile index must be a JSON object")
    unknown = set(document) - INDEX_FIELDS - OPTIONAL_INDEX_FIELDS
    missing = INDEX_FIELDS - set(document)
    if unknown or missing:
        raise IndexError_(f"index fields differ: unexpected {sorted(unknown)}, missing {sorted(missing)}")
    if document["schema_version"] != SCHEMA:
        raise IndexError_(f"index schema_version must be {SCHEMA}")
    if not isinstance(document["updated_at"], str) or not document["updated_at"].strip():
        raise IndexError_("updated_at must be the ISO date of the last deliberate index edit")
    if document["step_order"] != list(STEP_ORDER):
        raise IndexError_(f"step_order must be exactly {list(STEP_ORDER)}")
    if not isinstance(document["workspace_root"], str) or not document["workspace_root"].strip():
        raise IndexError_("workspace_root must be a nonempty string")

    tools = document["tools"]
    if not isinstance(tools, list) or not tools:
        raise IndexError_("tools must be a nonempty list")
    tool_ids = []
    for tool in tools:
        if not isinstance(tool, dict):
            raise IndexError_("every tool entry must be an object")
        if set(tool) - TOOL_FIELDS or not {"id", "kind", "claims"} <= set(tool):
            raise IndexError_("a tool entry needs id, kind and claims; only entitlement, render and notes are optional")
        if not isinstance(tool["id"], str) or not PROJECT_ID.fullmatch(tool["id"]):
            raise IndexError_(f"tool id must be hyphen-case: {tool.get('id')!r}")
        if tool["id"] in tool_ids:
            raise IndexError_(f"duplicate tool id: {tool['id']}")
        tool_ids.append(tool["id"])
        if tool["kind"] not in TOOL_KINDS:
            raise IndexError_(f"tool {tool['id']} has an unsupported kind {tool['kind']!r}")
        claims = tool["claims"]
        if not isinstance(claims, list) or not claims or set(claims) - set(CLAIM_RANK):
            raise IndexError_(f"tool {tool['id']} needs claims drawn from {sorted(CLAIM_RANK)}")
    if "primary" not in tools[0]["claims"]:
        raise IndexError_("the first tool renders the workspace AGENTS.md; give it the primary claim")
    for tool in tools[1:]:
        if "primary" in tool["claims"]:
            raise IndexError_(f"only one primary tool is allowed; {tool['id']} also claims primary")

    projects = document["projects"]
    if not isinstance(projects, list):
        raise IndexError_("projects must be a list")
    project_ids = []
    for project in projects:
        if not isinstance(project, dict):
            raise IndexError_("every project entry must be an object")
        if set(project) - PROJECT_FIELDS or not {"id", "path", "step"} <= set(project):
            raise IndexError_("a project entry needs id, path and step; only tool, docs_root and notes are optional")
        if not isinstance(project["id"], str) or not PROJECT_ID.fullmatch(project["id"]):
            raise IndexError_(f"project id must be hyphen-case: {project.get('id')!r}")
        if project["id"] in project_ids:
            raise IndexError_(f"duplicate project id: {project['id']}")
        project_ids.append(project["id"])
        if project["step"] not in STEP_ORDER:
            raise IndexError_(f"project {project['id']} needs one step in {list(STEP_ORDER)}")
        check_relative(project["path"], f"projects[{project['id']}].path", allow_absolute=True)
        if project.get("docs_root") is not None:
            check_relative(project["docs_root"], f"projects[{project['id']}].docs_root")
        if project.get("tool") is not None and project["tool"] not in tool_ids:
            raise IndexError_(f"project {project['id']} names an unknown tool {project['tool']!r}")
    check_anchor(document)

    exceptions = document["accepted_exceptions"]
    if not isinstance(exceptions, list):
        raise IndexError_("accepted_exceptions must be a list")
    for item in exceptions:
        if not isinstance(item, dict) or set(item) - {"code", "reason", "project", "review_by"} or not {"code", "reason"} <= set(item):
            raise IndexError_("each accepted exception needs code and reason; project and review_by are optional")
        if item.get("project") is not None and item["project"] not in project_ids:
            raise IndexError_(f"accepted exception names an unknown project: {item['project']!r}")
    return document


def check_anchor(document):
    """Projects may sit outside the workspace only under one declared anchor.

    Projects on iCloud, an external disk or a synced folder have no path relative
    to the profile workspace. Recording them with a bare absolute path would hide
    that the workspace boundary is elsewhere, so an index that names such a path
    must declare the parent directory and the date the paths were last true.
    """
    anchor = document.get("project_anchor")
    paths = [project["path"] for project in document["projects"]]
    absolute = [path for path in paths if path.startswith(("/", "~/"))]
    if not absolute:
        return
    if not isinstance(anchor, str) or not anchor.startswith(("/", "~/")):
        raise IndexError_(
            f"{absolute[0]!r} is outside the workspace; declare project_anchor and as_of_when, "
            "or record a workspace-relative path")
    if not document.get("as_of_when"):
        raise IndexError_("an index with project_anchor must state as_of_when: when the paths were last true")
    prefix = anchor.rstrip("/") + "/"
    for project in document["projects"]:
        path = project["path"]
        if path.startswith(("/", "~/")) and path != anchor and not path.startswith(prefix):
            raise IndexError_(f"projects[{project['id']}].path is neither workspace-relative nor under project_anchor")


def check_repository(value):
    if value is None:
        return None
    if not isinstance(value, str):
        raise IndexError_("repository must be an https URL string or absent")
    parts = urlsplit(value)
    if parts.scheme != "https" or not parts.netloc:
        raise IndexError_("repository must be an https URL")
    return value


def scan(document, root: Path):
    """Report declarations that cannot be honored; never read record contents."""
    findings = []
    for tool in document["tools"]:
        for key in ("home", "roots"):
            if key not in tool:
                continue
            values = tool[key] if isinstance(tool[key], list) else [tool[key]]
            for value in values:
                if isinstance(value, str) and not value.startswith("<"):
                    _, present = resolve(root, check_relative(value, f"tools[{tool['id']}].{key}"))
                    if not present:
                        findings.append({"level": "info", "code": "tool-path-absent", "tool": tool["id"],
                                         "message": f"{value} is declared but absent; a path is not evidence of availability."})
    for project in document["projects"]:
        project_dir, docs_dir, outside, docs_label, present = inspect_project(root, project)
        if not present:
            findings.append({"level": "warn", "code": "project-absent", "project": project["id"],
                             "message": f"{project['path']} does not resolve to a directory."})
            continue
        if outside:
            findings.append({"level": "info", "code": "project-outside-workspace", "project": project["id"],
                             "message": f"{project['path']} is anchored outside the workspace; existence was checked, contents were not read."})
        if not docs_dir.is_dir():
            findings.append({"level": "info", "code": "records-absent", "project": project["id"],
                             "message": f"no records under {docs_label}; read nothing and do not invent state."})
            continue
        for name in ("PROJECT_STATUS.md", "DECISION_LOG.md", "TODO.md"):
            if not (docs_dir / name).is_file():
                findings.append({"level": "info", "code": "record-missing", "project": project["id"],
                                 "message": f"{docs_label}/{name} is absent."})
    accepted = {(item["code"], item.get("project")) for item in document["accepted_exceptions"]}
    return [item for item in findings if (item["code"], item.get("project")) not in accepted]


def summarize(document, findings):
    by_project = {}
    for item in findings:
        key = item.get("project", item.get("tool", ""))
        by_project.setdefault(key, []).append(item["code"])
    return {
        "schema_version": SCHEMA,
        "tools": [{"id": tool["id"], "kind": tool["kind"], "claims": tool["claims"]} for tool in document["tools"]],
        "projects": [
            {"id": project["id"], "step": project["step"], "records": project.get("docs_root") or project["path"],
             "findings": by_project.get(project["id"], [])}
            for project in document["projects"]
        ],
        "findings": findings,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", required=True, help="path to profile-index.json")
    parser.add_argument("--workspace-root", help="workspace root used to check declared paths; defaults to the index parent")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--check", action="store_true", help="exit 1 when a finding is at warn level or above")
    args = parser.parse_args(argv)

    index_path = Path(args.index).expanduser()
    root = Path(args.workspace_root).expanduser() if args.workspace_root else index_path.parent
    try:
        document = validate(read_index(index_path))
        if not root.is_dir():
            raise IndexError_(f"workspace root is not a directory: {root}")
    except (IndexError_, OSError) as exc:
        payload = {"ok": False, "error": str(exc)}
        print(json.dumps(payload, ensure_ascii=False) if args.json else f"ERROR: {exc}", file=sys.stderr)
        return 2

    findings = scan(document, root)
    report = summarize(document, findings)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"{SCHEMA} · {len(document['projects'])} project(s) · {len(document['tools'])} tool(s)")
        for item in findings:
            print(f"- [{item['level']}] {item['code']}: {item['message']}")
        if not findings:
            print("- no declared path problem found; record contents remain unread and unverified")
    blocking = [item for item in findings if item["level"] in ("warn", "error")]
    return 1 if args.check and blocking else 0


if __name__ == "__main__":
    raise SystemExit(main())
