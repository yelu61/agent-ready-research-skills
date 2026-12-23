# Multi-Omics Research Design and Reasoning

Rule revision 2026-11-11. Apply the existing
[claim-specific evidence profile](evidence-and-claims.md) to multimodal studies.

## Define the biological relationship

Specify the proposed links among genotype, regulatory state, RNA, protein,
signaling, metabolites, and phenotype. Feedback, composition, timing, and
measurement error can affect every link. Molecular layer alone cannot rank
causal identification. Evaluate measurement, identification, replication, and
transport separately for each proposed relationship.

| Measurement | Interpretation to review |
|---|---|
| Variant, CNV, or mutation | Assignment, clonal structure, linked alterations, and confounding |
| ATAC or methylation | Regulatory-state proxy, composition, and locus specificity |
| RNA abundance | Transcriptional/post-transcriptional processes, composition, and timing |
| Protein or phosphorylation | Specificity, abundance/activity relationship, and target engagement |
| Metabolite abundance | Production, consumption, transport, and compartments. Flux needs an appropriate assay/model. |

## Match analysis to question

| Question | Candidate evidence | Conditions to review |
|---|---|---|
| Which layers covary? | Paired association or joint factor/clustering models | Pairing, missingness, covariates, fit, and sensitivity |
| Does one feature affect another layer? | Targeted perturbation, suitable natural experiment, or instrumental-variable design | Assignment, specificity, identification assumptions, confounding, and competing paths |
| Is an effect mediated? | Causal mediation under an explicit model | Timing, exposure/mediator/outcome confounding, and measurement error |
| Does a multimodal model predict outcome? | Frozen evaluation in held-out independent units | Leakage, intended-use predictions, missing layers, and transport |

A QTL association supports a regulatory hypothesis. Instrumental-variable
analysis additionally requires defensible relevance, independence, and exclusion
assumptions. Temporal precedence or two-layer concordance alone cannot establish
the causal link. Choose evidence for the specific claim.

## Identity, pairing, and missingness

Record donor, specimen, region, time, and measurement relationships. Paired,
partially paired, and unpaired designs can each be useful when inference matches
the observed correspondence. Confirm identity where necessary using fingerprints
or provenance. Document missing modalities and selection bias. Fit predictive
preprocessing/imputation inside training partitions and assess transfer.

Inspect batch and composition in each layer. Choose design adjustment or
integration from the estimand and identifiability. Automatic correction can
remove biological effects or create incompatible representations.

## Calibrate the claim

| Observation | Scope and next discriminating evidence |
|---|---|
| Paired CNV/RNA cis association | Describe dosage-associated expression. Review purity, clone structure, broad chromosome effects, and link-specific evidence before causal wording. |
| Methylation/expression association or QTL | Describe regulatory association and assumptions. Test the locus-specific path for a causal regulation claim. |
| Concordant pathway signatures | Describe convergent signatures. Direct activity/flux/function needs measurements addressing that quantity. |
| Protein perturbation changes phenotype | Assess specificity, controls, target engagement, orthogonal perturbation/rescue where needed, and model-system scope. |
| Multimodal subtype associates with survival | Review independent units, confounding, frozen definitions, and validation. Evaluate prediction separately when claimed. |

For each important link, retain measured layers, paired units, assumptions,
alternatives, uncertainty, and a possible falsifying observation. Reuse the
claim-evidence table without creating an overall causal score.
