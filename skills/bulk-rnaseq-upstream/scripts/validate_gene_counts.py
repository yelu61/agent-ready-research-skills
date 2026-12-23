#!/usr/bin/env python3
"""Check featureCounts sample identity and non-negative integer gene counts.

Also provides check_multiQC_json() to parse a MultiQC multiqc_data.json file
and report per-sample HISAT2 alignment rates and featureCounts assignment rates
against the QC thresholds defined in references/qc-thresholds.md.
"""

import argparse
import csv
import json
from pathlib import Path
import re
import sys


def validate(counts: Path, manifest: Path) -> tuple[int, int]:
    with manifest.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if reader.fieldnames != ["sample", "r1", "r2", "bam"]:
            raise ValueError("Sample manifest requires sample/r1/r2/bam columns")
        samples = list(reader)
    if not samples or any(None in row or any(not value for value in row.values()) for row in samples):
        raise ValueError("Sample manifest is empty or malformed")
    names = [row["sample"] for row in samples]
    bams = [str(Path(row["bam"]).resolve()) for row in samples]
    if len(set(names)) != len(names) or len(set(bams)) != len(bams):
        raise ValueError("Duplicate sample or BAM in manifest")
    with counts.open(encoding="utf-8", newline="") as handle:
        rows = csv.reader((line for line in handle if not line.startswith("#")), delimiter="\t")
        header = next(rows, [])
        if header[:6] != ["Geneid", "Chr", "Start", "End", "Strand", "Length"]:
            raise ValueError("Not a featureCounts gene table: invalid annotation columns")
        actual_bams = [str(Path(value).resolve()) for value in header[6:]]
        if actual_bams != bams:
            raise ValueError("Count sample columns/order do not match the current sample manifest")
        seen = set()
        for number, row in enumerate(rows, start=2):
            if len(row) != len(header) or not row[0] or row[0] in seen:
                raise ValueError(f"Malformed or duplicate gene row at line {number}")
            if any(not re.fullmatch(r"[0-9]+", value) for value in row[6:]):
                raise ValueError(f"Expected non-negative integer counts at line {number}")
            seen.add(row[0])
    if not seen:
        raise ValueError("Count table has no gene rows")
    return len(seen), len(samples)


def check_multiQC_json(mqc_json_path: Path) -> dict:
    """Parse a MultiQC multiqc_data.json file and assess per-sample QC status.

    Extracts HISAT2 overall alignment rates and featureCounts assignment rates
    from the ``report_saved_raw_data`` section of the MultiQC JSON output file,
    then classifies each sample using the thresholds from
    ``references/qc-thresholds.md``:

    Alignment rate:
      PASS  ≥ 70 %;  WARN  50–70 %;  FAIL  < 50 %.

    Assignment rate (featureCounts, when present):
      PASS  ≥ 50 %;  WARN  30–50 %;  FAIL  < 30 %.

    The overall sample status is the worst of the two individual statuses.

    Parameters
    ----------
    mqc_json_path:
        Path to ``multiqc_data.json`` produced by a MultiQC run.

    Returns
    -------
    dict
        ``{sample_name: {"alignment_rate": float,
                         "assignment_rate": float | None,
                         "status": "PASS" | "WARN" | "FAIL"}}``

    Raises
    ------
    OSError
        If the file cannot be opened.
    ValueError
        If the JSON is malformed or the expected HISAT2 section is absent.
    """

    def _level(rate: float, pass_thr: float, warn_thr: float) -> str:
        if rate >= pass_thr:
            return "PASS"
        if rate >= warn_thr:
            return "WARN"
        return "FAIL"

    _STATUS_ORDER = {"PASS": 0, "WARN": 1, "FAIL": 2}

    def _worst(a: str, b: str) -> str:
        return a if _STATUS_ORDER[a] >= _STATUS_ORDER[b] else b

    with mqc_json_path.open(encoding="utf-8") as fh:
        try:
            data = json.load(fh)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Cannot parse MultiQC JSON: {exc}") from exc

    raw = data.get("report_saved_raw_data", {})

    hisat2_section = raw.get("multiqc_hisat2")
    if not hisat2_section:
        raise ValueError(
            "multiqc_hisat2 section missing from report_saved_raw_data; "
            "ensure MultiQC was run with HISAT2 log files present."
        )

    fc_section = raw.get("multiqc_featureCounts")  # may be absent

    results: dict = {}

    for sample, metrics in hisat2_section.items():
        # MultiQC stores HISAT2 overall alignment rate as a percentage float
        aln_rate = float(metrics.get("overall_alignment_rate", 0.0))
        aln_status = _level(aln_rate, pass_thr=70.0, warn_thr=50.0)

        # featureCounts: MultiQC stores "percent_assigned" or similar
        assign_rate: float | None = None
        assign_status = "PASS"
        if fc_section and sample in fc_section:
            fc_metrics = fc_section[sample]
            # MultiQC key is "percent_assigned"
            raw_pct = fc_metrics.get("percent_assigned")
            if raw_pct is not None:
                assign_rate = float(raw_pct)
                assign_status = _level(assign_rate, pass_thr=50.0, warn_thr=30.0)

        overall = _worst(aln_status, assign_status)
        results[sample] = {
            "alignment_rate": aln_rate,
            "assignment_rate": assign_rate,
            "status": overall,
        }

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--counts", type=Path, required=False,
                        help="featureCounts gene count TSV to validate.")
    parser.add_argument("--sample-manifest", type=Path, required=False,
                        help="Sample manifest TSV (sample/r1/r2/bam columns).")
    parser.add_argument("--mqc-json", type=Path, required=False,
                        dest="mqc_json",
                        help="MultiQC multiqc_data.json to assess QC status.")
    parser.add_argument("--output", type=Path, required=False,
                        help="Write JSON QC report to this path "
                             "(requires --mqc-json).")
    args = parser.parse_args()

    exit_code = 0

    # --- count-matrix validation (original behaviour) ---
    if args.counts is not None or args.sample_manifest is not None:
        if args.counts is None or args.sample_manifest is None:
            print("--counts and --sample-manifest must be provided together.",
                  file=sys.stderr)
            return 1
        try:
            genes, samples = validate(args.counts, args.sample_manifest)
        except (OSError, ValueError) as exc:
            print(f"Invalid count output: {exc}", file=sys.stderr)
            exit_code = 1
        else:
            print(
                f"Count output verified: {genes} genes, "
                f"{samples} manifest-matched samples."
            )

    # --- MultiQC JSON assessment ---
    if args.mqc_json is not None:
        try:
            qc_results = check_multiQC_json(args.mqc_json)
        except (OSError, ValueError) as exc:
            print(f"MultiQC QC check failed: {exc}", file=sys.stderr)
            return 1

        any_fail = any(v["status"] == "FAIL" for v in qc_results.values())
        any_warn = any(v["status"] == "WARN" for v in qc_results.values())

        for sample, metrics in sorted(qc_results.items()):
            aln = f"{metrics['alignment_rate']:.1f}%"
            asgn = (
                f"{metrics['assignment_rate']:.1f}%"
                if metrics["assignment_rate"] is not None
                else "n/a"
            )
            print(
                f"[{metrics['status']:4}] {sample}  "
                f"alignment={aln}  assignment={asgn}"
            )

        if any_fail:
            print(
                "\nFAIL: one or more samples did not meet QC thresholds. "
                "Review before proceeding to differential analysis.",
                file=sys.stderr,
            )
            exit_code = 1
        elif any_warn:
            print(
                "\nWARN: one or more samples are in the warning range. "
                "Review before proceeding."
            )

        if args.output is not None:
            try:
                with args.output.open("w", encoding="utf-8") as fh:
                    json.dump(qc_results, fh, indent=2)
                print(f"QC report written to {args.output}")
            except OSError as exc:
                print(f"Cannot write output report: {exc}", file=sys.stderr)
                exit_code = 1

    if args.counts is None and args.mqc_json is None:
        parser.print_help()
        return 1

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
