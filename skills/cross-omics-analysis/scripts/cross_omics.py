#!/usr/bin/env python3
"""Locate a trusted CrossOmics-Templates checkout and use its native CLI."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

REQUIRED = {
    "schema": "cross-omics-backend/v1",
    "entry": "crossomics",
    "config": "rna-protein/v1",
    "rna": "RNAseq-Templates/General",
    "protein": "proteomics-handoff/v1",
    "output": "cross-omics-run/v1",
}
FILES = ["backend.json"] + [
    "crossomics/" + n + ".py"
    for n in ("__init__", "__main__", "parents", "analysis", "workflow", "report")
]


def fingerprint(root):
    return {k: hashlib.sha256((root / k).read_bytes()).hexdigest() for k in FILES}


def discover(backend):
    specific = backend or os.environ.get("CROSSOMICS_TEMPLATES")
    if specific:
        roots = [Path(specific).expanduser().resolve()]
    else:
        roots = [
            Path.home()
            / "Library/Mobile Documents/com~apple~CloudDocs/Projects/Shared-Resources/CrossOmics-Templates"
        ]
        root = Path.cwd()
        if root.name == "CrossOmics-Templates":
            roots.append(root)
        roots.extend(
            parent / "Shared-Resources/CrossOmics-Templates" for parent in (root, *root.parents)
        )
    valid = set()
    for root in roots:
        if (root / "crossomics").is_symlink() or not all(
            (root / f).is_file() and not (root / f).is_symlink() for f in FILES
        ):
            continue
        meta = json.loads((root / "backend.json").read_text(encoding="utf-8"))
        if isinstance(meta, dict) and all(meta.get(k) == v for k, v in REQUIRED.items()):
            valid.add(root.resolve())
    if len(valid) != 1:
        raise ValueError("Specify exactly one compatible trusted repository using --backend PATH")
    return valid.pop()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    subs = cli.add_subparsers(dest="op", required=True)
    for op in ("discover", "check", "run", "audit"):
        sub = subs.add_parser(op)
        sub.add_argument("--backend", type=Path)
        if op != "discover":
            sub.add_argument("path", type=Path)
        if op == "run":
            sub.add_argument("out", type=Path)
    a = cli.parse_args()
    if a.op == "run" and (a.out.exists() or a.out.is_symlink()):
        raise ValueError("Choose a fresh output directory")
    root = discover(a.backend)
    identity = fingerprint(root)
    engine = os.environ.get("CROSSOMICS_PYTHON") or (
        sys.executable if sys.version_info >= (3, 11) else shutil.which("python3.11")
    )
    if a.op == "discover":
        print(json.dumps({"backend": str(root), "python": engine, "sha256": identity}, indent=2))
        return 0
    if not engine:
        raise ValueError("Set CROSSOMICS_PYTHON to Python 3.11+ with the backend dependencies")
    cmd = [engine, "-B", "-m", "crossomics", a.op, str(a.path.resolve(strict=True))]
    if a.op == "run":
        cmd.append(str(a.out.absolute()))
    result = subprocess.run(cmd, cwd=root, stdout=subprocess.PIPE, text=True)
    if result.returncode:
        return result.returncode
    if fingerprint(root) != identity:
        raise ValueError("Backend changed during execution. Review provenance before use.")
    print(result.stdout, end="")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as exc:
        sys.exit(f"ERROR: {exc}")
