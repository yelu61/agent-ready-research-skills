# Aligner Selection for Bulk RNA-seq

Last checked: 2026-11-11.

## Decision tree

Choose based on the downstream workflow, not on familiarity alone.

| Downstream intent | Recommended aligner | Count tool | Notes |
|---|---|---|---|
| Gene-level DESeq2 / limma-voom via raw counts | HISAT2 | featureCounts | This skill's primary supported path |
| Gene-level DESeq2 via tximport/tximeta | Salmon (quasi-mapping) | tximport | Transcript-level NumReads collapsed to gene level; integer-like after rounding |
| Transcript-level DE (sleuth, swish) | Salmon or STAR + RSEM | tximport | Not implemented by this skill |
| Novel splice junction discovery | STAR | featureCounts or STAR counts | STAR 2-pass mode; more memory required |
| Allele-specific expression | STAR + WASP | custom | Out of scope; requires phased reference |

## HISAT2 (this skill's primary path)

**Use when**: gene-level counts are the final deliverable and the genome is well-annotated.

Advantages:
- Low memory footprint (~8 GB for human genome)
- Fast per-sample runtime
- SNP-aware mode available for improved mapping
- Straightforward strandedness assessment with RSeQC

Limitations:
- Gene-level only by default; transcript-level inference requires additional tools
- Less sensitive than STAR for novel splice junctions

Configuration anchors: `run_bulk_rnaseq_hisat2.sh` and the env template in `assets/rnaseq.env.example`.

## STAR

**Use when**: transcript-level quantification or novel splice junction discovery is required. STAR is NOT implemented in this skill's scripts.

Advantages:
- Highest sensitivity for splice junction detection
- Generates splice junction catalog for 2-pass alignment
- Required for RSEM and STARsolo

Memory requirement: ~32 GB RAM for human genome (2-pass mode).

## Salmon (quasi-mapping)

**Use when**: the downstream DESeq2 workflow uses `tximport` or `tximeta` to import estimated counts.

Advantages:
- Fastest runtime (minutes per sample)
- Fragment-level equivalence class inference
- Accurate TPM and NumReads without full alignment

Important constraints:
- Requires a **decoy-aware** index (genome + transcriptome)
- NumReads are **not** identical to featureCounts integer counts; do not mix the two in the same project without explicit bridge
- Do not route Salmon output directly into DESeq2 without tximport; raw TPM is not a valid DESeq2 input

## Strandedness applies to all aligners

Determine strandedness from a representative alignment regardless of the aligner chosen. The RSeQC `infer_experiment.py` output categories differ slightly between aligners; apply the FR/RF/unstranded mapping to the equivalent tool parameter (featureCounts `-s`, Salmon `--libType`, STAR `--outSAMstrandField`).

## Switching aligners mid-project

Switching aligner invalidates all existing count matrices. Create a new reference bundle entry and a new run directory. Never mix HISAT2 counts and Salmon NumReads in the same DEG analysis.
