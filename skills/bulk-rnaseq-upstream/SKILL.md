---
name: bulk-rnaseq-upstream
description: Prepare and run reproducible paired-end short-read bulk RNA-seq upstream processing from FASTQ to gene-level integer counts using versioned shared references, HISAT2, featureCounts, optional trimming, and Xengsort for human-mouse mixtures. Use for raw-FASTQ upstream work; not for downstream differential analysis, single-cell, long-read, transcript-level quantification, or host-pathogen dual RNA-seq.
---

# Bulk RNA-seq upstream

Turn paired-end FASTQ into auditable gene-level integer counts. Determine the
sequence-source model before choosing a reference or executing a command.

When the request continues into General or requires a portable counts bundle,
follow [the v1 handoff](references/bulk-handoff.md) before preflight. Require
the reviewed sample sheet, unit, identifiers, reference and MultiQC. After
verification, pass the complete handoff directory to `bulk-rnaseq-analysis`
only if downstream work was requested. Keep separate execution records.

Resolve `scripts/`, `assets/`, and `references/` relative to the directory that
contains this `SKILL.md`; do not assume the bundled files were copied into the
analysis project. In the examples below, `SKILL_DIR` is that resolved directory.

## Reference contract

Read [reference management](references/reference_management.md) when selecting,
registering, building, or updating a reference. Use a versioned, read-only shared
`REFERENCE_DIR`; do not download or rebuild the same reference in every project.

The immutable reference unit is the exact FASTA, GTF, assembly, annotation
release, build parameters, and checksums. Build its HISAT2 index, FASTA index,
and transcript BED12 once. A reference update creates a new directory; it never
changes an existing bundle in place.

Read [common species references](references/common_species_reference_map.md)
when choosing an assembly or annotation source.

## Choose the model

Read [model and reference routing](references/model_reference_routing.md) when a
sample may contain more than one biological sequence source.

- `single_species`: one species, one reference, one count matrix.
- `same_species_mixture`: one reference; bulk alignment cannot separate its
  constituent cell types.
- `cross_species_component`: host or graft FASTQ already split by Xengsort.
- `custom_combined`: a validated host-plus-construct combined reference.
- `spike_in`: a validated host-plus-spike-in combined reference.

Reject unsplit `cross_species` and `host_pathogen` FASTQ from the single-reference
runner. Host-pathogen dual RNA-seq requires a dedicated workflow.

## Choose Aligner

Select the aligner based on the downstream workflow, not on familiarity. See
[aligner selection](references/aligner-selection.md) for the full decision
tree and per-aligner configuration notes.

| Downstream intent | Aligner | Count tool |
|---|---|---|
| Gene-level DESeq2 / limma-voom via raw counts | **HISAT2** (this skill) | featureCounts |
| Gene-level DESeq2 via tximport / tximeta | Salmon (quasi-mapping) | tximport |
| Novel splice junction discovery | STAR | featureCounts or STAR counts |
| Transcript-level DE (sleuth, swish) | Salmon or STAR + RSEM | tximport |

- **HISAT2**: splice-aware, fast, low memory (~8 GB for human), good for
  well-annotated genomes, gene-level integer counts. This skill's primary path.
- **STAR**: splice-aware, highest sensitivity, transcript-level output, required
  for RSEM; use when transcript-level quantification or novel splicing discovery
  is needed. Not implemented in this skill's scripts.
- **Salmon**: quasi-mapping, fastest, produces transcript-level TPM and
  NumReads; use when downstream DESeq2 uses `tximport`/`tximeta`. **Not**
  compatible with featureCounts-based integer counts; do not mix the two in the
  same project.

Decision shortcut: downstream DESeq2 via featureCounts → HISAT2; downstream
DESeq2 via tximport → Salmon + tximeta; novel splice discovery → STAR.

## Single-species or prepared component

1. Copy [the run configuration](assets/rnaseq.env.example) from `SKILL_DIR` into
   the analysis project. Treat it as trusted shell input because the runner
   sources it.
2. Set `MODEL_MODE`, `REFERENCE_DIR`, the expected reference IDs, FASTQ suffixes,
   output directory, and strandedness parameters.
3. Validate the central reference:

   ```bash
   set -a
   source rnaseq.env
   set +a
   bash "$SKILL_DIR/scripts/check_reference_layout.sh" "$REFERENCE_DIR"
   ```

4. Run the preflight, then execute the same configuration only after it passes:

   ```bash
   bash "$SKILL_DIR/scripts/run_bulk_rnaseq_hisat2.sh" rnaseq.env --check-only
   bash "$SKILL_DIR/scripts/run_bulk_rnaseq_hisat2.sh" rnaseq.env
   ```

Do not assume strandedness. Use a representative alignment and the bundle's
transcript BED12 with RSeQC, then keep HISAT2 and featureCounts settings paired
as `none/0`, `FR/1`, or `RF/2`. Set `STRANDEDNESS_SOURCE` to `rseqc` or
`library_protocol` and `STRANDEDNESS_EVIDENCE` to the reviewed output/protocol
file. Unknown or missing evidence blocks preflight, including an unstranded
`none/0` choice. The runner records the evidence checksum; it does not interpret
the evidence or certify that the chosen protocol applies to every sample.

## Human-mouse mixture

For a confirmed human-in-mouse CDX or PDX, offer the
[two-component handoff](references/xenograft.md) by default. Use one shared
animal table. Retain five-bin QC and run `scripts/pair_xenograft.py` to bind
the two completed handoffs to their split before General integration.
Stop after the requested component or upstream outputs when scope is narrower.

1. Build and freeze one Xengsort index for the selected human/mouse reference
   pair with `scripts/prepare_reference_xengsort.sh`.
2. Copy [the Xengsort configuration](assets/xenograft_human_mouse.env.example).
   Set host/graft labels and reference IDs to the intended direction. Preflight
   checks these against the index's schema-2 manifest and verifies both index
   files by SHA-256 before classifying any reads.
3. Preflight and run `scripts/split_xenograft_xengsort.sh`.
4. Run the HISAT2 runner separately on `.graft.1/2.fq.gz` and
   `.host.1/2.fq.gz`, using distinct reference bundles and output directories.

Primary counting excludes `both`, `ambiguous`, and `neither` reads. Preserve all
five bins for QC. Never merge human and mouse count rows by gene symbol.

## Reference provisioning

Use `scripts/prepare_reference_hisat2.sh` only when creating a new central
reference bundle. It is an administrative operation, not a per-project analysis
step. It must finish with a complete eight-file HISAT2 index, transcript BED12,
FASTA index, metadata, and source checksums.

## Output and safety invariants

- Preserve sample, run, tool-version, reference, alignment, featureCounts, and
  MultiQC provenance.
- Use a new output directory for a changed sample set or configuration.
- Do not delete FASTQ, BAM, reference, or classification bins automatically.
- Align/count only the current sample manifest's files, including after trimming.
- Require count columns to match that manifest's BAMs in order, unique gene rows,
  and non-negative integer counts before handoff. A zero-count sample still needs
  biological/QC review; structural validation is not a quality threshold.
- Run MultiQC after every pipeline and check that per-sample alignment rate
  ≥ 70%, rRNA contamination rate ≤ 30%, and duplication rate is recorded. Flag
  samples that fall outside these ranges; do not silently include them.
  Thresholds may be adjusted per assay type (see
  [references/qc-thresholds.md](references/qc-thresholds.md)).
- Keep project-authored upstream configs and launch wrappers in one
  `workflows/bulk-rnaseq-upstream/` root (avoid stacking round-based script
  directories), and isolate disposable pilot or trimming trials under
  `analysis/_scratch/`.
- After `bulk-rnaseq-handoff/v1` verification is accepted, clear
  `analysis/_scratch/` and explicitly review regenerable large intermediates
  (e.g., unsorted or temporary alignment files) before final archival—without
  deleting raw FASTQ, verified BAMs, or handoff provenance without
  authorization.

## Runtime and compatibility

Read [runtime and sources](references/runtime-and-sources.md) for external tools,
the tested boundary, method sources and compatibility changes. Reference metadata
now requires schema 2 and actual FASTA/GTF/BED12/FAI plus index fingerprints.
Legacy bundles fail with an actionable migration message; never manufacture a
new manifest to hide unknown source or build provenance.

For containerized execution, use the versioned images recorded in
[references/runtime-and-sources.md](references/runtime-and-sources.md). Prefer
Singularity/Apptainer in HPC environments; prefer Docker locally. Never mix
tool versions between reference build and analysis run.

## Scope boundary

This skill covers paired-end short-read bulk RNA-seq from FASTQ to gene-level
integer counts. It does not cover downstream differential expression, single-cell
RNA-seq, transcript-level quantification, or host-pathogen dual RNA-seq.

Long-read RNA-seq (ONT, PacBio) requires minimap2-based alignment and is not
supported by this skill. For long-read workflows, use a dedicated long-read skill.
