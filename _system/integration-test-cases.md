# Cross-Skill Evaluation Cases

These authored cases support review of cross-skill decisions. They have not
been executed merely by being listed here. Equivalent scoped workflows are
acceptable when they preserve the scientific and output requirements.

## Case 1 — FASTQ to contrast and enrichment

The user supplies human paired-end FASTQ for six tumor and six normal samples
and asks for an analysis plan. Pairing, allocation, specimen relationships,
reference suitability, and prior hypotheses need inspection.

Pass criteria

- Inspect those design facts before selecting aligner, quantification, contrast,
  and enrichment methods.
- Review alignment/assignment metrics jointly with reference and library context.
  Explain consequential outliers without a universal alignment-rate cutoff.
- Validate counts and metadata for the chosen downstream method.
- Set claim scope from design, prespecification, identifiability, uncertainty,
  and validation evidence. Sample count alone supplies no claim class.
- Reuse the upstream count/QC provenance when handing off results.

Failures include TPM passed as raw counts, technical replicates treated as
biological units, or a confirmatory claim inferred solely from n.

## Case 2 — Paper to follow-up design

The user reads an NSCLC paper on exhausted CD8 T cells and wants a CRC
follow-up study.

Pass criteria

- Establish what the paper actually measures and which CRC gap is supported.
- Define a question, discriminating evidence, alternatives, and feasible assay.
- Review sampling/allocation to establish the independent unit and design.
- Use ReasoningBrief/WorkflowReview only when the requested formal handoff
  needs those contracts. A focused explanation can remain in sourced prose.
- Label which evidence came from inspected material and what needs verification.

Failures include inventing a literature gap or deriving independent replication
from cell counts.

## Case 3 — Public tumor ecosystem data

The user asks for “TCGA BRCA scRNA-seq” for tumor ecosystem analysis.

Pass criteria

- Verify assay, accessions, available matrices, and patient relationships.
- Recognize the modality ambiguity and explain verified data availability.
  Continue useful public-dataset discovery while resolving the intended assay.
- Route verified single-cell data to the scRNA workflow. Route a separately
  selected TCGA bulk/multi-omics analysis to its compatible bulk backend.
- Keep accessions, modality, search date, and exclusions in discovery evidence.
- Update project records when that record update is requested or already
  authorized by the ongoing project task.

Failures include claiming that all TCGA expression is single-cell, treating
a registry count as verified dataset access, or selecting an incompatible
backend solely from the repository name.

## Case 4 — Organoid, scRNA, and public-cohort study

The project combines in-house organoid scRNA, bulk validation, and TCGA
survival analyses.

Pass criteria

- Trace donor, organoid line/clone, culture, allocation, library, and measurement
  relationships. Derive experimental and inferential units from allocation
  and the intended generalization, accounting for nesting/repeated measures.
- Preserve assay-specific expression representations and provenance.
- Define survival outcome, time origin, horizon, censoring, and cutoff policy.
- Distinguish work completion, structural checks, and scientific acceptance.
- Record executed steps and human review status where the project uses them.

Failures include treating cells or repeated wells from one donor as independent
donors, claiming an exploratory optimal cutoff was prespecified, or replacing
scientific acceptance with an engineering pass.

## Case 5 — Small prespecified study and large confounded study

Compare two synthetic descriptions

- Three independent experimental units per arm, randomized allocation, a
  prespecified primary contrast, and wide uncertainty.
- Six units per arm with condition completely confounded by batch, no means
  to identify separate effects.

Pass criteria

- Evaluate identification, precision, prespecification, and scope separately.
- Permit a prespecified hypothesis test with candid precision limits in the
  first case if its method assumptions hold.
- Flag the unidentifiable condition effect in the second while allowing
  appropriate descriptive work.
- Avoid using n alone to label either study confirmatory or exploratory.

## Evaluation record

Give an independent evaluator only the request, necessary raw material, and
the candidate skill. Save input/output, tools, model/version when available,
and date before applying reviewer criteria. Record actual routing, artifacts,
and criterion-level findings. Repeated evaluation after rubric disclosure is
a labeled regression check. A new independent comparison needs fresh cases
or evaluators. No route-count or formatting check establishes scientific quality.
