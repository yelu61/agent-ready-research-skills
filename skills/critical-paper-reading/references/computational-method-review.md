# Evaluating Computational Method Papers

Last checked: 2026-11-11.

Computational biology and bioinformatics tools require a specialized review framework beyond the standard experimental evidence criteria. This reference extends the domain lens table in Step 6 of the main skill.

## What computational method papers claim

Classify the primary claim before evaluating:

| Claim type | Examples | Key evidence needed |
|---|---|---|
| Novel algorithm / model | "New clustering method outperforms X" | Benchmark on independent datasets; fair comparison to baselines |
| Novel application | "Existing method Y applied to new data type Z" | Appropriateness of method for new context; validation on new data type |
| Software / workflow | "Tool T provides efficient implementation" | Performance benchmarks; usability; documentation quality |
| Reanalysis / meta-analysis | "Re-analysis of public data reveals X" | Data provenance; independence from original study conclusions |
| Simulation study | "Method performs better under condition C" | Simulation realism; parameter range coverage |

## Benchmark evaluation checklist

### Dataset selection
- [ ] Were multiple independent benchmark datasets used? (single dataset → overfitting risk)
- [ ] Were datasets used in method development or parameter tuning separate from evaluation datasets?
- [ ] Do benchmark datasets represent realistic biological diversity? (easy benchmarks inflate performance)
- [ ] Are the benchmark datasets publicly available for independent replication?

### Ground truth validity
- [ ] Is the "ground truth" itself reliable? (e.g., simulated labels may not reflect biological reality)
- [ ] Was ground truth established independently of the method being evaluated?
- [ ] For clustering benchmarks: is the reference clustering from an orthogonal technology?
- [ ] For trajectory benchmarks: is the developmental ordering from lineage tracing?

### Baseline comparison fairness
- [ ] Are baseline methods tuned with comparable effort?
- [ ] Are baseline methods given the same input features, hyperparameter search budget, and compute?
- [ ] Are outdated baselines included without comparing to current state-of-the-art?
- [ ] For ML methods: are baselines trained on the same folds/splits?

### Metric selection
- [ ] Does the metric align with biological relevance, not just statistical optimality?
- [ ] Are multiple metrics used? (a method can win on one metric while losing on another)
- [ ] Is calibration reported alongside discrimination (for predictive methods)?
- [ ] Is runtime and memory footprint reported alongside performance?

## Data leakage in computational methods

Data leakage is the most common and damaging error in ML-based bioinformatics methods:

| Leakage type | Description | Detection |
|---|---|---|
| Feature leakage | Features selected using all samples before splitting | Check if feature selection is inside the CV loop |
| Label leakage | Test labels visible during training | Check data split order; look for suspiciously high performance |
| Sample leakage | Same sample in both train and test | Verify sample IDs in splits; check for near-duplicate samples |
| Hyperparameter leakage | Hyperparameters tuned on test set | Check if hyperparameter selection uses held-out test performance |
| Preprocessing leakage | Normalization parameters fit on combined train+test | Verify preprocessing is fit only on training data |

For single-cell papers: the split unit must be **biological sample / patient**, not individual cells. Random cell splits do not create independent test sets.

## Software engineering quality assessment

For tools intended for community use:

| Dimension | Assess | Evidence |
|---|---|---|
| Documentation | Is the README sufficient to reproduce key results? | Try to reproduce without author assistance |
| Reproducibility | Are version-locked environments provided? | Conda env, Docker, Nextflow profiles |
| Test suite | Are automated tests present and meaningful? | Coverage percentage; presence of biological test cases |
| Maintenance | Is the tool actively maintained? | GitHub activity, issue response time, last release date |
| Dependency management | Are dependencies pinned? | requirements.txt with versions; not "latest" |
| Input validation | Does the tool fail gracefully on bad inputs? | Error messages are informative |
| Scalability | Is runtime reported for large datasets? | Memory and time for dataset sizes typical of the community |

## Common red flags in computational method papers

1. **Performance too good to be true**: AUC > 0.95 on a "hard" problem suggests leakage or non-independent evaluation
2. **Only tested on simulated data**: Simulation parameters may favor the proposed method
3. **Baselines clearly under-tuned**: If the best-known alternative performs at chance, something is wrong
4. **No code or data available**: "code available upon request" is not reproducible
5. **Benchmark datasets overlap with training**: Public benchmark datasets are often used in method development
6. **Missing ablation study**: Cannot determine which component of the method provides the benefit
7. **Paper tests on same tissue/disease as development data**: generalization is unknown

## Minimum reproducibility requirements

For a computational method paper to be considered reproducible:
1. Code is publicly available (GitHub, Zenodo, etc.) with version tag corresponding to the paper
2. The exact software versions are specified (not just package names)
3. The input data is publicly available or described precisely enough to recreate
4. The key result (main benchmark figure) can be reproduced from the provided code and data
5. Random seeds are set for stochastic methods

A paper without these elements can be evaluated on scientific merit but should be marked as "not independently reproducible" in the review.
