# Changelog — bulk-rnaseq-analysis

## 2026-11-11

### Added
- `references/enrichment-decision-tree.md` — ORA / GSEA / GSVA / ssGSEA decision tree, gene universe constraints, database selection, and reporting rules.
- `references/survival-analysis-gates.md` — 7 design gates (time zero, endpoint validity, non-informative censoring, competing risks, EPV, cutoff discipline, external validation).
- `references/prediction-model-calibration.md` — Discrimination vs. calibration requirements (E:O ratio, calibration plot) and external validation boundaries.

### Changed
- `SKILL.md`:
  - Added cross-reference to `enrichment-decision-tree.md` in Scientific guardrails.
  - Added survival analysis design gate requirements in Scientific guardrails.
  - Added prediction model calibration and external validation rules in Scientific guardrails.

### Notes
- Initial changelog entry; previous changes not retroactively recorded.
- High-risk rules (DESeq2 count scale gating, survival analysis design, external model validation): review recommended annually or when primary statistical packages update.
