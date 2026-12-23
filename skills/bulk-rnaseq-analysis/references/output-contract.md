# Analysis Output Contract

## Required handoff

At completion, report:

1. Backend and repository revision used.
2. Input files, assay scale, species, and identifier type.
3. Sample inclusion/exclusion and final group sizes.
4. Statistical design, contrasts, thresholds, and correction methods.
5. Configuration or notebook path.
6. Native run directory, curated result directory, and primary tables/figures.
7. Dependency, data-quality, and interpretation warnings.
8. Reproduction command, run ID, session/toolkit version, and repository state.

## Recommended manifest

When the backend does not already create equivalent metadata, write a small
machine-readable manifest beside the outputs:

```json
{
  "backend": "rnaseq-templates",
  "backend_revision": "<full-git-commit-or-sha256-revision>",
  "analysis_type": ["deg", "enrichment"],
  "species": "human",
  "input_scale": "raw-counts",
  "run_id": "bulk-rnaseq__20260813_01",
  "config": "workflows/bulk-rnaseq/config/<config-file>",
  "config_checksum": "<sha256>",
  "input_checksums": {"counts": "<sha256>", "metadata": "<sha256>"},
  "native_run_root": "analysis/runs/bulk-rnaseq__20260813_01",
  "curated_results_root": "results",
  "results": ["<relative-result-path>"],
  "warnings": []
}
```

Prefer relative paths inside the analysis project. Never include credentials,
tokens, private remote URLs, or unrelated absolute home-directory paths.

## Two-layer ownership

The [locked General launcher](locked-execution.md) emits a local, uncurated
portable export under `results/<run-id>` only after successful native audit.
Its `registration.json` is a proposed registration. Verify `SHA256.json` before
reuse and review privacy, figures, QC and scientific interpretation separately.

- The native run bundle is complete and immutable; it preserves backend-native
  tables, figures, configuration, logs, and session information.
- Project-authored configuration, scripts and notebooks have one source owner:
  `workflows/bulk-rnaseq/`. The backend itself is external and bound by
  `backend.lock.json`.
- The curated result layer contains only reviewed deliverables. Every curated
  artifact records its source run and source file.
- Track figures as artifacts with source tables, master/preview relationships
  and observed visual QA. Reuse the project artifact registry when present.
  Optional manuscript figure labels or panel IDs do not determine storage or
  force figures into a preassigned manuscript outline.
- Any run-local `report_assets/` directory is a rebuildable preview cache. It
  is not a second canonical figure directory.
- Do not overwrite a completed run. Delivery copies are intentional and must
  preserve source identity. Use a stable current delivery index; retain older
  executions in provenance instead of exposing many `v*` navigation trees.

## Execution and change scope

General notebook and CLI are formal entries into the same steps. Both write to
`analysis/runs/bulk-rnaseq__<run_label>/`. A validated notebook need not be
converted or fully rerun by CLI. Keep the source notebook in the workflow,
check clean-kernel execution, and retain parameters, environment, logs and
stage records. Inspect legacy scratch output before using or retiring it.

| Change | Required recomputation |
| --- | --- |
| Counts, included samples, model/design, count filtering | Refit model and dependent stages |
| Pure DEG selection cutoff (padj/pvalue, absolute effect cutoff) | Reuse unchanged all-gene model results; regenerate threshold-dependent DEG/ORA/plots/overlap/report |
| Model-level parameter, including independent filtering or testing hypothesis | Recompute affected model/results; do not call it a display threshold |
| ORA universe/reference, ranking or gene sets | Recompute affected enrichment/scoring and downstream summaries |
| Key-gene list | Regenerate those plots/tests from the matching saved expression and design |
| Colors, labels, figure dimensions or report prose | Rerender affected outputs; preserve statistical results |
| Delivery layout | Re-export saved outputs; no model fitting |

Check cached input/config/backend identity before reuse. Keep completed source
runs immutable; a derivative run records its parent and changed scope. Reuse
only supported backend interfaces, and disclose a missing continuation API
rather than quietly reimplementing the pipeline in a project script.

For a declared General workflow, run `scripts/audit_native_run.py --spec ...
--run ...` before registration/export. It checks completed finalization,
requested native stages, ORA/GSEA collection coverage, and ID/symbol fields.
This audit is the stable boundary between workflow orchestration and the
RNAseq-Templates engine; project extensions remain downstream consumers of the
audited native bundle.

## Portable complete delivery

Use `tools/export_results.R <run_dir> <delivery_dir>` for a validated General
run. Include complete requested modules for all declared thresholds, alongside
a concise report; `DEFAULT_THRESHOLD` controls only the preferred view.
The module tree uses `00_report/`, `01_qc/`, `02_degs/`, `03_ORA/`, `04_GSEA/`,
`05_custom_genes/` and optional domain modules. Within modules use `tables/`
and `figures/` with consistent threshold subdirectories. Keep question and
claim navigation in the report/index. Existing question-oriented projects need
not migrate. This is the default complete export layout, not a mandatory
project navigation tree. `describe_results(run_dir, derivative_dir=NULL)`
returns the effective source inventory without exporting files. A supported
General exporter can accept `--layout <mapping.tsv>` with `source_run_id`,
`source_path`, and `path` columns to place files in user-chosen folders while
preserving complete export coverage and byte-bound provenance. Check that
the locked backend exposes these APIs before using them.

`MANIFEST.tsv` records each delivery `path`, `source_path` relative to the native
run and `source_run_id`, with byte identity and module metadata. Include actual
files and relative report resources. Test opening the copied delivery without
the original project; source-run links are provenance, not required navigation.
The exporter verifies execution coverage, not scientific interpretation.
For an updated view, use `tools/export_results.R <parent_run> <delivery_dir>
<derivative_run>`; unchanged stages come from the parent and recomputed stages
from the derivative, with their distinct source IDs retained in the manifest.

## Project registry handoff

When a project uses RUNS/ARTIFACTS registries, map the native metadata with this
skill's helper, then use the installed project-manager helper to register it:

```bash
python3 scripts/build_run_registration.py <project> \
  --backend auto \
  --run analysis/runs/bulk-rnaseq__<run_label> --analysis-id <analysis_id> \
  --entry-point workflows/bulk-rnaseq/notebooks/analysis.ipynb \
  --delivery results --output workflows/bulk-rnaseq/registration.json
```

The output is a generic `{run, artifacts}` JSON, using existing RUNS.tsv and
ARTIFACTS.tsv column names. Each artifact additionally declares `direction`
(`input`, `output`, `delivery`) and optional `parent_paths`. No dependency on
another skill's installation path is embedded. The helper verifies native
input/config MD5 and delivery source identity, then binds current bytes by
SHA-256. It refuses overwrite. Use a new output filename for a new registration.
Automatic detection requires exactly one native backend marker; use an explicit
backend when ambiguity is intentional. Symbolic entry points must name that same
backend. Registration does not select a run as the current scientific result.

For TCGA, select the actual task directory containing `run_metadata.json`:

```bash
python3 scripts/build_run_registration.py <project> --backend tcga-toolkit \
  --run analysis/runs/<run_label>/tcga_runs/<task_id> \
  --analysis-id <analysis_id> \
  --entry-point backend:tcga-toolkit/tcga_toolkit/scripts/run_task.R \
  --output workflows/bulk-rnaseq/<task_id>-registration.json
```

The TCGA adapter requires schema-v1 metadata with hash-bound config, input and
artifact manifests and a complete provenance finalization. It verifies declared
MD5/byte counts, config/environment inclusion, exact native output inventory,
safe paths and absence of symlinks. Native `success` maps to `completed` and
`failed` remains `failed`. Missing, unresolved and empty-directory input records
remain explicitly unverified in notes and the native input manifest. Declared
local input paths and known cohort candidates are the recorded scope; this is
not a full runtime IO audit. External cohort/cache inputs are verified in place,
retained as native provenance references, and never represented as fictional
project files. Legacy schema-less runs are rejected for automatic registration;
preserve their unknown provenance and reassess only the needed outputs.

TCGA registration accepts a native task bundle, without `--delivery` or
`--parent-run-dir`. Register each contributing run independently, then select
their registered artifacts through the manager. This preserves distinct sources
when a study combines RNAseq, TCGA and derivative figures.
For a TCGA pipeline, register its child tasks before the root task. The root's
`dependency_run_ids` bind root artifacts to already registered child metadata;
the child `parent_run_id` is an orchestration backlink and is not interpreted as
a scientific input dependency. This preserves archive protection without making
a parent/child dependency cycle.

For the RNAseq adapter:
Installed annotation/reference files outside the project are verified by MD5
and retained as native `run_inputs.csv` evidence with role/checksum notes;
they are not copied into each project or falsely registered as local artifacts.
Frozen GO/KEGG references inside a native run retain their declared input role
and are inventoried once. Analysis inputs such as raw counts still require
project ownership and must not double as files generated by that run.
Schema-v2 native manifests and input rows with `path_base=run` resolve strictly
from the native run. For older records without this field, run-relative and
project-relative candidates must have a unique checksum match. A legacy
external reference recorded only as a basename has lost its location: restore
explicit source provenance instead of guessing a package or similarly named file.
For a direct CLI invocation, record its actual entry as
`backend:rnaseq-templates/templates/General/run_analysis.R`; the native manifest
supplies the backend revision. This avoids creating a wrapper only for metadata.
The symbolic backend entry records invocation identity, not verified source
coverage; a scientific assessment must separately satisfy its code manifest
and entry-point contract. Do not relabel a config file as executed source.

For every derivative with a native `parent_run_id`, add
`--parent-run-dir analysis/runs/<parent_id>` and set `--run` to the derivative,
including registration without a delivery.
The derivative must have schema-v2 native provenance binding that parent ID.
Register the parent first under the same analysis ID. Parent-origin source
files become `direction=reference` records: the importer requires an existing
unique path/SHA-256 artifact and preserves its original run identity. Delivery
copies link to those original artifacts; they are not relabeled as newly
computed derivative outputs. Unknown or mixed unrelated source runs are refused.
When `derivative_manifest.csv` exists, verify its parent-state MD5 and bind every
derivative output to the registered parent `workflow_state.rds` plus the actual
inputs. Otherwise retain a parent-manifest dependency with an explicit note that
saved-state binding was not recorded. This fallback preserves declared lineage;
it does not certify old cached state. Both forms let archive planning protect
the model ancestor even when the current selection contains only a new figure.

The generic manager command is `scripts/register_run.py <project> --metadata
<project-relative-json>`; inspect its dry run and add `--apply` to append to the
existing registries. It computes stable artifact IDs and preserves delivery
source links. Registration is idempotent and rejects rebinding IDs. Fill
unknown source provenance, code/environment evidence and technical-validation
fields only from observed evidence. Neither mapping nor import invents a
scientific readiness assessment. Without project management, keep the complete
native/delivery manifests; bulk analysis remains independently usable.

## Current results, free collections and releases

Use the project manager as the single writer for generic registries and current
result selection. Invoke its installed CLI explicitly; this skill contains no
imports from that separate installation. First register each native run without
`--delivery` for this workflow. Avoid registering replaceable current-result paths
as new run outputs: their immutable source artifacts already live in the registry.
An explicit selection can combine artifacts from multiple completed runs:

```json
{
  "schema_version": "research-results-selection/v1",
  "items": [
    {"artifact_id": "ART-<registered-id>", "destination": "immune/response.pdf",
     "collection": "Immune response", "label": "Response-associated expression"},
    {"artifact_id": "ART-<another-id>", "destination": "validation/cohort.tsv"}
  ]
}
```

Destinations are relative to the existing mapped results root (default
`results/`). Collections/labels are optional; no panel field is required. The
selection describes the complete next managed set. Include all requested
comparisons, thresholds and supporting tables, and any local resources needed
by selected HTML reports. Omitted artifacts are intentionally removed only from
the managed current set; native sources remain intact. Review the dry run:

```bash
python3 <project-manager>/scripts/manage_results.py <project> publish \
  --selection workflows/bulk-rnaseq/current-results.json
# Once scope and the change list are checked, execute the same command with --apply.
python3 <project-manager>/scripts/manage_results.py <project> verify
python3 <project-manager>/scripts/manage_results.py <project> release --name <milestone>
```

Publishing/releasing use `--apply` for writes; `rollback [--apply]` restores the
previous current selection. The manager protects manual files and records the
current selection in `RESULTS_MANIFEST.json`, one previous-state snapshot under
`provenance/result-lifecycle/previous`, and frozen milestone copies under
`releases/<name>`. `verify --bundle releases/<name>` checks a named release;
`archive-plan` reports dependencies that must be protected without deleting data.
Do not archive by age or run count before inspecting these dependencies.

Execution completion permits technical materialization only. Bulk review still
determines scientific completeness and interpretation; neither publication nor
registration upgrades scientific readiness. Never promote the most recent run
implicitly. Refresh only affected analyses, and choose retained/replacement
artifacts explicitly so figure-stage updates do not create another full result
tree or silently drop threshold layers.

## Cross-backend handoffs

General runs with [upstream inputs](bulk-handoff.md) retain a receipt in
`0-Config/upstream_handoff.json` and all 11 file identities in `run_inputs.csv`.
For `inputs.handoff`, native audit verifies the original files, receipt and
run-relative input roles and checksums. Keep the complete handoff inside
the research project and outside the downstream run for registration.

Use explicit, versioned files:

- Gene/signature TSV: `gene`, optional `weight`, optional `direction`.
- DEG table: gene identifier, effect estimate, test statistic, raw P value,
  adjusted P value, and comparison label.
- Risk model: feature coefficients plus preprocessing/scaling metadata.
- Expression matrix: genes by samples, with a separate sample metadata table.

Document identifier conversion and dropped features. Never infer that symbols,
Ensembl IDs, transcript IDs, and platform probe IDs are interchangeable.

Every matrix handoff must bind expression and sample metadata checksums and
state species, feature identifier/annotation version, exact expression scale,
transform/normalization history, sample-to-patient mapping and independent
experimental unit. Record cohort inclusion, duplicate-sample resolution,
comparisons, pairing/covariates and filtering/gene universe where relevant.
Keep data and metadata separate. TCGA preparation retains responsibility for
clinical linkage; RNAseq fitting rechecks matrix/design compatibility. Use the
existing router/preflight with the actual scale (TPM-to-DESeq2 is rejected),
and inspect patient repetition before treating columns as independent samples.

## External sharing hygiene (Gate 3)

Before sending any ZIP, PPTX, or manuscript bundle to collaborators, keep one
canonical version (archive prior `v*` drafts outside the bundle) and verify:
zero symlinks, zero `.DS_Store` / `__MACOSX` / `*.validation.json` /
checkpoint junk, zero machine-local path leaks (home directories, cloud-sync
prefixes, runtime caches), file permissions `>= 0644`, closed-loop
`SHA256SUMS.txt`, and valid ZIP CRC. When an `Omics-Delivery` checkout is
available, run its `python/audit_delivery_bundle.py --verify-sha256` CLI and
`python/render_visual_qa.py` for rendered PDF/PPTX checks. When using pre-baked
`omics-bundle-manifest/v1` enrichment bundles, record each `resource_id` and
`sha256` in the run/methods provenance. See
[manuscript figures and delivery](manuscript-figures-and-delivery.md).
