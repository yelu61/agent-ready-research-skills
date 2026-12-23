# Changelog — scrna-analysis-core

## 2026-11-11

### Added
- `references/integration-decision.md` — Batch integration decision tree, condition-aware integration, method trade-offs (Harmony / scVI / scANVI / BBKNN), and scib-metrics verification.
- `references/spatial-transcriptomics.md` — Spatial technologies (Visium / Xenium / MERFISH), spot deconvolution (RCTD, cell2location), spatial autocorrelation (Moran's I), and spatial ligand-receptor inference.
- `references/trajectory-and-velocity-limits.md` — Validity boundaries and claim limits for pseudotime trajectories and RNA velocity (stochastic / dynamic / CellRank).
- `references/workflow-stages.md`: Added Section 9 covering cell annotation quality hierarchy (L1–L4), uncertainty handling, circularity prevention, and doublet checks.

### Changed
- `SKILL.md`:
  - Updated Chinese keywords in frontmatter to include 空间转录组, 轨迹分析边界, 批次整合决策.
  - Added spatial transcriptomics, batch integration, and trajectory/velocity references to `## Route the Work`.
  - Added boundaries clarifying that this skill does not replace upstream spatial pipelines or assert unverified trajectory directions.

### Notes
- Initial changelog entry; previous changes not retroactively recorded.
- High-risk rules (experimental unit confounding, pseudobulk vs. single-cell inference, trajectory causality claims): review recommended annually or when community standards update.
