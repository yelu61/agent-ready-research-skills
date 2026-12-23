# Trajectory and RNA Velocity Review

Model definitions checked against linked documentation on 2026-11-11.

## Trajectory evidence

Define whether the task concerns a transcriptomic continuum, proposed state
transition, developmental ancestry, or elapsed time. Pseudotime can describe a
continuum. Ancestry and transition-direction claims need additional evidence
appropriate to the system, such as lineage tracing, longitudinal sampling,
perturbation, or externally supported temporal anchors.

Inspect the representation used by the method. Apparent paths in a two-dimensional
UMAP depend on projection. Justify the root with biology or timing. Evaluate
automatically suggested roots against those anchors and compare unresolved choices.

Assess continuity, intermediate-state coverage, donor contributions, topology,
and sensitivity to plausible features, neighbors, roots, and sampling. Choose
sensitivity ranges for the dataset and method. There is no universal 50-cell
branch threshold or fixed percentage change in neighbors that establishes
reliability. Condition-level gene trends require independent biological units
and uncertainty assessment.

| Method family | Scope to review |
|---|---|
| Monocle 3 | Principal graph in a reduced representation. Distinguish its algorithm from Monocle 2's DDRTree. |
| Diffusion pseudotime | Root-dependent ordering on diffusion structure and graph connectivity |
| PAGA | Coarse graph connectivity supporting interpretation alongside downstream ordering methods |
| Palantir | Pseudotime and fate probabilities under its root and terminal-state assumptions |

## RNA velocity evidence

RNA velocity estimates change in RNA abundance from kinetic models and
unspliced/spliced measurements. Interpretation depends on quantification,
kinetics, smoothing, and sampled states. Record matrix provenance and check
that preprocessing preserves their intended meaning.

| scVelo mode | Model | Diagnostics |
|---|---|---|
| `deterministic` | Residuals from a fitted steady-state relationship | Phase portraits, state coverage, and gene fit |
| `stochastic` | Second-order moments and covariation in addition to first-order information | Phase portraits, moment estimation, fit, and neighborhood sensitivity |
| `dynamical` | Likelihood-based full splicing kinetics, following `recover_dynamics` | Fit likelihood, recovered dynamics, and model mismatch |

High total UMI depth alone cannot establish informative transition kinetics.
Assess unspliced/spliced signal, informative genes, phase portraits, timescale
compatibility, and fit. Quiescent populations, tumor kinetics, ambient RNA, and
CNV warrant targeted diagnostics. Their presence supplies no universal exclusion
rule. Failed assumptions can justify withholding directional interpretation for
an affected population.

Compare preprocessing, neighbors, genes, and embeddings when these can change
the conclusion. Projected arrows may conceal high-dimensional disagreement.
Fate-probability tools require explicit transition assumptions and uncertainty.

## Report scope

Report assay/count provenance, tool/version/mode, gene selection, fit diagnostics,
root/terminal evidence, biological units, and relevant sensitivity. Identify
interpretable and unresolved populations. Pseudotime correlation alone cannot
identify causal gene drivers.

Describe the fitted direction under the reviewed model, supporting diagnostics,
and alternatives. Use lineage or temporal evidence for ancestry claims and
specify additional evidence needed where interpretation remains uncertain.

## Sources

- [scVelo velocity modes](https://scvelo.readthedocs.io/en/latest/scvelo.tl.velocity.html)
- [scVelo preprocessing and moments](https://scvelo.readthedocs.io/en/latest/VelocityBasics.html)
- [RNA velocity methodological review](https://www.sc-best-practices.org/trajectories/rna-velocity/)
- [Monocle 3 trajectories](https://cole-trapnell-lab.github.io/monocle3/docs/trajectories/)
