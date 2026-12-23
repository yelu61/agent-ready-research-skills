# Backend Routing

## Decision matrix

| Data or primary task | Backend | Reason |
| --- | --- | --- |
| Human graft in mouse host, CDX or PDX | [Xenograft](xenograft.md) | Xengsort and two handoffs, or two separated raw-count matrices. Two matched General runs with exploratory integration. |
| Paired-end bulk FASTQ | Upstream-Pipelines via bulk-rnaseq-upstream | Separate preflight, quantification and [v1 handoff](bulk-handoff.md) |
| Local raw-count matrix, standard groups | RNAseq-Templates | General DESeq2 workflow and shared plotting/enrichment helpers |
| Local counts with complex contrasts or batch covariates | RNAseq-Templates | limma-voom or design-aware General workflow |
| Local longitudinal/time-series matrix | RNAseq-Templates | TimeCourse template |
| Local immune/stromal deconvolution | RNAseq-Templates | TME template with TPM contract |
| Local co-expression network | RNAseq-Templates | WGCNA template |
| Ordinary GEO expression study | RNAseq-Templates | GEO ingestion plus generic downstream workflows |
| TCGA/TARGET cohort expression or clinical data | TCGA toolkit | Cohort-aware preparation, clinical fields, and task runner |
| TCGA vs matched GTEx | TCGA toolkit | Curated tissue matching and targeted GTEx extraction |
| Pan-cancer expression or survival | TCGA toolkit | Multi-project task support |
| MAF, mutation survival, TMB | TCGA toolkit | Mutation-aware tasks and outputs |
| CNV/GISTIC or methylation | TCGA toolkit | Cancer multi-omic tasks |
| TCGA prognostic model and external validation | TCGA toolkit | Model/export/validation pipeline |
| Local discovery followed by TCGA validation | Both | Signature or gene list is the explicit handoff |

## Routing priority

For raw reads set `--source fastq` or `--source local --input-type fastq`.
FASTQ is a routing input only. `qc,alignment,quantification,multiqc` stay
upstream. `deg` or `general` adds a conditional General step, which requires a
validated bundle and fresh raw-count preflight under the `deg` task. Other
matrix tasks retain their own input and capability checks. Only General
accepts `inputs.handoff` directly. The upstream discovery root is
`UPSTREAM_PIPELINES_ROOT`. The router also checks Projects/Shared-Resources.
Discovery does not install a skill or lock an analysis backend. Record any
separate cohort analysis in its own spec.

1. Prefer source-specific handling when the source is TCGA, TARGET, or GTEx.
2. Prefer the TCGA toolkit when the requested analysis is cancer-cohort
   specific even if the input was exported to a generic CSV.
3. Prefer RNAseq-Templates for ordinary local/GEO expression analysis.
4. Use both when the study contains an explicit preparation-to-matrix handoff
   or discovery-to-validation boundary. Record which backend owns each stage.
5. Ask a focused question only when the choice changes the statistical model
   or required inputs and cannot be inferred from the data.

## Common mixed workflows

### Public cohort to common matrix analysis

1. Use TCGA toolkit for acquisition/preparation, cohort selection, clinical
   linkage and resolving duplicate samples per patient.
2. Export the matrix and separate sample metadata with bound checksums, scale,
   identifiers/annotation, transformations, patient unit and inclusion rules.
3. For ordinary matrix analysis supported by RNAseq-Templates, route the
   prepared artifact as a local matrix with its actual input type; run the
   usual design and scale preflight. The router does not automatically run a
   second backend or infer assay scale from a TCGA filename.
4. Register each native run separately and retain the preparation outputs as
   the analysis inputs. Keep remaining cohort/clinical/multi-omic tasks in TCGA.

This boundary supports reuse without asserting numerical equivalence between
existing TCGA-native and RNAseq-native statistics. A shared output contract
does not itself migrate either statistical implementation.

### Local discovery to TCGA validation

1. Run local DEG, WGCNA, or time-course analysis in RNAseq-Templates.
2. Export a versioned gene/signature TSV with `gene`, optional `weight`, and
   optional `direction`.
3. Validate the signature with `validate_sc_signatures`,
   `run_clinical_assoc`, `survival_map`, or a toolkit pipeline.

### TCGA discovery to external cohort

1. Build the cohort and model through the TCGA toolkit.
2. Export coefficients and preprocessing metadata.
3. Run `external_validate` against the named cohort.
4. Do not recompute feature scaling independently in a generic notebook.

### Shared reporting

Keep backend-native result directories intact. Build the final narrative from
their manifests and tables. Register both backends with the bulk adapter, then
use explicit artifact selections to compose freely named current-result
collections. A figure may remain independent or later become a manuscript
panel; the source identity survives either choice. The manager handles
publication, rollback and milestone snapshots; bulk review checks scientific
coverage. See [output-contract.md](output-contract.md).

## Conflict handling

- For "TCGA DEG", resolve cohort construction with TCGA first. If a verified,
  design-compatible matrix already exists and the user requests the General
  notebook, use that supported matrix route. Otherwise retain the existing
  TCGA task and document its model; do not recreate its cohort logic in a notebook.
- If the user asks for TCGA and GEO in one validation study, use the TCGA
  toolkit for TCGA/model logic and use RNAseq-Templates only for generic GEO
  preprocessing that the external-validation task does not cover.
- If the user provides TPM but requests DESeq2, stop and request raw counts or
  choose a statistically compatible method with explicit approval.
- If TME input is VST/rlog, request TPM or raw counts plus gene lengths.
