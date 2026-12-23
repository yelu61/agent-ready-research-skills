# Research Extension and Handoff

Last checked: 2026-11-11.

After critically reading a paper, findings often need to be used for follow-up research design. This reference defines how to convert a critical reading output into inputs for the `scientific-reasoning` skill's Frame mode.

## When to trigger research extension mode

The critical-paper-reading skill's "project-extension" mode produces follow-up opportunities. Convert these to a ReasoningBrief when:
1. A gap identified in the paper maps to available data or experimental capacity
2. A limitation suggests a specific experiment that is feasible and informative
3. A finding from the paper could serve as the basis for a new research question
4. A claimed advance needs to be validated in a different system or cohort

## Converting paper gaps to ReasoningBrief inputs

From the critical reading output, extract:

### From "Weakest or overextended claims" section
```yaml
# Maps to mechanism_hypotheses in ReasoningBrief
hypothesis:
  source: "Limitation in [Paper X]"
  gap: "The paper claimed [Y] but only showed [Z], leaving open whether [W]"
  our_question: "Does [W] hold in [our system/cohort]?"
  evidence_needed: "Orthogonal assay / independent cohort / perturbation study"
```

### From "Failure modes — scope-limiting" section
```yaml
# Maps to required_evidence in ReasoningBrief  
evidence_gap:
  source: "Paper X was limited to [population/system]"
  transportability_question: "Does the finding extend to [our population/system]?"
  key_difference: "[What differs between original study and our context]"
```

### From "Actionable follow-up plan" section
```yaml
# Maps to validation_ladder in ReasoningBrief
validation_step:
  priority: 1  # from paper's follow-up priority list
  experiment: "What was suggested"
  our_capacity: "Whether we can do it"
  information_gain: "What it would add"
```

## Handoff format

When triggering scientific-reasoning Frame mode from a paper reading, provide:

1. **Source paper summary** (3 sentences: main claim, strongest evidence, key limitation)
2. **Our specific question** (the research question we want to pursue, motivated by the paper)
3. **What the paper established** (can be inherited into the evidence map as "external/reported")
4. **What the paper did not establish** (the gap that motivates our study)
5. **Our available resources** (data, model systems, experimental capacity)

This handoff format maps directly to the ReasoningBrief's `context`, `primary_question`, and `required_evidence` fields.

## Avoiding "paper replication" vs. "inspired by paper"

Distinguish:
- **Replication**: reproducing the paper's key analysis in our data (useful for validation)
- **Extension**: applying the paper's approach to a new question or population (useful for discovery)
- **Contradiction test**: directly testing a claim the paper makes but that we have reason to doubt

For each follow-up, state which category it is. Replication without clear incremental value is low-priority unless the original result is controversial or the tool/method needs validation in our system.

## From critical reading mode to scientific-reasoning mode

The critical-paper-reading skill does not trigger scientific-reasoning automatically. The user must decide when to escalate. Appropriate triggers:
- "Let's design a study based on the gap identified in this paper" → Frame mode in scientific-reasoning
- "What evidence do we need to follow up on the finding from this paper?" → Plan evidence mode
- "Does the evidence in this paper support using it as a basis for our grant application?" → Audit inference mode
