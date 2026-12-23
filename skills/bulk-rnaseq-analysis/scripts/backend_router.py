#!/usr/bin/env python3
"""Plan separate FASTQ processing and matrix/cohort analysis stages."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Iterable

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analysis_contract import INPUT_SCALES, scale_error


RNASEQ_SENTINELS = (
    "RNAseq_lib",
    "notebooks",
    "references/TEMPLATE_SELECTION.md",
)
UPSTREAM_SENTINELS = tuple(
    f"bulk-rnaseq/hisat2-featurecounts/scripts/{script}"
    for script in ("run_bulk_rnaseq_hisat2.sh", "build_bulk_handoff.py", "bulk_handoff.py",
                   "hisat2_paths.py")
)
UPSTREAM_ANALYSES = {"fastqc", "multiqc", "alignment", "hisat2", "featurecounts",
                     "quantification", "counts", "upstream"}
TCGA_SENTINELS = (
    "tcga_toolkit/VERSION",
    "tcga_toolkit/scripts/run_task.R",
    "tcga_toolkit/specs/README.md",
)

TCGA_SOURCES = {"tcga", "target", "gtex"}
TCGA_ANALYSES = {
    "audit-data",
    "clinical-association",
    "cnv",
    "cohort-qc",
    "drug-response",
    "external-validation",
    "gtex-compare",
    "immune-phenotype",
    "maf",
    "methylation",
    "mutation",
    "mutation-survival",
    "pan-cancer",
    "prepare-bulk-rna",
    "prognostic-model",
    "stage",
    "subtype",
    "survival-map",
    "tmb",
}
GENERIC_ANALYSES = {
    "qc",
    "deg",
    "deseq2",
    "enrichment",
    "geo",
    "gsea",
    "gsva",
    "limma-voom",
    "ora",
    "report",
    "survival",
    "time-course",
    "tme",
    "visualization",
    "wgcna",
}


def unique_paths(paths: Iterable[Path]) -> list[Path]:
    seen: set[str] = set()
    answer: list[Path] = []
    for path in paths:
        resolved = path.expanduser().resolve()
        key = str(resolved)
        if key not in seen:
            seen.add(key)
            answer.append(resolved)
    return answer


def candidates(repo_name: str, env_name: str, start: Path) -> list[Path]:
    values: list[Path] = []
    configured = os.environ.get(env_name)
    if configured:
        configured_path = Path(configured)
        values.append(configured_path)
        if repo_name == "TCGA" and configured_path.name == "tcga_toolkit":
            values.append(configured_path.parent)

    start = start.resolve()
    for parent in (start, *start.parents):
        if parent.name == repo_name:
            values.append(parent)
        values.append(parent / repo_name)
        if parent.name == "Projects":
            values.append(parent / "Shared-Resources" / repo_name)

    home = Path.home()
    for projects in (home / "Projects", home / "Library" / "Mobile Documents" /
                     "com~apple~CloudDocs" / "Projects"):
        values.append(projects / "Shared-Resources" / repo_name)
    values.extend(
        (
            home / "Projects" / repo_name,
            home / "Documents" / "Projects" / repo_name,
            home
            / "Library"
            / "Mobile Documents"
            / "com~apple~CloudDocs"
            / "Projects"
            / repo_name,
        )
    )
    return unique_paths(values)


def validate_root(path: Path, sentinels: tuple[str, ...]) -> bool:
    return path.is_dir() and all((path / sentinel).exists() for sentinel in sentinels)


def discover_one(
    repo_name: str, env_name: str, sentinels: tuple[str, ...], start: Path
) -> dict[str, object]:
    checked = candidates(repo_name, env_name, start)
    found = next((path for path in checked if validate_root(path, sentinels)), None)
    return {
        "found": found is not None,
        "root": str(found) if found else None,
        "configured_by": env_name if os.environ.get(env_name) else "auto-discovery",
        "required_sentinels": list(sentinels),
        "checked": [str(path) for path in checked],
    }


def repository_version(root: str | None, backend: str) -> str | None:
    if not root:
        return None
    repo = Path(root)
    if backend == "tcga-toolkit":
        version_file = repo / "tcga_toolkit" / "VERSION"
        return version_file.read_text(encoding="utf-8").strip()

    readme = repo / "README.md"
    if readme.exists():
        match = re.search(r"version-([0-9][0-9.]*)-", readme.read_text(encoding="utf-8"))
        if match:
            return match.group(1)
    return None


def discover(start: Path) -> dict[str, object]:
    upstream = discover_one("Upstream-Pipelines", "UPSTREAM_PIPELINES_ROOT",
                            UPSTREAM_SENTINELS, start)
    upstream.update(execution_ready=False, skill="bulk-rnaseq-upstream",
                    status="discovered-unverified" if upstream["found"] else "missing",
                    next_step="Check paired-end eligibility, tools, reference and --check-only before execution.")
    rnaseq = discover_one(
        "RNAseq-Templates", "RNASEQ_TEMPLATES_ROOT", RNASEQ_SENTINELS, start
    )
    tcga = discover_one("TCGA", "TCGA_TOOLKIT_ROOT", TCGA_SENTINELS, start)
    rnaseq["version"] = repository_version(rnaseq["root"], "rnaseq-templates")
    tcga["version"] = repository_version(tcga["root"], "tcga-toolkit")
    for item in (rnaseq, tcga):
        item["execution_ready"] = False
        item["status"] = "discovered-unverified" if item["found"] else "missing"
        item["next_step"] = ("Verify a backend lock and capability binding before execution."
                             if item["found"] else
                             "Planning/audit remain available. Obtain an authorized backend checkout or existing lock; no canonical public URL is assumed.")
    return {"upstream-pipelines": upstream, "rnaseq-templates": rnaseq, "tcga-toolkit": tcga}


def normalize_analyses(value: str) -> set[str]:
    return {
        item.strip().lower().replace("_", "-").replace(" ", "-")
        for item in value.split(",")
        if item.strip()
    }


def route(source: str, input_type: str, analyses: set[str]) -> dict[str, object]:
    source = source.lower()
    input_type = input_type.lower()
    tags = analyses & {"xenograft", "cdx", "pdx"}
    if tags:
        tasks = analyses - tags
        reads = source == "fastq" or input_type == "fastq"
        upstream_only = reads and bool(tasks) and tasks <= UPSTREAM_ANALYSES | {"qc"}
        plan = route(source, input_type, tasks if upstream_only else (tasks - {"general"}) | {"deg"})
        allowed = {"general", "qc", "deg", "deseq2", "enrichment", "ora", "gsea", "gsva", "report", "tme"}
        if reads:
            allowed |= UPSTREAM_ANALYSES
        if (tasks - allowed or source in TCGA_SOURCES or
                (not reads and input_type != "raw-counts")):
            plan["blocks"].append("Use paired-end human/mouse FASTQ or two separated raw-count matrices and General tasks.")
        plan.update(analyses=sorted(analyses), execution_ready=False,
                    blocked=bool(plan["blocks"]), needs_clarification=bool(plan["blocks"]))
        plan["xenograft"] = {
            "roles": {"human": "graft", "mouse": "host"},
            "split": "xengsort" if reads else "require-separated-counts",
            "pair": "pair_xenograft.py" if reads else None,
            "integration": None if upstream_only or plan["blocked"] else "run_xenograft.py",
        }
        if plan["blocked"]:
            plan["next_route"] = None
        elif plan.get("next_route"):
            plan["next_route"]["analyses"].append("xenograft")
        plan["reason"] = ("Confirm human graft and mouse host. Keep two components and one animal per specimen. "
                          "Review both species separately before exploratory integration.")
        return plan
    tcga_hits = sorted(analyses & TCGA_ANALYSES)
    generic_hits = sorted(analyses & GENERIC_ANALYSES)
    unknown_hits = sorted(analyses - TCGA_ANALYSES - GENERIC_ANALYSES)
    warnings: list[str] = []
    blocks: list[str] = []

    if source == "fastq" or input_type == "fastq":
        if source not in {"fastq", "local", "unknown", "geo", "external"} or input_type not in {"fastq", "unknown"}:
            blocks.append("FASTQ conflicts with the declared source or matrix scale.")
        # General's native handoff enters the DEG capability gate. Keep the
        # original request visible while using the gate name in the next step.
        requested = (analyses - {"general"}) | ({"deg"} if "general" in analyses else set())
        unsupported = requested - UPSTREAM_ANALYSES - GENERIC_ANALYSES
        if unsupported:
            blocks.append("Separate or clarify unsupported FASTQ tasks: " + ", ".join(sorted(unsupported)))
        downstream = sorted((requested & GENERIC_ANALYSES) - {"qc"})
        backends = ["upstream-pipelines"]
        if downstream and not blocks:
            backends.append("rnaseq-templates")
        return {
            "source": source, "input_type": "fastq", "analyses": sorted(analyses),
            "primary_backend": backends[0], "backends": backends,
            "first_skill": "bulk-rnaseq-upstream", "execution_ready": False,
            "handoff": "bulk-rnaseq-handoff/v1",
            "next_route": ({"source": "local", "input_type": "raw-counts",
                            "analyses": downstream, "skill": "bulk-rnaseq-analysis"}
                           if downstream and not blocks else None),
            "reason": "Paired-end bulk only. Run upstream preflight first. Verify the handoff and recheck matrix design before downstream execution.",
            "blocked": bool(blocks), "blocks": blocks, "warnings": [],
            "needs_clarification": bool(blocks),
        }
    if analyses & UPSTREAM_ANALYSES:
        blocks.append("Upstream tasks require an explicit FASTQ source or input type.")

    if unknown_hits:
        warnings.append(
            "Unrecognized analysis terms ignored in routing: "
            + ", ".join(unknown_hits)
            + ". Check for typos; known terms are listed in SKILL.md routing rules."
        )

    for task in sorted(analyses):
        problem = scale_error(task, input_type)
        if problem:
            blocks.append(problem)

    if source in TCGA_SOURCES:
        backends = ["tcga-toolkit"]
        reason = f"{source.upper()} is handled by the cohort-aware TCGA toolkit."
    elif tcga_hits and generic_hits:
        backends = ["rnaseq-templates", "tcga-toolkit"]
        reason = (
            "The request combines generic expression analysis with "
            f"TCGA-specialized tasks: {', '.join(tcga_hits)}."
        )
    elif tcga_hits:
        backends = ["tcga-toolkit"]
        reason = f"Specialized cancer-cohort tasks require the TCGA toolkit: {', '.join(tcga_hits)}."
    elif source in {"local", "geo", "external"} or generic_hits:
        backends = ["rnaseq-templates"]
        reason = "The request is a generic matrix-based bulk RNA-seq workflow."
    else:
        backends = []
        reason = "Source and requested analyses are insufficient for deterministic routing."

    return {
        "primary_backend": backends[0] if backends else None,
        "backends": backends,
        "source": source,
        "input_type": input_type,
        "analyses": sorted(analyses),
        "reason": reason,
        "warnings": warnings,
        "blocks": blocks,
        "needs_clarification": not backends,
        "blocked": len(blocks) > 0,
    }


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)

    discover_parser = commands.add_parser("discover", help="Find pipeline and analysis repositories")
    discover_parser.add_argument("--start", type=Path, default=Path.cwd())
    discover_parser.add_argument("--json", action="store_true")

    route_parser = commands.add_parser("route", help="Plan stages and backends")
    route_parser.add_argument(
        "--source",
        default="unknown",
        type=str.lower,
        choices=("fastq", "local", "geo", "tcga", "target", "gtex", "external", "unknown"),
    )
    route_parser.add_argument(
        "--input-type",
        default="unknown",
        type=str.lower,
        choices=(
            "fastq",
            *INPUT_SCALES,
            "maf",
            "cnv",
            "methylation",
            "clinical",
            "unknown",
        ),
    )
    route_parser.add_argument("--analyses", default="")
    route_parser.add_argument("--json", action="store_true")
    return root


def emit(payload: dict[str, object], as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    for key, value in payload.items():
        print(f"{key}: {value}")


def main() -> int:
    args = parser().parse_args()
    if args.command == "discover":
        emit(discover(args.start), args.json)
        return 0
    result = route(args.source, args.input_type, normalize_analyses(args.analyses))
    emit(result, args.json)
    if result["blocked"]:
        return 3
    return 2 if result["needs_clarification"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
