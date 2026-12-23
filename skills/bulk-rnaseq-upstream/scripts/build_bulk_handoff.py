#!/usr/bin/env python3
"""Internal hook for run_bulk_rnaseq_hisat2.sh. Publish only fully verified runs."""
from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import zipfile

from bulk_handoff import (FIELDS, FILES, QC, VERSION, key_values, percent, qc_status,
                          require, rows, samples, sha256, unique, validate)
from verify_reference_fingerprints import metadata


def write_table(path, header, data):
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(header)
        writer.writerows(data)


def check(env, output, names):
    for field in ("HANDOFF_SAMPLES", "HANDOFF_RUN_ID", "HANDOFF_SPECIES",
                  "HANDOFF_FEATURE_ID_TYPE", "HANDOFF_EXPERIMENTAL_UNIT"):
        require(env.get(field, "").strip(), f"{field} is required")
    require(not output.exists() or (output.is_dir() and not any(output.iterdir())),
            "HANDOFF requires a fresh OUTDIR")
    require(env.get("RUN_MULTIQC", "yes") == "yes", "HANDOFF requires RUN_MULTIQC=yes")
    for key in ("species", "feature_id_type", "experimental_unit"):
        require(env["HANDOFF_" + key.upper()] in FIELDS[key], f"invalid HANDOFF_{key.upper()}")
    require(env.get("STRANDEDNESS_SOURCE") in FIELDS["strandedness_source"] and
            Path(env.get("STRANDEDNESS_EVIDENCE", "")).is_file() and
            Path(env["STRANDEDNESS_EVIDENCE"]).stat().st_size, "review strandedness evidence first")
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", env["HANDOFF_RUN_ID"]), "invalid HANDOFF_RUN_ID")
    metadata(Path(env["REFERENCE_DIR"]) / "reference.meta.tsv")
    table = samples(Path(env["HANDOFF_SAMPLES"]), env["HANDOFF_EXPERIMENTAL_UNIT"])
    require(set(names) == set(table) and len(names) == len(table), "FASTQ and metadata samples differ")
    for name in names:
        require(not re.search(r"[\t\r\n/]", name), "invalid FASTQ sample name")
        for field in ("rrna_percent", "duplication_percent"):
            if table[name].get(field) not in (None, "NA", ""):
                percent(table[name][field])


def fingerprints(records):
    for row in records:
        yield [row["sample"], sha256(Path(row["r1"])), sha256(Path(row["r2"]))]


def start(env, prov, records):
    unit = env["HANDOFF_EXPERIMENTAL_UNIT"]
    table = samples(Path(env["HANDOFF_SAMPLES"]), unit)
    names = [r["sample"] for r in records]
    require(set(names) == set(table), "sample set changed after preflight")
    write_table(prov / "samples.tsv", table[names[0]].keys(), (table[n].values() for n in names))
    write_table(prov / "fastq_sha256.tsv", ["sample", "r1_sha256", "r2_sha256"], fingerprints(records))
    run = key_values(prov / "run_manifest.tsv")
    extra = {k: env["HANDOFF_" + k.upper()] for k in
             ("run_id", "species", "feature_id_type", "experimental_unit")}
    extra.update(command="bash run_bulk_rnaseq_hisat2.sh " + run["config"],
                 samples_sha256=sha256(prov / "samples.tsv"),
                 raw_samples_sha256=sha256(Path(env["HANDOFF_SAMPLES"])),
                 fastq_manifest_sha256=sha256(prov / "fastq_sha256.tsv"),
                 sample_manifest_sha256=sha256(prov / "sample_manifest.tsv"))
    with (prov / "run_manifest.tsv").open("a", encoding="utf-8", newline="") as f:
        csv.writer(f, delimiter="\t", lineterminator="\n").writerows(extra.items())


def gene_symbols(gtf):
    symbols = {}
    with gtf.open(encoding="utf-8") as f:
        for line in f:
            if line.startswith("#"):
                continue
            fields = line.rstrip("\n").split("\t")
            if len(fields) != 9 or fields[2] not in {"gene", "exon"}:
                continue
            attrs = dict(re.findall(r'(?:^|;)\s*(gene_id|gene_name)\s+"([^"]+)"', fields[8]))
            gene, symbol = attrs.get("gene_id"), attrs.get("gene_name")
            if gene:
                if symbol:
                    require(not symbols.get(gene) or symbols[gene] == symbol, f"ambiguous gene_name: {gene}")
                    symbols[gene] = symbol
                else:
                    symbols.setdefault(gene, "")
    return symbols


def matrices(counts, bundle, run, names, bams):
    symbols = gene_symbols(Path(run["gtf"]))
    with counts.open(encoding="utf-8") as f, (bundle / "counts.tsv").open("x", encoding="utf-8") as cf, \
            (bundle / "features.tsv").open("x", encoding="utf-8") as af:
        reader = csv.reader((line for line in f if not line.startswith("#")), delimiter="\t")
        require(next(reader, []) == ["Geneid", "Chr", "Start", "End", "Strand", "Length", *bams],
                "featureCounts columns/order differ from BAM manifest")
        matrix = csv.writer(cf, delimiter="\t", lineterminator="\n")
        annotation = csv.writer(af, delimiter="\t", lineterminator="\n")
        matrix.writerow(["feature_id", *names])
        annotation.writerow(["feature_id", "gene_symbol", "Length"])
        for row in reader:
            require(len(row) == len(bams) + 6 and row[0] in symbols, "invalid counts or missing GTF ID")
            symbol = row[0] if run["feature_id_type"] == "symbol" else symbols[row[0]]
            matrix.writerow([row[0], *row[6:]])
            annotation.writerow([row[0], symbol, row[5]])


def duplication(output, record, supplied):
    if supplied and supplied != "NA":
        return supplied, "sample_table"
    rates = []
    for key in ("r1", "r2"):
        stem = re.sub(r"(?i)\.(?:fastq|fq)(?:\.gz)?$", "", Path(record[key]).name)
        path = output / "fastqc_raw" / (stem + "_fastqc.zip")
        if not path.is_file():
            return "NA", "NA"
        with zipfile.ZipFile(path) as archive:
            name = next((n for n in archive.namelist() if n.endswith("/fastqc_data.txt")), None)
            if not name:
                return "NA", "NA"
            lines = archive.read(name).decode("utf-8").splitlines()
            value = next((s.split("\t")[1] for s in lines if s.startswith("#Total Deduplicated Percentage\t")), None)
            if not value:
                return "NA", "NA"
            rates.append(100 - percent(value))
    return sum(rates) / 2, "fastqc_raw_mate_mean"


def qc_rows(output, records, bams, table):
    summary = output / "counts/gene_counts.txt.summary"
    stats = unique((r["Status"], r) for r in rows(summary, ["Status", *bams]))
    require("Assigned" in stats, "missing featureCounts Assigned row")
    for record, bam in zip(records, bams):
        name = record["sample"]
        log = (output / "hisat2" / (name + ".hisat2.log")).read_text(encoding="utf-8")
        rates = re.findall(r"(?im)^\s*overall alignment rate:\s*([\d.]+)%\s*$", log)
        require(len(rates) == 1, f"missing or ambiguous HISAT2 alignment rate: {name}")
        alignment = percent(rates[0])
        require(all(re.fullmatch("[0-9]+", r[bam]) for r in stats.values()), "invalid assignment summary")
        total = sum(int(r[bam]) for r in stats.values())
        assigned = int(stats["Assigned"][bam])
        require(total > 0, f"no fragments: {name}")
        assignment = 100 * assigned / total
        rate, source = duplication(output, record, table[name].get("duplication_percent"))
        yield [name, alignment, assignment, assigned, table[name].get("rrna_percent") or "NA",
               rate, source, qc_status(alignment, assignment)]


def finish(output, prov, records):
    run = key_values(prov / "run_manifest.tsv")
    require(sha256(Path(run["config"])) == run["config_sha256"], "config changed during execution")
    require(sha256(prov / "sample_manifest.tsv") == run["sample_manifest_sha256"] and
            sha256(prov / "fastq_sha256.tsv") == run["fastq_manifest_sha256"], "sample provenance changed")
    require(sha256(Path(run["gtf"])) == metadata(Path(run["reference_meta"]))["gtf_sha256"],
            "GTF changed during execution")
    require([list(r.values()) for r in rows(prov / "fastq_sha256.tsv")] == list(fingerprints(records)),
            "FASTQ changed during execution")
    names = [r["sample"] for r in records]
    bams = [r["bam"] for r in records]
    target = output / "handoff"
    require(not target.exists(), "refusing to replace an existing bundle")
    with tempfile.TemporaryDirectory(dir=output, prefix=".handoff-") as temp:
        bundle = Path(temp) / "v1"
        bundle.mkdir()
        for filename in ("sample_manifest.tsv", "run_manifest.tsv", "tool_versions.tsv",
                         "samples.tsv", "fastq_sha256.tsv"):
            shutil.copyfile(prov / filename, bundle / filename)
        shutil.copyfile(run["reference_meta"], bundle / "reference.meta.tsv")
        shutil.copyfile(run["strandedness_evidence"], bundle / "strandedness_evidence")
        shutil.copyfile(output / "multiqc_report/multiqc_report.html", bundle / "multiqc_report.html")
        matrices(output / "counts/gene_counts.txt", bundle, run, names, bams)
        table = samples(bundle / "samples.tsv", run["experimental_unit"])
        write_table(bundle / "sample_qc.tsv", QC, qc_rows(output, records, bams, table))
        manifest = {k: run[k] for k in FIELDS if k in run}
        manifest.update(schema=VERSION, status="completed", failed_steps=[], input_scale="raw-counts",
                        count_semantics="featureCounts-paired-fragments", normalization="none",
                        files={f: sha256(bundle / f) for f in FILES})
        path = bundle / "manifest.json"
        path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        result = validate(path)
        if result["qc_warnings"]:
            print("QC WARN, review samples:", ", ".join(result["qc_warnings"]), file=sys.stderr)
        bundle.rename(target)
    print(f"{VERSION}: {target / 'manifest.json'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "start", "finish"))
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    try:
        output = Path(os.environ["OUTDIR"])
        if args.action == "check":
            check(os.environ, output, args.names)
        else:
            prov = output / "provenance"
            records = list(rows(prov / "sample_manifest.tsv", ["sample", "r1", "r2", "bam"]))
            require(records, "empty sample manifest")
            if args.action == "start":
                start(os.environ, prov, records)
            else:
                finish(output, prov, records)
    except (OSError, KeyError, ValueError, csv.Error, zipfile.BadZipFile) as error:
        print(f"HANDOFF {args.action} failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
