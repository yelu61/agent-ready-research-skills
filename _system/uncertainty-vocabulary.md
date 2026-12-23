# Uncertainty and Evidence Vocabulary

This repository-level guide helps reviewers compare terminology across skills.
Each package owns its workflow codes and claim-specific evidence requirements.
Choose language from the evidence, assumptions, and stated scope. This guide
does not override a package contract or impose a vocabulary on every answer.

## Evidence strength (use in prose and claim boundaries)

Use precise language with the relevant population, design, and uncertainty.
The phrases below are examples. They do not form a universal ordinal scale.

| Phrase | Meaning | Scope to make explicit |
|---|---|---|
| "is consistent with" | Compatible with an explanation | Alternatives also compatible with the result |
| "supports" | Positive evidence for the claim | Design, assumptions, and competing explanations |
| "strongly supports" | Substantial convergent evidence | Independence and specificity of supporting observations |
| "establishes" | Adequate identification within the stated scope | Assumptions, model system, and limits of generalization |
| "suggests" | Hypothesis-generating interpretation | Indirect evidence and the next discriminating observation |
| "is insufficient to determine" | Evidence cannot distinguish explanations | Missing measurement or design information |
| "contradicts" | Observations oppose the claim | Measurement validity and conditions under which opposition holds |

## Claim descriptors

| Descriptor | Meaning |
|---|---|
| **Supported in scope** | Adequate evidence for the specific claim under stated assumptions |
| **Exploratory** | A hypothesis-generating analysis or signal whose design/selection limits the claim |
| **Insufficient evidence** | Available observations cannot establish the stated claim |
| **Contradicted** | Observations oppose the stated claim under the reviewed conditions |
| **Not assessable** | Necessary evidence is missing or inaccessible |

These descriptors are non-ordinal. Assess measurement, identification,
replication/robustness, and transport/utility separately where relevant.
Replication or molecular layer alone cannot establish causal identification.

## Workflow status codes (internal; do not use in user-facing claim statements)

These are workflow management states, not evidence strength labels:

| Skill | Code | Meaning |
|---|---|---|
| scrna-analysis-core | BLOCKED | A prerequisite is absent; cannot proceed |
| scrna-analysis-core | REVIEW | Possible but a consequential decision remains open |
| scrna-analysis-core | READY | Prerequisites and evidence adequate for stated next use |
| scrna-analysis-core | NOT_RUN | No evidence the stage was executed |
| bulk-rnaseq-analysis | execution_ready=true | Preflight passed; backend locked; can execute |
| bulk-rnaseq-analysis | plan-only | Audit passed; execution not yet authorized |
| scientific-reasoning | Frame / Plan / Audit / Translate | Operating mode, not evidence status |

## Epistemic source labels (use in ReasoningBrief and evidence maps)

| Label | Meaning |
|---|---|
| `LLM-training-based` | Derived from model training knowledge; requires literature verification |
| `literature-verified` | Confirmed against a retrieved source; cite the source |
| `data-derived` | From analysis of user-provided data |
| `user-reported` | Stated by the user; not independently verified |
| `external-unverified` | From external context not inspected in this session |
