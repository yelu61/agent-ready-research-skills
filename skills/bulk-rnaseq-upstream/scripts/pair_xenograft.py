#!/usr/bin/env python3
"""Bind two completed v1 component handoffs to one human-in-mouse split."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import re
import sys

from bulk_handoff import key_values, require, rows, sha256, unique, valid_id, validate

ROLES = {"human": "graft", "mouse": "host"}
BINS = ("host", "graft", "both", "neither", "ambiguous")
POLICY = "retain_for_qc_exclude_from_primary_counts"


def assignments(path):
    table = unique((r["sample"], r) for r in rows(
        path, ["sample", "input_pairs", *BINS, "classified_total"]))
    require(table, "empty species assignment")
    for name, row in table.items():
        require(valid_id(name) and Path(name).name == name and name not in {".", ".."},
                "unsafe sample name")
        require(all(re.fullmatch("[0-9]+", v) for k, v in row.items() if k != "sample"),
                "expected integer pair counts")
        require(sum(int(row[k]) for k in BINS) == int(row["input_pairs"]) == int(row["classified_total"])
                and min(int(row[k]) for k in ROLES.values()) > 0, f"invalid species totals: {name}")
    return table


def inspect_component(path, species, split, run, index, table):
    info = validate(path)
    role = ROLES[species]
    require(info["species"] == species and info["model_mode"] == "cross_species_component"
            and set(info["samples"]) == set(table), f"wrong {role} component or sample set")
    ref = key_values(path.parent / "reference.meta.tsv")
    for record in (index, run):
        require(record.get(role+"_reference_id", info["reference_id"]) == info["reference_id"]
                and record.get(role+"_label", species) == species, f"wrong {role} reference identity")
    fasta = {v for k, v in index.items() if re.fullmatch(role + "_fasta_[0-9]+_sha256", k)}
    require(ref["fasta_sha256"] in fasta, f"unmatched {role} genome fingerprint")
    meta = unique((r["sample"], r) for r in rows(path.parent / "samples.tsv"))
    for row in rows(path.parent / "sample_qc.tsv"):
        require(int(row["assigned_fragments"]) <= int(table[row["sample"]][role]),
                "assigned fragment count exceeds the classified input for " + row["sample"])
    hashes = unique((r["sample"], r) for r in rows(path.parent / "fastq_sha256.tsv"))
    for row in rows(path.parent / "sample_manifest.tsv"):
        name = row["sample"]
        require(valid_id(meta[name].get("animal_id")), "animal_id required for each xenograft sample")
        for mate in ("1","2"):
            file = split / "species_split" / f"{name}.{role}.{mate}.fq.gz"
            require(file.is_file() and not file.is_symlink() and Path(row["r"+mate]).name == file.name
                    and sha256(file) == hashes[name]["r"+mate+"_sha256"],
                    f"{role} split FASTQ mismatch: {name}/{mate}")
    return info, meta


def pair(split, human, mouse):
    paths = {"human": human, "mouse": mouse}
    sources = {"split": split/"run_manifest.tsv", "assignment": split/"qc/species_assignment.tsv"}
    run = key_values(sources["split"])
    require(run["model_mode"] == "cross_species" and run["host_label"] == "mouse" and
            run["graft_label"] == "human" and run["ambiguous_policy"] == POLICY, "wrong split roles or policy")
    sources["index"] = Path(run["xengsort_index_manifest"])
    before = {k: sha256(p) for k, p in sources.items()}
    require(before["index"] == run["xengsort_index_manifest_sha256"], "changed index manifest")
    index = key_values(sources["index"])
    table = assignments(sources["assignment"])
    require(str(len(table)) == run["sample_count"], "split sample count mismatch")
    components, metadata = {}, {}
    for species, path in paths.items():
        components[species], metadata[species] = inspect_component(path, species, split, run, index, table)
    h, m = components.values()
    require(h["run_id"] != m["run_id"] and h["reference_id"] != m["reference_id"]
            and h["experimental_unit"] == m["experimental_unit"], "component IDs or units inconsistent")
    # QC measurements may differ by species. All biological metadata must agree.
    def biological(d):
        return {k:v for k,v in d.items() if k not in {"rrna_percent", "duplication_percent"}}
    require(all(biological(metadata["human"][n]) == biological(metadata["mouse"][n]) for n in table),
            "component metadata differ")
    require(len({r["animal_id"] for r in metadata["human"].values()}) == len(table),
            "expected one specimen per animal for this integration")
    require(before == {k: sha256(p) for k, p in sources.items()}
            and all(sha256(p) == components[k]["manifest_sha256"] for k,p in paths.items()),
            "inputs changed during pairing")
    return {"schema":"bulk-xenograft-pair/v1", "roles":ROLES, "policy":POLICY,
            "sha256":before, "manifests":{k:v["manifest_sha256"] for k,v in components.items()},
            "qc_warnings":{k:v["qc_warnings"] for k,v in components.items()},
            "samples":sorted(table), "xengsort_version":run["xengsort_version"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("split","human","mouse","output"):
        parser.add_argument("--"+key, type=Path, required=True)
    a = parser.parse_args()
    try:
        evidence = pair(a.split, a.human, a.mouse)
        with a.output.open("x", encoding="utf-8") as handle:
            json.dump(evidence, handle, indent=2, sort_keys=True)
        print(f"Paired {len(evidence['samples'])} specimens. Review both species' QC before analysis.")
    except (OSError, KeyError, ValueError, csv.Error) as exc:
        print(f"Pairing blocked: {exc}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
