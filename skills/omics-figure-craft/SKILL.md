---
name: omics-figure-craft
description: "Design, structure, and audit multi-panel biomedical, single-cell, and multi-omics manuscript figures across three layers: universal publication visual and millimeter-export standards, reusable omics and developmental component blueprints (UMAP + markers, composition dumbbells, dual-scale mechanism/anchor matrices, pathway concordance grids, multi-cohort evidence alignment, developmental branching trajectories, regulon heatmaps), and evidence-calibrated scientific figure review. Use for multi-panel research figure architecture, component selection, hypothesis-driven figure restructuring, or post-export figure QA; do not trigger for isolated basic charts, interactive dashboards, or AI conceptual schematics. 边界：不替代普通单图绘制、交互仪表板或概念示意图。"
---

# Omics Figure Craft

Design, restructure, and audit publication-grade multi-panel biomedical,
single-cell, and multi-omics figures using a three-layer architecture rather
than copying ad hoc palettes or plotting scripts.

Keep each layer distinct:

1. **Visual system and millimeter assembly** — typography, strokes, neutral ink,
   semantic color rules, shared legends, and deterministic vector/raster export.
2. **Reusable omics and developmental components** — standardized visual
   grammars for recurring biomedical evidence types, with explicit
   anti-misleading guardrails.
3. **Scientific narrative, evidence grading, and audit** — one question per
   figure, hypothesis revision when data diverge, experimental-unit honesty,
   and post-export artifact verification.

## Operating Modes

Select only the mode the task requires:

- **Design**: architect a new multi-panel figure or panel sequence from a
  research question, data summary, and target journal width.
- **Restructure**: re-weight, split, demote, or relabel an existing figure when
  new results, negative findings, or sensitivity checks invalidate an initial
  simplified hypothesis.
- **Audit**: review finished plots, scripts, legends, source tables, and
  exported PDF/SVG/PNG/TIFF artifacts against all three layers.

If modes are combined, run `Audit -> Restructure -> Design`.

## Three-Layer Reference Routing

Load only the reference file(s) needed for the active task:

- **Layer 1 — Visual system & export contract**:
  Read [01-visual-system-and-assembly.md](references/01-visual-system-and-assembly.md)
  for canvas dimensions, font-size hierarchy, neutral ink and stroke scales,
  semantic color-channel separation, `layout_mm.tsv` millimeter-exact assembly,
  editable SVG/PDF rules, pre-save text-clipping checks, and raster specs.
- **Layer 2 — Reusable component blueprints (C1–C7)**:
  Read [02-reusable-components.md](references/02-reusable-components.md) when
  selecting or reviewing recurring figure modules:
  - **C1**: Atlas & annotation evidence (`UMAP + marker dot plot`)
  - **C2**: Composition shift (`paired dumbbell + sub-compartment stacked bar`)
  - **C3**: Differential expression & mechanism anchor (`dual-scale matrix + baseline/endpoint/Δ table`)
  - **C4**: Pathway enrichment & robustness (`NES matrix + concordance glyphs`)
  - **C5**: Multi-cohort & cross-species evidence alignment
  - **C6**: Developmental branching & transcriptional continuum
  - **C7**: Transcriptional regulation & regulon heatmap
- **Layer 3 — Narrative, evidence grading & four-layer audit**:
  Read [03-narrative-evidence-and-audit.md](references/03-narrative-evidence-and-audit.md)
  for one-figure-one-question framing, hypothesis-revision rules, four-tier
  evidence grading, experimental-unit wording guardrails, legend–source-data
  traceability, non-overwriting versioning, and the four-layer QA workflow.

## Recommended Workflow

1. **Frame the figure** (Layer 3): state the single core question, list
   available evidence and experimental units, assign each claim its evidence
   tier (`confirmed`, `supported`, `exploratory`, `superseded`), and verify
   whether fragile panels should be demoted to supplement.
2. **Choose components** (Layer 2): map each sub-panel to C1–C7 (or a custom
   module following the same anti-misleading contract). Declare denominators,
   reference groups, sparsity thresholds, and sensitivity encodings before
   writing plotting code.
3. **Apply visual and assembly specs** (Layer 1): lock final millimeter
   dimensions, shared identity colors/badges, orthogonal color scales, direct
   labels, and editable text settings in the chosen plotting backend (Python or
   R, kept consistent within a figure).
4. **Verify data and exported artifacts** (Layer 3 + CLI): assert input data
   invariants and record source hashes, check canvas text bounds before saving,
   then run the bundled post-export verifier on delivered files:

```bash
python3 scripts/verify_figure_exports.py \
  --svg path/to/Figure.svg \
  --pdf path/to/Figure.pdf \
  --png path/to/Figure.png \
  --tiff path/to/Figure.tiff \
  --width-mm 183 --height-mm 235
```

Add `--require-label "..."` (repeatable) for key panel tags or numeric anchors,
`--json` for machine-readable receipts, and `--strict` to treat warnings as
failures. Inspect the final rendered PDF/PNG visually at target print size;
automated checks do not replace scientific or visual inspection.

## Template-First & Workspace Hygiene

- While this skill remains self-contained, when working inside a study with a
  sibling `Omics-Delivery` or modality `*-Templates` repository, check existing
  reusable R/Python plotting helpers (e.g., 4-quadrant pathway maps, Leading-Edge
  cluster audits, multi-contrast dotmatrices, theme helpers) before writing
  fresh plotting scripts from scratch.
- Keep disposable figure drafts and layout trials in `analysis/_scratch/`, and
  converge final figure scripts in one canonical script root rather than
  stacking per-revision `fig_v2/` or `appendix/` script trees. At closeout,
  pair `scripts/verify_figure_exports.py` with
  `Omics-Delivery/python/audit_project_hygiene.py` when available.

## Standalone Scope and Boundaries

- **Self-contained**: all instructions, blueprints, and the stdlib export
  verifier run without sibling skills, third-party plotting templates, or
  external Python packages.
- **Complementary**: works alongside general Python/R plotting or manuscript
  skills without modifying or replacing them.
- **No silent downgrades or fabrications**: missing optional utilities
  (`pdfinfo`, `pdffonts`, `tiffinfo`) degrade gracefully with explicit warnings
  instead of false passes. Never invent statistics, omit contradictory panels,
  or relabel exploratory readouts as validated mechanisms.
- **Do not activate for**: isolated single-panel exploratory charts, interactive
  web dashboards, general photo editing, software debugging, or AI-generated
  conceptual schematics.
