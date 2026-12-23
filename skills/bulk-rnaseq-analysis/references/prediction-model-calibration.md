# Predictive Model Calibration and Validation

Method guidance reviewed against the linked sources on 2026-11-11.

## Define the prediction

Freeze predictors, coefficients, fitted preprocessing, missing-value handling,
and thresholds before evaluating validation outcomes. Specify population,
outcome, time origin, prediction horizon, and decision. Confirm independent
units and patient overlap. Apply the frozen pipeline without fitting parameters
on validation outcomes. Record recalibration as model updating and evaluate it
separately.

| Aspect | Review |
|---|---|
| Discrimination | Outcome-appropriate AUC/concordance with uncertainty and estimator/time horizon |
| Calibration | Predicted versus observed risk, with a calibration curve and appropriate summaries |
| Overall prediction error | Outcome-appropriate scores and censoring handling |
| Decision utility | Net benefit across relevant thresholds and comparators when decision use is claimed |

NRI or IDI alone cannot establish decision benefit. Discrimination differences
across cohorts can reflect case mix, sampling uncertainty, or transport. Review
the difference without imposing a universal 0.05 cutoff.

## Assess risk calibration

For binary outcomes with complete ascertainment, E/O is mean predicted event
probability divided by observed event proportion. Define the ratio orientation.
E/O above 1 indicates average overprediction, and below 1 average underprediction.
An average near 1 can hide miscalibration across risk. With zero observed events,
the ratio is undefined.

Use a flexible calibration curve with uncertainty and prediction distribution.
Grouped points may supplement it. Report calibration-in-the-large and slope
using outcome/model-appropriate definitions. Interpret estimates and precision
against intended use. No universal E/O 0.8–1.2 acceptance range applies.
A Hosmer-Lemeshow P value alone is inadequate because grouping and sample size
affect it.

For survival, specify a horizon and use censoring-aware observed risk and
calibration methods. Competing risks require a target-matched cumulative-incidence
estimator. A raw event proportion can be biased under censoring. A Cox linear
score without baseline survival cannot provide absolute risk. Evaluate supported
ranking claims and identify what is missing for risk calibration.

## Report external evaluation

Report patients, events, follow-up, missingness, population differences,
performance with uncertainty, and any prespecified acceptance criteria.
Subgroup checks need adequate precision and rationale. State whether the
original or updated model was evaluated. Describe observed performance and
scope instead of treating “validated” as a permanent model property.

Backend readiness establishes capability to execute. It cannot establish model
transportability, clinical utility, or causal mechanism. Preserve preflight,
model, membership, and result provenance.

## Sources

- [External validation study design and performance](https://www.bmj.com/content/384/bmj-2023-074820)
- [Prediction model evaluation concepts](https://www.bmj.com/content/bmj/384/bmj-2023-074819.full.pdf)
- [Validation with competing risks](https://www.bmj.com/content/377/bmj-2021-069249)
