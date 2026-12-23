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
