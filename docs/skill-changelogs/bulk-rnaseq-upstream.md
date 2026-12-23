# Changelog — bulk-rnaseq-upstream

## 2026-11-11

### Added
- `references/aligner-selection.md` — HISAT2 / STAR / Salmon quasi-mapping decision tree and constraints.
- `references/qc-thresholds.md` — Quantitative PASS / WARN / FAIL thresholds for MultiQC metrics, strandedness consistency, and xenograft binning.

### Changed
- `SKILL.md`:
  - Added `## Choose Aligner` decision tree and guidance before the single-species execution stage.
  - Added MultiQC / QC-threshold invariants to `## Output and safety invariants`.
  - Added container execution guidance (Docker / Singularity / Apptainer) to `## Runtime and compatibility`.
  - Added `## Scope boundary` section explicitly excluding long-read RNA-seq workflows.
- `scripts/validate_gene_counts.py`:
  - Added `check_multiQC_json()` function to extract and evaluate HISAT2 alignment rate and featureCounts assignment rate from MultiQC outputs.

### Notes
- Initial changelog entry; previous changes not retroactively recorded.
- High-risk rules (statistical gates, reference checksums, strandedness pairs): review recommended annually or when primary alignment toolchain updates.
