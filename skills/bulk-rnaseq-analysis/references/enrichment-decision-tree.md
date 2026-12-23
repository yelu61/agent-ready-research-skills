# Pathway Enrichment Method Selection

Method distinctions reviewed against official documentation on 2026-11-11.

## Choose from question and input

| Goal/input | Candidate | Design and interpretation |
|---|---|---|
| Over-representation in selected genes | ORA | Selection rule, eligible tested universe, mapping, and multiplicity family |
| Enrichment along contrast statistics | Preranked GSEA / fgsea | Eligible ranked genes, signed statistic, ties, mapping, and null model |
| Phenotype test from expression | Standard GSEA with appropriate phenotype permutation | Exchangeability, pairing/blocking, and independent samples |
| Scores per biological sample | GSVA / ssGSEA | Assay-appropriate processing, then design-aware models for group/survival questions |

## ORA

Use genes eligible for selection under the actual assay, filtering, annotation,
and test as the universe. A whole-genome background may mismatch it and bias
results. A fixed 50–2000-gene list is unnecessary. Inspect selection stability,
overlapping sets, direction, thresholds, and multiplicity. Retain tested sets
and non-significant results.

## Ranked enrichment

Use finite named statistics with a documented ID aggregation rule. A
design-aware signed test statistic is often useful. Fold changes or other
ranks can be justified by the question, weighting, and noise properties.
Shrinkage is a modeling choice. Significant-gene filtering discards ranking
information. Inspect ties, extremes, and mapping losses.

Distinguish sample-label permutation from preranked gene-set testing. Small
independent samples can limit valid label permutations and upstream contrast
reliability. Preranked fgsea has a different null and cannot create biological
replication through gene permutations. No single minimum sample count determines
validity for every method.

Record the algorithm. `fgseaMultilevel` uses adaptive multilevel Monte Carlo
estimation without a universal 1000-permutation requirement. For a fixed-permutation
implementation, choose numerical precision and report permutations and seed.
Retain NES, P values, adjustments, and leading edge. Interpret NES in its
contrast/collection with contributing genes, rather than as a common biological
effect unit.

## Sample-level scoring

GSVA and ssGSEA produce gene-set-by-sample scores. Group comparisons can use
appropriate downstream models such as limma, including pairing, covariates,
independent units, and multiple testing. Score generation supplies no
group-comparison P value by itself.

Select the installed version's input model and parameter object. GSVA supports
different expression distributions and kernels, including count-aware options.
Many bulk workflows use filtered normalized/log expression. Input requirements
depend on the implementation and assay. Record processing, kernel, algorithm,
and normalization. Assess transfer when adding samples or platforms.
Enrichment scores require separate validation as cell-fraction estimates or
direct activity measurements.

## Gene sets and reproducibility

Record species, database/collection/version or checksum, identifiers,
universe/ranking, size filters, mapping and losses, design, software,
null/permutation method, and multiplicity correction. Use native-species sets
or documented ortholog conversion. Review coverage and one-to-many sensitivity
without a universal unmapped-percentage cutoff. Archive actual sets and
numerical inputs for replication.

## Sources

- [GSEA and GSEAPreranked guide](https://docs.gsea-msigdb.org/GSEA/GSEA_User_Guide/)
- [fgsea tutorial](https://bioconductor.org/packages/release/bioc/vignettes/fgsea/inst/doc/fgsea-tutorial.html)
- [GSVA inputs and parameter objects](https://bioconductor.org/packages/release/bioc/vignettes/GSVA/inst/doc/GSVA.html)

## Post-processing, de-redundancy, and panorama views

Apply these rules after primary enrichment finishes and before selecting
pathways for summary decks or manuscript figures:

1. **KEGG a priori `Human Diseases` exclusion**: For main-figure views,
   exclude KEGG BRITE Category 6 pathways a priori (`05xxx`, `0152x` drug
   resistance, `04930–04936`, `04940`, `04950`). Retain the complete
   unfiltered KEGG table in the supplementary/delivery bundle and state the
   filter in Methods.

2. **Deterministic Leading-Edge greedy clustering (dual mode)**:
   Sort eligible terms by adjusted `P` ascending, then `|NES|` descending,
   then stable ID ascending. Merge a candidate into the earliest representative
   when `Jaccard >= 0.20` or `Overlap >= 0.50` (supporting both `"/"` and `";"`
   leading-edge delimiters). Export both the representative table (with
   deterministic `cluster_rank`, `cluster_size`, and covered collections) and
   the full 1-to-1 membership table (with `jaccard_to_rep` and `overlap_to_rep`).
   - **Single-contrast full-library mode**: Split `UP` and `DOWN` across
     combined libraries (e.g., Hallmark + GO BP + Reactome). Plot automatic
     `Top K` clusters separately from lower-ranked hypothesis-audit clusters,
     labeling each audit row with its true global `#rank`. Never present a
     low-ranked pathway as a top unbiased global driver.
   - **Multi-contrast within-group mode**: Classify pathways into mutually
     exclusive response classes first, then cluster within each class and
     annotate representatives with `(n=k)`.

3. **Unbiased panorama views before targeted mechanisms**:
   - **Dual-arm 4-quadrant NES map**: When comparing two treatment arms against
     a shared control, plot the full low-redundancy library (e.g., all 50
     Hallmark sets) with symmetric axes, `x=0` / `y=0` / `y=x` guides, quadrant
     count badges, mutually exclusive classes (`Shared Up`, `Shared Down`,
     `Arm-A distinct`, `Arm-B distinct`, `Opposite`, `NS`), tiered visual
     encoding (`both_sig` / `armA_only` / `armB_only` / `ns`), and direct
     non-overlapping labels. Place redundant libraries (GO BP / Reactome) in
     supplements or cluster them first.
   - **Three-group intervention 5-class classification**: Assign pathways to
     mutually exclusive classes (`Reversed Up->Down`, `Reversed Down->Up`,
     `Amplified`, `Persistent`, `Treatment-specific`, or `NS`).

4. **Statistical boundaries**:
   - Distinguish pathway-level concordance (GSEA/GSVA) from strict gene-level
     intersection (conjunction).
   - A non-significant `Intervention vs Control` comparison (`NS`) does **not**
     establish statistical equivalence.
