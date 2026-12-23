# Changelog — omics-resource-monitor

## 2026-11-11

### Added
- `references/dataset-discovery.md` — 6-step purposeful dataset discovery workflow, search dimension definitions, pre-screening criteria, and `omics-discovery-record/v1` schema.
- `references/chinese-regional-resources.md` — Curated registry guidance for Chinese national and regional databases (NGDC, CNGB, GSA, NODE, OMIX, CCGA, CGGA), access procedures, and data sovereignty considerations.

### Changed
- `SKILL.md`:
  - Added `discover` mode to the mode table and description.
  - Added introductory sections linking to Chinese/regional resources and dataset discovery.
  - Added `## Downstream integration` detailing handoffs to `bulk-rnaseq-upstream`, `bulk-rnaseq-analysis`, and `manage-research-project`.

### Notes
- Initial changelog entry; previous changes not retroactively recorded.
- High-risk rules (source count definitions, non-comparable metrics, controlled data boundaries): review recommended annually or when repository API schemas change.
