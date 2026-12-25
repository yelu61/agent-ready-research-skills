# Manuscript Figures, Unbiased Summaries, and Clean-ZIP Delivery

Use this reference when turning a completed native bulk RNA-seq run into
collaborator summary decks, manuscript figures, or an external delivery bundle.
Keep it decoupled from differential fitting: never refit `DESeq2` or modify a
completed native run solely to re-style plots or adjust figure layouts.

## 1. Stage-gated visualization discipline (`S1–S4`)

| Stage | Purpose | Cap & Format | Quality Tier |
| --- | --- | --- | --- |
| **S1 Complete Analysis** | QC, dispersion, MA, baseline volcano, top enrichment, batch/normalization diagnostics | 1 fixed diagnostic deck (6–10 core plots + 1–2 volcano/MA per contrast) inside the native run report | Engineering-readable; never submit raw |
| **S2 Unbiased Synthesis** | Full-library panorama (50-Hallmark 4-quadrant / 5-class / non-disease KEGG), cross-library Leading-Edge cluster audit, confounder sentinels & LOMO sensitivity | 4–6 high-density decision plots + Analysis Diagnosis Brief | Review-clear (**Gate 1**): unbiased before focused |
| **S3 Deep Exploration** | Candidate modules, cell/tissue origin checks, cross-omics links, public-cohort replication | 1–3 hypotheses × 2–4 plots under an isolated `analysis/deep_dive/` folder | Discussion-grade: show all points for small `n`, state evidence tier |
| **S4 Communication & Manuscript** | Collaborator PPTX deck (8–15 slides) and decoupled `figures_manuscript/` (`main/`, `supplementary/`, `tables/`) | 1–2 main figures (2–5 panels each) + 2–5 supplements (S2 cluster audit mandatory); PDF + SVG vector masters (`89 mm` single / `183 mm` double / `<= 247 mm` high) | Publication-ready (**Gate 2 + Gate 3**) |

## 2. Manuscript handoff trio

Maintain three concise files alongside `figures_manuscript/`:

1. **`FIGURE_INDEX.md`**: Final dimensions, role, option pool status, source
   tables, generating script, and Gate 1–3 checkboxes.
2. **`MANUSCRIPT_METHODS.md`**: Exact software/reference versions (e.g.,
   `omics-bundle-manifest/v1` resource IDs and SHA-256 checksums), seeds,
   clustering thresholds, statistical boundaries, and `[TO BE COMPLETED]`
   placeholders for wet-lab or upstream details.
3. **`MANUSCRIPT_RESULTS_AND_FIGURE_GUIDE.md`**: Narrative sequence, draft
   captions, and an explicit do-not-overclaim checklist.

## 3. Clean vector panels, anti-artifact labels, and dual-track options

- Export single panels without hardcoded `A`/`B`/`C` letters or redundant main
  titles; add uniform panel labels during final assembly.
- Filter auto-labeled volcano/quadrant/polar genes to mapped, expressed
  features (`annotation_status == "mapped"`, excluding `Gm*`, `*Rik`, numeric
  IDs, and zero-count readthrough artifacts) unless explicitly auditing them.
- On small `n` (`n = 3–5`), plot per-sample points for key target/control
  genes, check potential confounder sentinels (e.g., circadian/sex markers),
  and run leave-one-sample-out (LOMO/LOSO) GSVA sensitivity.
- When small `n`, weak single-feature significance, or sampling/compositional
  confounders exist, provide transparent **dual-track main figure options**:
  - **Option B (compact companion)**: Pairs with a wet-lab main figure (e.g.,
    paired `Original -> Sensitivity` NES dumbbell + concise per-sample markers).
  - **Option C (transparent standalone)**: Openly labels confounder-driven
    `FDR < 0.05` features by source on the volcano, includes explicit
    `[null ctrl]` negative control pathways when libraries disagree, and links
    to the unbiased cross-library cluster audit supplement.

## 4. Three quality gates and optional `Omics-Delivery` toolkit

When a sibling `Omics-Delivery` checkout is available (discover via
`OMICS_DELIVERY_ROOT` or adjacent shared-resources directory; do not hardcode
a machine-specific path), reuse its R post-processing/plotting helpers, handoff
templates, `render_visual_qa.py`, and `audit_delivery_bundle.py`. If absent,
perform the same checks manually:

- **Gate 1 (Design & unbiased audit)**: Input scale, independent unit, pairing,
  unbiased full-library view before focus, paired sensitivity checks.
- **Gate 2 (Visual & narrative QA)**: Render final PDF/PPTX pages to isolated
  PNGs and inspect for zero overlaps, zero clipping, and zero blank pages;
  verify claims never exceed statistical evidence.
- **Gate 3 (Clean-ZIP hygiene)**: Single canonical deliverable version (older
  `v1..vN` archived outside the bundle), 0 symlinks, 0 OS/build junk
  (`.DS_Store`, `__MACOSX`, `*.validation.json`, checkpoints), 0 machine-local
  path leaks, permissions `>= 0644`, closed-loop `SHA256SUMS.txt`, and valid
  ZIP CRC.

### Closeout checklist before sealing project `SHA256SUMS`

1. Delete `analysis/_scratch/`, any `analysis/**/failed_*` directories, and OS
   junk (`.DS_Store`, `._*`, `~$*`).
2. Prune superseded intermediate runs and heavy regenerable R binaries
   (`workflow_state.rds`, `*_fit.rds`, raw per-job ORA/GSEA shards) after
   confirming final tables, figures, and reports stand independently.
3. Move retired one-off historical scripts to `workflows/bulk-rnaseq/_legacy/`,
   keeping `scripts/` focused on live redraw, rebuild, and verification
   entrypoints (`<= 6` active project scripts recommended).
4. Run `python3 <Omics-Delivery>/python/audit_project_hygiene.py <project_root>`
   (when available) before writing final `SHA256SUMS.txt`.
