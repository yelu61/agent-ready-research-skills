# Public Cohort Batch Effect Identification and Handling

Method guidance reviewed against [TCGA barcode documentation, GTEx portal documentation, ComBat/ComBat-seq publications, limma user guide] on 2026-11-26.

## TCGA batch variable extraction

TCGA barcodes encode batch-relevant metadata. Extract the following fields programmatically from each barcode (format `TCGA-XX-XXXX-XXX-XXX-XXXX-XX`):

| Barcode positions | Field | Batch relevance |
|---|---|---|
| 6–7 (2-character site code after `TCGA-`) | Tissue source site (TSS) | Collection site, tissue handling, ischemic conditions |
| 22–25 (plate ID) | Analyte plate | Extraction batch, processing date, reagent lot |
| 27–28 (center code) | Sequencing center | Platform, library prep protocol, read length |

TSS is embedded in the participant barcode (`TCGA-XX`). Plate ID and center code appear in the full aliquot barcode. Use `substr` or equivalent to extract each field; do not rely on column annotations alone, as metadata tables may omit plate or center.

TCGA data span multiple sequencing platforms (Illumina HiSeq 2000, HiSeq 2500, GA IIx) and library preparation protocols across batches. Platform identity is a batch variable even within a single cancer type. Retrieve platform annotations from the GDC metadata API or biospecimen supplement files and include platform as a covariate or stratification variable.

Plate and TSS can confound biology: some tissue source sites contribute disproportionately to specific tumor subtypes or stages. Tabulate TSS-by-subtype and plate-by-subtype frequencies before modeling. If a TSS contributes only one subtype, that variable is confounded and cannot be corrected by modeling alone.

## GTEx batch effects

GTEx samples carry batch variables distinct from TCGA:

| Variable | Source | Effect |
|---|---|---|
| Tissue collection site | Organ procurement organizations | Tissue handling, ischemic time |
| Ischemic time (TRISCHD) | Sample annotations | RNA degradation gradient |
| RNA integrity number (RIN) | Sample annotations | Library complexity, 3' bias |
| Sequencing batch (SMNABTCH, SMGEBTCH) | Sample annotations | Technical variation in library prep and sequencing |

Filter or model ischemic time and RIN explicitly. Samples with RIN below the cohort-specific threshold (commonly < 6.0, but inspect the distribution) may introduce systematic bias rather than random noise.

When comparing TCGA and GTEx expression, confounding is pervasive and spans tissue processing, library preparation protocol, sequencing depth, read length, and normalization pipeline. Treat TCGA-vs-GTEx comparisons as descriptive only unless a credible cross-study normalization is applied and validated against an independent reference. Credible normalization requires: (a) shared sample or spike-in controls, or (b) a validated computational harmonization method with demonstrated preservation of known biological differences and removal of known technical differences. Asserting that quantile normalization or TPM conversion makes two studies comparable does not meet this standard without empirical validation.

## Cross-platform combination

When combining RNA-seq data with microarray validation cohorts (e.g., Affymetrix HG-U133, Illumina HumanHT-12), do not assume expression values are directly comparable. Require all of the following before any joint analysis:

1. **Gene-level mapping documented.** Record the probe-to-gene or transcript-to-gene mapping used for each platform, including annotation version, multi-mapping resolution rule, and genes lost in translation.
2. **Comparison method explicitly justified.** Use rank-based concordance, quantile-normalized comparison, or a method with documented cross-platform validity. State the method and its assumptions. Raw value comparisons across platforms are not interpretable.
3. **Platform-specific biases acknowledged.** Microarrays compress dynamic range, saturate at high expression, and have sequence-specific background. RNA-seq has length bias, composition bias, and depth-dependent detection limits. These affect different genes differently and cannot be removed by global normalization alone.

ComBat and ComBat-seq are not universally appropriate for cross-platform harmonization. When batch (platform) is confounded with the biological variable of interest — as it often is when a discovery cohort uses RNA-seq and a validation cohort uses microarray — ComBat can remove biological signal along with technical variation. Do not apply ComBat when batch and biology are confounded. See the decision table below.

## Within-study batch assessment

Before differential expression analysis, assess batch-biology confounding:

1. **Visualize sample relationships.** Run PCA, MDS, or hierarchical clustering on the full normalized expression matrix. Color samples by batch variable (plate, center, sequencing run) and by biological variable (group, subtype, condition). Inspect whether batch structure aligns with biological grouping.

2. **Quantify confounding.** Tabulate batch-by-group frequencies. Compute the association between batch and biological group (Fisher exact test or chi-squared). A strongly significant association indicates confounding.

3. **Classify the confounding severity:**

| Confounding level | Definition | Action |
|---|---|---|
| None or negligible | Batch variable is balanced across biological groups; PCA shows no batch clustering | Proceed without batch correction; optionally include batch in model for precision |
| Partial | Batch and biology are associated but not perfectly aligned; some batches contain multiple groups | Include batch as a covariate in the model formula (e.g., `~ batch + condition` in DESeq2/limma) |
| Complete | Batch perfectly separates biological groups; every sample in one batch belongs to one group | No statistical correction can separate batch from biology — report this limitation explicitly and do not claim corrected results are valid |

When batch partially confounds biology, include batch in the linear model formula rather than applying ComBat preprocessing before model fitting. ComBat estimates and removes batch effects from the expression matrix before the model sees it, which can distort variance estimates and invalidate downstream statistical tests. Including batch in the model formula preserves the full data for the statistical framework to handle.

## Multi-center signature validation

When validating a gene expression signature across centers, cohorts, or studies:

1. **Treat each cohort as a validation unit.** Apply the frozen signature (coefficients, genes, thresholds) to each cohort independently. Do not retrain or refit on the validation data.
2. **Do not pool cohorts and re-split.** Pooling destroys the independence structure and inflates apparent generalizability. Random splits from a pooled multi-center dataset are not independent validations.
3. **Report per-cohort performance separately.** Provide discrimination (AUC, C-index) and calibration metrics for each cohort before any summary. Heterogeneity across cohorts is informative — do not hide it in an average.
4. **Meta-analysis after per-cohort reporting.** If a summary across cohorts is needed, use a random-effects meta-analysis of per-cohort performance estimates. Report heterogeneity (I², prediction interval).
5. **Do not harmonize validation cohorts to match the training cohort.** Batch correction that maps validation data toward training data contaminates the validation and invalidates performance estimates.

## Batch correction decision table

| Situation | Recommended approach | Rationale |
|---|---|---|
| Single study, batch balanced across groups | Include batch in model formula or omit if effect is negligible | Model-based adjustment is clean; ComBat is unnecessary |
| Single study, batch partially confounds biology | Include batch in model formula (`~ batch + condition`) | Model partitions variance correctly; ComBat before modeling distorts variance estimates |
| Single study, batch completely confounds biology | Report limitation; do not claim corrected results | No method can separate batch from biology; results are uninterpretable for the confounded comparison |
| Combining two RNA-seq studies for joint analysis | ComBat-seq on raw counts, with biology variable in ComBat's model matrix, then standard pipeline | ComBat-seq preserves count distribution; including biology prevents removal of biological signal |
| Combining RNA-seq with microarray | Do not merge into a single matrix; validate separately per platform | Platforms differ in scale, dynamic range, and bias; joint analysis requires explicit cross-platform validation |
| TCGA vs. GTEx comparison | Descriptive comparison only; no causal or differential claims without validated normalization | Pervasive confounding across tissue handling, library prep, and sequencing |
| Multi-center signature validation | No batch correction on validation data; apply frozen model per cohort | Correction contaminates validation; per-cohort performance is the target |
| Exploratory visualization (PCA, clustering) | ComBat or limma `removeBatchEffect` for visualization only; do not use corrected values for inference | Visual exploration benefits from correction; statistical models should use uncorrected data with batch in formula |

## Sources

- [TCGA barcode structure and field definitions](https://docs.gdc.cancer.gov/Encyclopedia/pages/TCGA_Barcode/)
- [GTEx sample annotations and metadata](https://gtexportal.org/home/datasets)
- [ComBat-seq: batch effect adjustment for RNA-seq count data](https://doi.org/10.1093/nargab/lqaa078)
- [Johnson WE, Li C, Rabinovic A. Adjusting batch effects in microarray expression data using empirical Bayes methods. Biostatistics 2007](https://doi.org/10.1093/biostatistics/kxj037)
- [limma removeBatchEffect and model-based batch adjustment](https://bioconductor.org/packages/release/bioc/vignettes/limma/inst/doc/usersguide.pdf)
- [Leek JT et al. Tackling the widespread and critical impact of batch effects in high-throughput data. Nat Rev Genet 2010](https://doi.org/10.1038/nrg2825)
