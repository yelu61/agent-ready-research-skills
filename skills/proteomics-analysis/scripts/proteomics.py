#!/usr/bin/env python3
"""Portable, offline discovery, preflight, execution and integrity checks."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ENTRY = "templates/General/run_analysis.R"
SOURCES = {ENTRY, "templates/General/pipeline.R"} | {
    f"Proteomics_lib/{module}.R" for module in ("input", "model", "pathways", "report")
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for part in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()


def member(root, rel):
    path = Path(rel)
    require(rel and not path.is_absolute() and ".." not in path.parts
            and str(path) == rel and "\\" not in rel, f"unsafe path {rel!r}")
    current = root
    for part in path.parts:
        current = current / part
        require(not current.is_symlink(), f"unsafe symlink {rel}")
    return current


def discover(root=None, config=None):
    selected = root or os.environ.get("PROTEOMICS_TEMPLATES")
    if selected:
        candidates = [Path(selected).expanduser().resolve()]
    else:
        candidates = [Path.cwd().resolve()]
        starts = [Path.cwd().resolve()]
        if config:
            starts.append(config.resolve().parent)
        for current in starts:
            for parent in (current, *current.parents):
                candidates.extend([parent / "Proteomics-Templates",
                    parent / "Shared-Resources/Proteomics-Templates"])
        candidates.append(Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/Projects"
                          / "Shared-Resources/Proteomics-Templates")
    valid = set()
    for candidate in candidates:
        descriptor = candidate / "backend.json"
        if descriptor.is_file() and not descriptor.is_symlink():
            data = json.loads(descriptor.read_text(encoding="utf-8"))
            if (data.get("schema") == "proteomics-backend/v1" and data.get("runner") == ENTRY
                    and data.get("handoff") == "proteomics-handoff/v1"
                    and all(member(candidate, p).is_file() for p in SOURCES)):
                valid.add(candidate.resolve())
    require(len(valid) == 1, "need exactly one compatible Proteomics-Templates backend, specify --backend")
    return valid.pop()


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))


def audit(directory, source_hashes=None):
    root = directory.resolve(strict=True)
    files = {}
    for row in read_rows(member(root, "manifest.tsv")):
        rel = row["path"]
        path = member(root, rel)
        require(rel not in files and path.is_file() and path.stat().st_size == int(row["bytes"])
                and int(row["bytes"]) > 0 and digest(path) == row["sha256"], f"integrity failure {rel}")
        files[rel] = row["sha256"]
    required = {"preflight.json", "run.json", "backend.tsv", "inputs.tsv", "parameters.json",
                "sample_qc.tsv", "contrasts.tsv", "sessionInfo.txt", "handoff.json", "report.pdf",
                "REPORT.md", "samples.tsv", "features.tsv", "abundance_log2.tsv", "pathway_jobs.tsv"}
    require(required <= files.keys(), "missing required run artifacts")
    read = lambda rel: json.loads((root / rel).read_text(encoding="utf-8"))
    meta, handoff, params = read("run.json"), read("handoff.json"), read("parameters.json")
    require(meta["schema"] == "proteomics-run/v1" and meta["status"] == "complete", "incomplete run")
    require(handoff["schema"] == "proteomics-handoff/v1" and handoff["scale"] == "log2"
            and handoff["unit"] == "protein_group" and handoff["species"] == params["species"]
            and handoff["pairing_across_modalities"] == "unverified"
            and handoff["downstream_execution"] == "not_started", "invalid handoff")
    sources = {r["source"]: r["sha256"] for r in read_rows(root / "backend.tsv")}
    require(sources.keys() == SOURCES and (source_hashes is None or sources == source_hashes),
            "backend fingerprint mismatch")
    require({r["role"]: r["sha256"] for r in read_rows(root/"inputs.tsv")} == read("preflight.json")["hashes"],
            "input fingerprint mismatch")
    with (root/"report.pdf").open("rb") as pdf:
        require(pdf.read(5) == b"%PDF-", "invalid PDF")
    samples = read_rows(root / "samples.tsv")
    ids = [r["sample_id"] for r in samples]
    require(ids and len(set(ids)) == len(ids) == read("preflight.json")["samples"], "bad sample ids")
    with (root / "abundance_log2.tsv").open(encoding="utf-8") as f:
        require(f.readline().rstrip("\n").split("\t") == ["feature_id", *ids], "matrix order mismatch")
        observed = [line.split("\t")[0] for line in f]
    features = read_rows(root / "features.tsv")
    require(observed == [r["feature_id"] for r in features if r["identification_pass"] == "TRUE"],
            "matrix identifiers mismatch")
    contrasts = read_rows(root / "contrasts.tsv")
    require([r["id"] for r in contrasts] == [c["id"] for c in params["contrasts"]], "contrast coverage")
    exports = {"samples.tsv","features.tsv","abundance_log2.tsv","contrasts.tsv"}
    for row, ct in zip(contrasts, params["contrasts"]):
        name = "comparisons/" + row["id"] + "/"
        exports.update([name+"all.tsv",name+"ranked_genes.tsv"])
        require(all(row[k] == ct[k] for k in ("numerator","denominator")) and name+"design.tsv" in files
                and name+"discoveries.tsv" in files and name+"all.tsv" in files, "comparison metadata")
        if params.get("sensitivity"):
            require(name+"sensitivity.tsv" in files, "missing sensitivity")
        table = read_rows(root/(name+"all.tsv"))
        require([r["feature_id"] for r in table] == [r["feature_id"] for r in features]
                and sum(r["tested"]=="TRUE" for r in table) == int(row["tested"])
                and sum(r["fdr_hit"]=="TRUE" for r in table) == int(row["fdr_hits"]),
                "incomplete differential table")
    require(len(handoff["files"]) == len(exports) and {r["path"] for r in handoff["files"]} == exports
            and all(files.get(r["path"]) == r["sha256"] for r in handoff["files"]), "handoff checksum")
    for item in params.get("annotations", []):
        for suffix in (".tsv","_coverage.tsv"):
            require("extensions/"+item["name"]+suffix in files, "missing annotation")
    jobs = read_rows(root/"pathway_jobs.tsv")
    expected = {(r["id"], db["name"], task) for r in contrasts for db in params.get("collections", [])
                for task in ("GSEA", "ORA_higher","ORA_lower")}
    expected.update((r["id"],db["name"],"GSVA") for r in contrasts
                    for db in params.get("collections",[]) if db.get("gsva"))
    if not expected:
        expected = {(r["id"],"none","all") for r in contrasts}
    require(len(jobs)==len(expected) and {(j["contrast"],j["collection"],j["method"]) for j in jobs} == expected,
            "pathway coverage mismatch")
    for j in jobs:
        base = "comparisons/{contrast}/pathways/{collection}/".format(**j)
        if j["method"] == "all":
            require(j["state"] == "disabled", "unexpected pathway status")
            continue
        require(base+"coverage.tsv" in files, "missing pathway coverage")
        if j["method"] == "GSVA":
            require(base+"GSVA_features.tsv" in files and base+"GSVA_coverage.tsv" in files,
                    "missing scoring universe")
        if j["state"] == "complete":
            path = base+j["method"]+".tsv"
            require(path in files and len(read_rows(root/path))==int(j["terms"])>0, "missing pathway terms")
        else:
            require(j["state"]=="not_applicable" and j["reason"], "unresolved pathway job")
    return dict(status="integrity_verified", files=len(files), contrasts=len(contrasts),
                samples=len(ids), jobs=len(jobs), warnings=meta["warnings"],
                manifest_sha256=digest(root/"manifest.tsv"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for op in ("discover","check","run","audit"):
        s = sub.add_parser(op)
        if op != "audit":
            s.add_argument("--backend",type=Path)
        if op in ("check","run"):
            s.add_argument("config",type=Path)
        if op in ("run","audit"):
            s.add_argument("directory",type=Path)
    args = p.parse_args()
    if args.command == "audit":
        return audit(args.directory)
    if args.command == "run":
        require(not args.directory.exists() and not args.directory.is_symlink(), "new directory required")
    root = discover(args.backend, getattr(args,"config",None))
    hashes = {p:digest(root/p) for p in sorted(SOURCES)}
    r = shutil.which("Rscript")
    if args.command == "discover":
        return dict(backend=str(root), runtime=r, sources=hashes)
    require(r,"Rscript unavailable")
    cmd = [r,"--vanilla",str(root / ENTRY)]
    config = str(args.config.resolve(strict=True))
    info = json.loads(subprocess.check_output([*cmd,"check",config],text=True))
    require(info["status"]=="ready","preflight not ready")
    if args.command == "check":
        return info
    subprocess.run([*cmd,"run",config,str(args.directory.absolute())],check=True,stdout=sys.stderr)
    require(json.loads((args.directory/"preflight.json").read_text())["hashes"] == info["hashes"],
            "inputs changed between preflight and fit")
    return audit(args.directory,hashes)


if __name__ == "__main__":
    try:
        print(json.dumps(main(),indent=2,ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        sys.exit(f"ERROR: {exc}")
