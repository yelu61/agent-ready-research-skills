# Epistemic Limits in AI-Assisted Scientific Reasoning

Last checked: 2026-11-11.

This skill uses a large language model (LLM) for scientific reasoning. The LLM has specific epistemic limitations that must be declared when producing ReasoningBriefs or evidence maps.

## Knowledge cutoff and currency

LLM training data has a knowledge cutoff date. Mechanism statements, pathway knowledge, and biomarker associations may be outdated by the time of use.

**Always declare** when making mechanism or evidence statements:
- Statements about established mechanisms (e.g., "PI3K/AKT activation drives mTOR signaling") are based on training data and may not reflect the most current understanding
- Novel mechanisms, recently published associations, or rapidly evolving areas (e.g., new immune checkpoint biology, emerging resistance mechanisms) require real-time literature verification
- Clinical trial results, drug approvals, and treatment guidelines change frequently; never rely on LLM knowledge for current clinical standards

**Required label in ReasoningBrief evidence map**: add `knowledge_source: "LLM-training"` for mechanism statements that have not been verified against retrieved literature.

## Hallucination risk in scientific claims

LLMs can generate plausible-sounding but factually incorrect statements about:
- Specific gene-gene interactions (may confuse similar gene names or conflate species)
- Protein complex membership
- Specific experimental results or paper findings
- Statistical values, effect sizes, or p-values from cited studies
- Database entries (pathway membership, GO terms)

**Mitigation**:
- Do not state specific quantitative findings (e.g., "GENE X shows 3.2-fold upregulation in Y") without citing a verifiable source
- When asked about specific papers, clearly state "based on training data; verify against the actual paper"
- Use hedged language for mechanism specifics: "reportedly associates with," "has been linked to," rather than assertive mechanistic claims without citation
- For any claim that will appear in a manuscript, require literature verification before accepting

## Evidence classes and their LLM reliability

| Evidence type | LLM reliability | Verification needed |
|---|---|---|
| General biological principles (central dogma, signal transduction logic) | High | Low; well-established |
| Named pathway components (canonical members, well-studied nodes) | Medium-High | Spot-check for less-studied genes |
| Specific protein-protein interactions | Medium | Verify in STRING/BioGrid |
| Recent mechanistic discoveries (< 2 years before cutoff) | Low | Always verify |
| Quantitative claims (effect sizes, HR, response rates) | Very Low | Always verify against primary source |
| Clinical guidelines and current standards of care | Very Low | Always verify against current guidelines |
| Novel biomarker associations | Very Low | Always verify |

## How to use the ReasoningBrief under these constraints

When producing a ReasoningBrief:

1. **Mark mechanism hypotheses with epistemic status**:
   ```yaml
   mechanism_hypotheses:
     - hypothesis_id: H1
       statement: "..."
       epistemic_status: "LLM-training-based"  # or "literature-verified" if retrieved
       verification_needed: true
       causal_chain: [...]
   ```

2. **In evidence map, distinguish**:
   - `evidence_type: "mechanistic-inference"` → LLM-generated reasoning from general principles
   - `evidence_type: "literature-reported"` → based on specific retrieved documents
   - `evidence_type: "data-derived"` → from user-provided data analysis

3. **Smallest decisive next step should include literature verification** when mechanism hypotheses are central to the design.

## When to flag for human expert review

Flag the ReasoningBrief for expert review when:
- The mechanism involves recently discovered biology (target area < 3 years old)
- The claim depends on a specific quantitative threshold or effect size
- The therapeutic area is rapidly evolving (IO combinations, ADCs, epigenetic therapies)
- The reasoning chain involves > 3 mechanistic steps (risk of compounding errors)
- The conclusion contradicts common understanding (may be correct but needs careful verification)

## What LLM reasoning does well

Appropriate uses where LLM epistemic limitations are acceptable:
- Structuring the reasoning chain (what questions to ask, what evidence is needed)
- Identifying general categories of alternative explanations
- Suggesting experimental designs based on established methods
- Applying established causal inference frameworks to new questions
- Synthesizing across multiple provided sources when the user provides the literature
