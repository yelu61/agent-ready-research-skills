# Skill Interaction Map

This repository-level map summarizes supported handoffs; it does not authorize
execution, installation or project updates. Each independently installed package
owns its local contract and can work without this map or the other packages.
Select a receiving skill only when the requested task needs its distinct capability.

## Supported handoff examples

| From skill | To skill | Artifact type | Trigger condition |
|---|---|---|---|
| `omics-resource-monitor` | `bulk-rnaseq-upstream` | `omics-resource-handoff/v1` (accession list) | Datasets identified for processing |
| `omics-resource-monitor` | `bulk-rnaseq-analysis` | `omics-resource-handoff/v1` (TCGA/GDC cohort) | Public cohort selected for downstream analysis |
| `omics-resource-monitor` | `manage-research-project` | `omics-discovery-record/v1` | Data acquisition milestone to record |
| `bulk-rnaseq-upstream` | `bulk-rnaseq-analysis` | `bulk-rnaseq-handoff/v1` manifest, counts, metadata, QC and provenance | General requested and upstream bundle verified |
| `bulk-rnaseq-upstream` | `manage-research-project` | Run registration JSON | Upstream run to record as project milestone |
| `bulk-rnaseq-analysis` | `manage-research-project` | `RunEvidence` or run registration JSON | Analysis complete; results to curate |
| `bulk-rnaseq-analysis` | `scientific-reasoning` | DEG table + enrichment results | Results need scientific interpretation |
| `scrna-analysis-core` | `manage-research-project` | `WorkflowReview 0.2-draft` | Workflow review complete; milestone acceptance |
| `scrna-analysis-core` | `scientific-reasoning` | `WorkflowReview 0.2-draft` | Workflow results need biological interpretation |
| `scientific-reasoning` | `scrna-analysis-core` | `ReasoningBrief 0.2-draft` | Biological question requires scRNA-seq execution |
| `scientific-reasoning` | `bulk-rnaseq-analysis` | `ReasoningBrief 0.2-draft` | Biological question requires bulk RNA-seq |
| `scientific-reasoning` | `manage-research-project` | Evidence plan summary | Research design to record as project decision |
| `critical-paper-reading` | `scientific-reasoning` | Research gap / follow-up opportunity | Paper reading identifies new research direction |
| `critical-paper-reading` | `manage-research-project` | Actionable follow-up task list | Paper reading generates project tasks |

## Rules

1. Use the receiving tool's documented schema and version when it consumes a
   machine-readable artifact. For analyst-facing reasoning or interpretation,
   a concise summary with source pointers, experimental unit, unresolved issues
   and claim limits is sufficient unless the task needs a formal local contract.
   Do not invent a schema or create a new artifact solely to cross a skill boundary.
2. The receiving skill performs its own scope and validity checks. Passing a ReasoningBrief to `scrna-analysis-core` does not auto-approve the workflow.
3. `downstream_execution: not_started` or `execution_ready: false` from the sender means the receiver must separately verify before executing.
4. Handoffs do not create project records automatically. Update records only
   within the user's authorized scope, preserving the project's existing owner.

## Reverse lookup: what does each skill receive?

| Skill | Receives from | Artifact |
|---|---|---|
| `bulk-rnaseq-upstream` | `omics-resource-monitor` | Accession list |
| `bulk-rnaseq-analysis` | `bulk-rnaseq-upstream` | Count matrix + QC |
| `bulk-rnaseq-analysis` | `omics-resource-monitor` | Public cohort accessions |
| `bulk-rnaseq-analysis` | `scientific-reasoning` | ReasoningBrief |
| `scrna-analysis-core` | `scientific-reasoning` | ReasoningBrief |
| `scientific-reasoning` | `scrna-analysis-core` | WorkflowReview |
| `scientific-reasoning` | `bulk-rnaseq-analysis` | DEG table + enrichment results |
| `scientific-reasoning` | `critical-paper-reading` | Research gap summary |
| `manage-research-project` | all skills | Run records, milestone artifacts, evidence summaries |
