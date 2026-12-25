# Layer 2 — Reusable Omics and Developmental Figure Components

Each blueprint below follows a fixed four-part contract:
**Question answered → Required visual encodings → Anti-misleading guardrails →
Layout and implementation notes**. Adapt gene names, categories, and backends
to each study without dropping the structural guardrails.

---

## C1. Atlas and Annotation Evidence (`UMAP + Marker Dotplot`)

- **Question answered**: What cell populations or states are present, how many
  observations belong to each, and what marker evidence supports each label?
- **Required visual encodings**:
  - Low-dimensional embedding (UMAP / PCA) with **numbered circular badges**
    placed at cluster centroids using each population's locked global color.
  - Adjacent ordered legend listing `badge → display label → cell count n`.
  - Aligned marker dot plot (same row/column order as badges) showing
    **detection fraction** (dot area) and **standardized mean expression**
    (diverging z-score or normalized max-scaled sequential color), with lineage
    or biological category headers grouping marker blocks.
- **Anti-misleading guardrails**:
  - Never show an annotated UMAP alone without marker evidence in the main or
    directly paired supplementary figure.
  - Label operational mixed/intermediate clusters neutrally rather than
    implying proven lineage ancestry or effector function.
  - State the exact total `n` cells (and whether ambient/doublet filtering was
    applied) on the panel title or subtitle.
- **Layout notes**: Keep embedding square or near-square (~45–65 mm wide on a
  183 mm page); give the dot plot crisp vertical dividers between lineage
  marker blocks and a shared legend row directly underneath.

---

## C2. Composition Shift (`Paired Dumbbell + Sub-compartment Stacked Bar`)

- **Question answered**: How does relative cell-type or state abundance differ
  between matched conditions within each stratum (e.g., dose, regimen, stage)?
- **Required visual encodings**:
  - **Paired dumbbell plot** per stratum: open circle = baseline/control,
    filled circle = treatment/exposed, connecting segment in neutral line ink,
    x-axis using the same numbered color badges from C1.
  - Direct `Δ` percentage-point labels above segments exceeding a declared
    display threshold (e.g., `|Δ| >= 10 pp`).
  - Adjacent **stacked horizontal or vertical bar** showing the
    sub-compartment composition (e.g., states within one lineage) with exact
    cell counts `n` printed on the right margin.
- **Anti-misleading guardrails**:
  - **Show denominators explicitly and never mix them**: tissue-wide share,
    within-lineage share, and within-sub-compartment share answer different
    questions; put them in separate panels with titled denominators.
  - When absolute cell counts, histology, or spike-in normalization are absent,
    describe shifts strictly as **relative abundance / representation /
    redistribution**—avoid `depletion`, `loss`, or `recruitment`.
  - Label incomplete factorial designs clearly instead of averaging across
    unmatched arms.
- **Layout notes**: Put all paired dumbbells on identical y-limits across
  comparable strata so slopes and shifts are visually comparable at a glance.

---

## C3. Differential Expression and Mechanism Anchor (`Dual-Scale Matrix + Absolute/Δ Side-Table`)

- **Question answered**: How do candidate genes and pathway/module scores vary
  across conditions *and* specific states, separating baseline level from net
  change?
- **Required visual encodings**:
  - Left side: **state-resolved dual-scale matrix** split cleanly into thematic
    row modules.
    - Individual genes: **circles** (area = raw-UMI detection fraction; color =
      sequential non-negative mean expression scale, e.g., `log1p CP10k`).
    - Aggregated gene programs/modules: **squares** (fixed size; color =
      zero-centered diverging row z-score).
  - Right side: **aligned anchor plots or side-table** for priority features
    showing **baseline absolute value, treated absolute value, and exact `Δ`
    (`treated − baseline`)** (and optionally a clean numeric column
    `Control | Treated | Δ`).
  - Highlight sparse state/library columns (e.g., `< 50` cells) with a subtle
    warm/neutral tint band and legend note.
- **Anti-misleading guardrails**:
  - **Never show fold-change or z-score alone**: a large relative increase from
    a low baseline looks identical to a moderate increase from a high baseline,
    and a high baseline z-score can be misread as treatment induction.
  - Separate **single-gene change** from **module-level change** (explicitly
    exclude the focal gene when computing a paired "context without gene X"
    program score) so dissociation between them stays visible.
  - When comparing pooled vs state-resolved values, add a symmetric
    decomposition note (within-state expression shift vs UMI/cell-mix share)
    in the supplement.
- **Layout notes**: Lock each module block horizontally across the left matrix
  and right anchor plot so every row shares exact top/bottom boundaries. Place
  module names cleanly along the far-left edge.

---

## C4. Pathway Enrichment and Robustness Grid (`NES Matrix + Concordance Glyphs`)

- **Question answered**: Which biological pathways shift consistently across
  strata and states, and which findings depend on ranking metric or sparse
  sample size?
- **Required visual encodings**:
  - Compact tile heatmap colored by **zero-centered diverging NES** (or
    equivalent signed enrichment score) from the primary ranking method.
  - Overlay **shape glyphs** inside each tile to encode statistical threshold
    *and* cross-method ranking concordance simultaneously:
    - e.g., `●` both rankings concordant and FDR `< 0.05`;
    - `○` primary ranking only FDR `< 0.05`;
    - `◆` secondary ranking only FDR `< 0.05`;
    - `×` opposite signs between the two ranking methods.
  - Print exact cell/sample counts directly beneath each column (highlight
    sparse arms below a declared threshold, e.g., `< 50` cells, with a pale
    tint).
- **Anti-misleading guardrails**:
  - Declare the **pathway selection rule** (data-driven recurrence vs
    prespecified context rows) so reviewers can distinguish unbiased hits from
    hypothesis-driven checks.
  - Keep rank-discordant and null rows visible rather than dropping them; never
    interpret gene-set-permutation FDR as independent biological-replicate
    significance.
- **Layout notes**: Stack cell counts on two clean lines or widen column pitch
  to prevent number collisions beneath narrow tiles.

---

## C5. Multi-Cohort and Cross-Species Evidence Alignment

- **Question answered**: Do observed gene, receptor, or module patterns hold
  across independent human/model cohorts spanning different life stages or
  studies, and what differs across cohorts?
- **Required visual encodings**:
  - **Within-cohort relative scaling**: color every cohort relative to its own
    explicitly named reference group; print cohort-specific normalized medians
    inside cells if helpful, with an explicit note that **absolute single-cell
    and bulk values are not compared across platforms**.
  - **Donor/library coverage header**: display `total donors / eligible donors`
    per stratum; render low-coverage or tiny-`n` groups visually distinct
    (open points / dashed border / descriptive-only footnote).
  - **Donor- or library-level forest plot**: horizontal `log2FC` point + `95% CI`
    whisker relative to reference, accompanied by **layered multiple-testing
    `q` columns** (e.g., core candidate panel `q`, expanded panel `q`, pooled
    cross-contrast `q`).
  - **Confounder-adjusted partial-correlation panel**: donor-level residuals
    after adjusting for age/stage, sex, study/batch, and sequencing depth, plus
    compact **leave-one-sample-out**, **leave-one-gene-out**, and **matched
    random gene-set** robustness summaries.
  - **Strict modality/condition separation**: place unstimulated baseline
    cohorts and exogenous stimulation/exposure cohorts in separate panels or
    side-by-side columns with an explicit non-substitutability caption.
- **Anti-misleading guardrails**:
  - Never treat cells as independent donors in cross-age or cross-cohort tests
    (aggregate to donor/library-level pseudobulk).
  - Never map non-1:1 cross-species gene families (e.g., paralogous immune
    receptors) onto a single shared row—list each species' symbols separately.
  - Never claim "no difference / plateau" solely from a non-significant omnibus
    test, especially when extreme strata have very small donor counts.
  - Disclose technical/cohort prefix confounding, tissue-region or enrichment
    differences, and missing covariates (e.g., exposure history) directly below
    the panel.
- **Layout notes**: Avoid cramming more than two complementary external
  evidence digests into a main figure; place full donor-level scatters,
  complete module grids, equal-depth co-detection matrices, and non-matching
  stimulation references in a dedicated Extended Data / Supplementary Figure.

---

## C6. Developmental Branching and Transcriptional Continuum

- **Question answered**: How are cells ordered along a shared transcriptional
  continuum or branching topology, which states/stages occupy each region, and
  which gene programs vary along the axis?
- **Required visual encodings**:
  - **Topology / occupancy overview**: show branch curves or state-ordered
    embeddings alongside **aligned composition tracks** (library/stage share
    and cell-state share across global equal-cell or fixed-width bins). When
    middle transition bins are sparsely occupied, an explicitly labeled
    **square-root occupancy axis** reveals rare bins without altering raw
    counts.
  - **Dynamic gene heatmap & prespecified curves**: plot data-driven dynamic
    genes in a row-standardized heatmap aligned to the same bins; plot
    prespecified marker curves separately with a strict minimum-cell gate
    (e.g., `n >= 10` per group/bin)—leave unsupported bins **blank and
    unbridged**, never drawn as zero or interpolated.
  - **Method and sensitivity pairing**: display primary ordering alongside an
    independent secondary method (e.g., state-median order and cell-level
    Spearman `ρ`), plus a **common-cell-mix / feature-exclusion sensitivity
    table** separating within-state shift from state-composition drift.
- **Anti-misleading guardrails**:
  - State the **root prior** explicitly as a modeling assumption, not an
    observed ancestor.
  - Distinguish **transcriptional continuity** from **lineage ancestry**,
    **elapsed chronological time**, or **physiological maturation**.
  - When a full trajectory + multi-gene curve set over-dominates a main figure
    relative to stronger findings, compress the main panel to topology/density +
    state strip and move full gene curves and diagnostics to supplement.
- **Layout notes**: Keep global equal-cell bins identical across occupancy,
  composition strips, and heatmaps so vertical alignment reads effortlessly.
  Keep a separate fixed-width bin panel only when absolute interval occupancy
  is the specific question.

---

## C7. Transcriptional Regulation and Regulon Heatmap

- **Question answered**: Which transcription factor (TF) regulons show
  state-, branch-, or stage-specific inferred activity, and how does inferred
  activity relate to TF transcript expression and target-set size?
- **Required visual encodings**:
  - **Primary heatmap**: rows = regulons grouped and ordered by peak
    branch/state/stage block; columns = ordered cell states, developmental
    stages, or pseudotime bins; fill = **zero-centered diverging z-score** of
    inferred regulon activity (e.g., AUC score per state/donor).
  - **Aligned right-side annotations** (sharing exact row order):
    - **TF transcript level** (sequential mean expression or detection fraction,
      kept on its own scale separate from regulon activity);
    - **Regulon size** (number of retained high-confidence target genes);
    - **Specificity metric** (e.g., regulon specificity score, RSS) or
      replication indicator across independent donors/branches.
  - Optional compact callout column listing 2–4 representative target genes or
    biological category tags.
- **Anti-misleading guardrails**:
  - **Explicitly distinguish TF RNA abundance from target-derived regulon
    activity**: post-transcriptional regulation, co-factor availability, and
    chromatin accessibility frequently decouple the two.
  - Disclose motif/database provenance, filtering thresholds, and cell-type
    clustering circularity (targets derived from the same expression matrix).
  - Never label computationally inferred regulons as *validated direct binding*,
    *master drivers*, or *causal regulators* without orthogonal ChIP/ATAC or
    perturbation evidence.
- **Layout notes**: Cap main-panel heatmaps to a readable set of representative
  or top-specificity regulons (typically 20–45 rows grouped by branch/stage);
  export the complete unfiltered regulon-by-target table as Source Data.
