# Hypothesis Generation — From Observation to Testable Prediction

Last checked: 2026-11-11.

This reference supports the "Frame" operating mode: converting a broad topic or surprising observation into structured, testable scientific hypotheses.

## The observation-gap-hypothesis chain

Well-formed scientific hypotheses arise from:

1. **Observation**: what was found (in data, literature, or experiment)
2. **Gap**: why the observation is not explained by the current model
3. **Mechanism hypothesis**: a proposed explanation that connects observation to known biology
4. **Testable prediction**: a specific, falsifiable outcome that the hypothesis predicts but competing hypotheses do not

Example:
- Observation: "High CD8 T cell infiltration in this tumor type does not predict immunotherapy response"
- Gap: "Existing models predict CD8 T cell infiltration should correlate with response; why the disconnect?"
- Mechanism hypotheses: (H1) T cells are exhausted/dysfunctional; (H2) T cells lack antigen specificity; (H3) suppressive microenvironment prevents T cell function
- Testable prediction for H1: exhaustion markers (TOX, PD-1 high, TCF7 low) should be enriched in CD8 T cells from non-responders

## Hypothesis types

| Hypothesis type | Form | Test approach |
|---|---|---|
| Mechanistic | "A causes B through mechanism C" | Perturbation, rescue, mediation |
| Associative | "A and B co-occur more than expected" | Correlation, enrichment, co-occurrence test |
| Comparative | "A differs between condition X and Y" | Differential analysis, comparison |
| Predictive | "A predicts outcome B" | Prospective or validated retrospective cohort |
| Taxonomic | "These entities belong to distinct types" | Clustering, classification, discriminative features |

Each type requires different evidence standards. Associative evidence cannot support mechanistic claims without additional perturbation experiments.

## Common hypothesis generation strategies

### Pattern-driven: surprising data pattern
When an unexpected pattern appears in data:
1. Enumerate alternative technical explanations first (batch effect, data processing artifact, annotation error)
2. After excluding technical causes, enumerate biological explanations
3. Order hypotheses by: (a) consistency with established biology, (b) number of assumptions required, (c) falsifiability
4. Select the simplest sufficient hypothesis as the primary

### Literature gap: unexplored combination
When two established fields have not been connected:
1. Identify what is established in field A and field B separately
2. Identify the mechanistic bridge that could connect them
3. Identify the system or model where both A and B are accessible
4. Design the minimum experiment to test the connection

### Contradictory evidence: reconciling conflicting findings
When studies disagree:
1. First, check whether the studies are truly measuring the same thing (same cell type, same species, same context)
2. Identify the specific experimental condition or parameter where they diverge
3. Form a conditional hypothesis: "A is true in context X, B is true in context Y, because Z"
4. Design an experiment that explicitly tests the boundary condition

## Structuring hypotheses for the ReasoningBrief

Each mechanism hypothesis in the ReasoningBrief should have:

```yaml
- hypothesis_id: H1
  statement: "[Gene/pathway/process] [acts on] [target] [through mechanism] in [population/context], [leading to outcome]"
  evidence_basis: "what currently supports this hypothesis"
  key_assumption: "the main assumption that could be wrong"
  competing_hypotheses: ["H2", "H3"]  # hypotheses that predict the same observation
  discriminating_evidence: "what result would distinguish H1 from H2/H3"
  epistemic_status: "LLM-training-based"  # or "literature-verified"
```

The `discriminating_evidence` field is the most important: it forces specificity in experimental design.

## Falsifiability requirement

A hypothesis is scientific only if there exists a possible result that would falsify it. Before accepting a hypothesis:

Ask: "What result would convince me this hypothesis is wrong?"

If no answer exists, the hypothesis is not testable and should be reframed.

Weak: "GENE X is involved in tumor progression"
Strong: "Loss-of-function of GENE X in cell line Y will reduce invasion by > 30% under condition Z; a less than 10% reduction would falsify the hypothesis"

## Priority ordering for hypothesis testing

Given multiple competing hypotheses, prioritize testing by:

1. **Information gain**: the experiment that most reduces uncertainty across all hypotheses
2. **Feasibility**: reagents available, time/cost acceptable
3. **Falsifiability**: the experiment has a clear negative result interpretation
4. **Risk**: avoid experiments that can only confirm (positive controls) rather than disconfirm

The "smallest decisive next step" in the ReasoningBrief should reflect this priority order.
