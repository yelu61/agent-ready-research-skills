# Survival Analysis Design Review

Method guidance reviewed against linked official and primary sources on 2026-11-11.

## Time origin and predictor availability

Specify eligibility, entry, time origin, predictor measurement, and event dates.
A baseline predictor must be available at the intended prediction time. If a
measurement occurs later, consider a justified landmark, delayed entry, or
time-dependent covariate representation matching the question. Avoid using
future information to assign baseline groups. A later measurement requires
design review rather than an automatic conclusion that all analyses are biased.

## Endpoint and follow-up

Define event types, ascertainment, time units, censoring, missing dates, and
the prediction horizon when relevant. OS includes death from any cause, so
other causes of death are included in its event. DFS and PFS definitions depend
on the protocol and must state which events count. For cause-specific outcomes,
preserve separate event codes for the target and competing causes.

Inspect ambiguous zero times and contradictory event records against source
metadata. Use an explicit resolution/exclusion rule with sensitivity where
needed. Administrative follow-up and loss to follow-up both require review
of the censoring assumptions appropriate to the analysis.

## Competing risks and estimands

Choose from the scientific question. Absolute cumulative incidence needs
a competing-risk estimator when competing events can prevent the target event.
Cause-specific Cox models target cause-specific hazards, and Fine-Gray models
target subdistribution hazards. Their coefficients answer different questions.
Treating competing events as censored can be appropriate for a cause-specific
hazard model, while 1 minus Kaplan-Meier generally misestimates target-event
cumulative incidence in that setting. A fixed percentage of competing events
does not choose the estimand or establish negligible bias.

## Covariates, complexity, and uncertainty

Prespecify covariates from the intended causal or predictive task. Account for
functional forms, interactions, clustering, missingness, proportional-hazards
assumptions, and the number of fitted parameters. For development, justify
sample size/complexity using expected outcome risk, candidate parameters,
anticipated fit, and required precision/overfitting control. EPV is a diagnostic
summary with no universal safe cutoff or maximum-predictor table. Penalization
still requires honest performance evaluation.

Outcome-driven univariable screening or cutoff searches can distort inference.
If used for discovery, include selection/tuning inside resampling and retain
the exploratory scope. Evaluate a continuous risk score when that matches
its intended use. Thresholded presentation or decision rules need a justified
fixed cutoff and documented provenance.

## External prediction evaluation

Freeze the prediction function, preprocessing, missing handling, and decision
thresholds before validation. Confirm patient independence and retain
training/validation identities. Review discrimination, calibration, and
decision utility using the supported output and outcome-specific estimators in
[prediction-model-calibration.md](prediction-model-calibration.md).
Absolute-risk calibration requires a complete risk function and a stated
horizon. No universal C-index threshold establishes successful validation.

## Reporting

Report endpoint and time origin, entry/measurement relationships, event codes,
follow-up/censoring, independent units and events, covariates and model checks,
cutoff/selection provenance, estimates with uncertainty, and the actual
evaluation population. Mark unresolved identification or data limitations for
the affected claim while continuing analysis that remains justified.

## Sources

- [survival package time-dependent covariates vignette](https://stat.ethz.ch/R-manual/R-devel/RHOME/library/survival/doc/timedep.pdf)
- [Competing-risk prediction and validation](https://www.bmj.com/content/377/bmj-2021-069249)
- [Prediction-model sample size beyond simple EPV rules](https://www.bmj.com/content/368/bmj.m441)
