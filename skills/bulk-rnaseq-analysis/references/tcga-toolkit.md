# TCGA Toolkit Backend

## Repository contract

Validate the TCGA root by checking for:

- `tcga_toolkit/VERSION`
- `tcga_toolkit/scripts/run_task.R`
- `tcga_toolkit/specs/README.md`
- `tcga_toolkit/references/task_index.md`

Treat `tcga_toolkit/` as the canonical implementation. Read
`tcga_toolkit/specs/README.md` for configuration schemas and the task index
only for the selected task.

This backend owns public-cohort acquisition/preparation, sample and patient
selection, clinical linkage, cancer-specific multi-omics and cohort tasks.
Common matrix statistics can use RNAseq-Templates after an explicit typed
handoff. Existing TCGA statistical tasks retain their own implementations and
limitations; a unified registry does not establish numerical equivalence.

## Task families

| Goal | Tasks |
| --- | --- |
| Inspect and prepare | `audit_data`, `prepare_bulk_rna`, `cohort_qc` |
| Expression and enrichment | `run_deg`, `run_enrichment`, `ssgsea_score` |
| Clinical and survival | `run_clinical_assoc`, `stage_analysis`, `subtype_analysis`, `survival_map` |
| TME and immune | `run_tme`, `immune_phenotype` |
| Cross-cohort | `run_gtex_compare`, `pan_cancer_expression`, `validate_sc_signatures` |
| Mutation | `maf_summary`, `mutation_survival`, `tmb_analysis` |
| Multi-omics | `cnv_summary`, `methylation_diff` |
| Networks and models | `gene_correlation_heatmap`, `wgcna_modules`, `prognostic_model` |
| Validation and treatment | `external_validate`, `drug_response` |
| Orchestration and reports | `pipeline`, `render_report` |

Use `Rscript tcga_toolkit/scripts/list_tasks.R --json` as the
machine-readable source of the current task list.

## Local TCGA runtime lock

For a reviewed local toolkit such as 0.5.0, explicitly freeze the runtime in
a private cache outside the project. From the skill root use Python 3.11+
and set `TCGA_ROOT` to the data-bearing checkout, `CACHE` to a durable external
directory, and `LOCK` to a new lock file in the project workflow directory.

```bash
python3.11 scripts/backend_lock.py freeze --backend tcga-toolkit \
  --root "$TCGA_ROOT" --cache-root "$CACHE" --output "$LOCK" --json
python3.11 scripts/backend_lock.py materialize --lock "$LOCK" --cache-root "$CACHE" --json
# Set RELEASE to the returned root. Check both trees before and after a native run.
python3.11 scripts/backend_lock.py verify --lock "$LOCK" --root "$RELEASE" \
  --tcga-source "$TCGA_ROOT" --json
```

The v2 identity covers VERSION, R scripts, Python adapters, Markdown specs and
references, and JSON/TXT/TSV templates under tcga_toolkit. Inspect the member
list for project-specific templates and keep it private. Preserve the exact
cache directory and lock together. A Git v1 lock still requires a clean,
cloneable checkout. No fallback occurs when that check fails.

The frozen tree contains no cohorts, cached objects or previous runs.
Pass the release as the backend root for capability review and preflight.
For native tasks that locate data next to tcga_toolkit, use the matched source
tree or a separate working copy with the same runtime and available data.
The extra `--tcga-source` check compares the complete selected runtime file
set against the verified release. It does not attest to Git status, the data
or installed packages. Record the v2 digest and both checks alongside native
provenance. Use a fresh external `--output-root` and keep the release unchanged.
Stop on drift. Re-freeze and review changed code under a new lock. Bind only
the task capabilities that have supporting revision-specific evidence.

## Standard workflow

1. Inspect the project and dependencies:

   ```bash
   Rscript tcga_toolkit/scripts/inspect_project.R --project TCGA-XXX
   Rscript tcga_toolkit/scripts/check_deps.R --task <task>
   Rscript tcga_toolkit/scripts/list_runs.R --task <task>
   ```

2. Reuse a JSON configuration from `tcga_toolkit/templates/`. In a v2 project,
   keep the reviewed project copy under `workflows/bulk-rnaseq/config/` and
   bind the external toolkit with `workflows/bulk-rnaseq/backend.lock.json`.
3. Validate without running:

   ```bash
   Rscript tcga_toolkit/scripts/validate_config.R --config <config.json>
   ```

4. For a v2 project, create one new
   `analysis/runs/bulk-rnaseq__<run_label>/` root and execute with that path as
   the toolkit output root:

   ```bash
   Rscript tcga_toolkit/scripts/run_task.R \
     --config <project>/workflows/bulk-rnaseq/config/<config.json> \
     --output-root <project>/analysis/runs/bulk-rnaseq__<run_label>
   ```

5. Read the native bundle under
   `analysis/runs/bulk-rnaseq__<run_label>/tcga_runs/<task_id>/`, including
   `report.md`, `run_metadata.json`, and results/plots/objects. Here
   `tcga_runs/` is backend-native structure inside the closed project run, not
   a project-level navigation root.

6. At a revision with the native result contract, `run_metadata.json` schema 1
   binds `config_used.json`, `run_inputs.tsv`, `run_artifacts.tsv` and
   `sessionInfo.txt`. Inputs record declared paths and known cohort candidates,
   including external shared caches; missing/unresolved inputs remain visible.
   This is bounded source recording, not a complete runtime IO audit. The
   adapter verifies hashes and maps success/failed without scientific approval.
   Register the actual `<task_id>` directory with
   `build_run_registration.py --backend tcga-toolkit`, then publish an explicit
   artifact selection using the project manager. See
   [output-contract.md](output-contract.md). A legacy schema-less run cannot be
   assigned invented historical hashes to pass this contract.

Do not use `--overwrite` for a v2 project run. Select a new namespaced run label
and preserve the earlier native bundle.

Keep current curated results outside `tcga_runs/`. Select files freely by
question/comparison/audience; no panel hierarchy is required. Register each
contributing task before composing a cross-task result collection. Before
cleaning any native run, inspect current/release dependencies through the
manager's read-only `archive-plan`; never infer disposability from run age.

## Extension rule

If a requested cancer analysis is absent from the task list, follow the
external backend's `tcga_toolkit/references/extension_guide.md`, review and
commit the reusable toolkit task there, then create a new project backend lock.
Do not modify the revision already bound by a project lock, or implement a
one-off copy inside RNAseq-Templates or the Skill.

## Performance and data rules

- Inspect actual clinical columns before choosing group, subtype, or stage
  fields.
- Prefer targeted extraction from `GTEX/gtex_RSEM_gene_tpm.gz`; avoid loading
  the full multi-gigabyte GTEx matrix unless necessary.
- Run cohort QC before prognostic modelling.
- Record the toolkit version from `tcga_toolkit/VERSION` and
  `run_metadata.json`.
- Keep local restricted datasets out of the Skill and out of the
  RNAseq-Templates repository.
