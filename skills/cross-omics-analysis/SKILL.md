---
name: cross-omics-analysis
description: "Compare completed bulk RNA and quantitative protein studies across matched conditions, time contrasts or documented split specimens. Use for RNA–Protein concordance, 转录组与蛋白组联合分析、四象限、九宫格、跨组学时间趋势和样本配对核查. Exclude single-layer differential analysis, raw spectra or FASTQ processing, TCGA cohort construction and other modality combinations."
---

# Cross-omics analysis

Establish what is comparable before running. Inspect sample tables, source descriptions, material or compartment, species, timepoint, experimental unit and contrast definitions. A request for planning or interpretation does not authorize refitting either layer.

1. Require comparable conditions and a shared biological question for direct effect comparisons. Confirm the reference and numerator, covariates and missing-value treatment in each layer. Separate cargo and recipient responses, unrelated cohorts, mismatched times or species need a different design. Do not relabel them as a matched contrast.
2. Use condition-level comparison for the same biological perturbation when specimen matching is absent. For requested sample correlations require explicit evidence per pair and independent units within each arm. Do not infer pairs from labels, column positions, equal counts or matching batch numbers. If evidence is missing, explain what is missing. Continue a justified condition comparison separately when requested.
3. Read [Native inputs and analysis](references/general.md) to map the original, complete General outputs. Use [Runtime and provenance](references/runtime-and-sources.md) for discovery and CLI execution. If a parent is missing, explain the required files and support input review without installing software, inventing IDs or silently running new upstream models.
4. Place source and config under the study's established layout, using `workflows/cross-omics/` for a new formal project. Use a fresh `analysis/runs/cross-omics__<label>/` outside both parents. For validation of historical work, use an isolated scratch project. Check and audit outputs. Preserve previous analyses and provenance.
5. Return comparison orientation, mapping losses, shared denominator, layer-specific filters, concordance counts and correlation unit. Inspect the plots and test sensitivity to the shared background across time. Preserve missing tests. Explain whether sample analysis was possible and why. Correlation across genes is descriptive. Neither a discordant estimate nor a one-layer discovery proves post-transcriptional regulation. No automatic cross-species mapping, clinical interpretation or mechanism claims.

Before external sharing, apply Gate 1–3 hygiene: confirm no local absolute paths leak in summaries/manifests, visually inspect rendered PDF/PPTX figures for overlaps or clipping, and verify Clean-ZIP hygiene (single canonical version, 0 symlinks/junk, permissions `>= 0644`, closed-loop `SHA256SUMS.txt`). Optional `panels` may carry `resource_id` + `sha256` from a pre-baked bundle; reuse a sibling `Omics-Delivery` checkout when available without hard coupling.
