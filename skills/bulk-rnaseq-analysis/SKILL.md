---
name: bulk-rnaseq-analysis
description: "Plan, run or audit bulk RNA-seq and cancer-cohort workflows; skip isolated plotting, package syntax and generic statistical explanations. Use for bulk转录组流程、差异分析工作流、通路分析流程 and TCGA/TARGET/GTEx multi-omics work needing backend routing, input checks and provenance. 边界：孤立语法、图形美化不触发；设计审查由本技能核对差异分析设计与推断条件。"
---

# Bulk RNA-seq Analysis

Use this skill as the single user-facing entry point for bulk RNA-seq
downstream analysis. Keep project-authored analysis logic in one
`workflows/bulk-rnaseq/` source root and keep the selected backend external;
perform discovery, routing, configuration, validation, execution, and result
handoff here.

For FASTQ-to-analysis requests, plan the first step with
`python3 scripts/backend_router.py route --source fastq --input-type fastq --analyses deg --json`.
Use `bulk-rnaseq-upstream` for eligible paired-end FASTQ. If unavailable,
locate the separate Upstream-Pipelines workflow or request a completed
[v1 handoff](references/bulk-handoff.md). Never pass FASTQ to a count model.
Proceed through the matrix checks below only after inspecting that bundle.
For upstream-only requests stop at the requested QC/count output.

For human-in-mouse xenografts (CDX/PDX), use [paired species routing](references/xenograft.md)
and `--analyses xenograft` as the standard option. Confirm the sequence sources
and requested compartments. Prepare two independent General specs for one
matched animal set. Use `scripts/run_xenograft.py` for two locked runs and
exploratory integration, or reuse verified parents with `--integrate-only`.
Never assume a single vendor matrix is already species separated.

Choose the requested scope before starting the workflow. A focused explanation,
code fix or display change uses only the relevant source and checks, without
discovering backends, creating analysis specifications or locking a checkout.
If a change affects estimates, model design, input scale or claim eligibility,
apply the relevant design and execution gates before a new analysis or claim.
Preserve existing pipeline/layout decisions unless the request changes them.

## Workflow

1. Inspect the request and available inputs before choosing an analysis:
   identify data source, assay scale, species, sample metadata, experimental
   design, primary comparison, and requested deliverables.

2. When the requested workflow needs backend selection, capability assessment
   or execution, discover candidate backends:

   ```bash
   python3 scripts/backend_router.py discover --json
   ```

   Prefer `RNASEQ_TEMPLATES_ROOT`, `TCGA_TOOLKIT_ROOT` and
   `UPSTREAM_PIPELINES_ROOT` when set. Otherwise
   use the discovered repositories. Do not assume a user-specific absolute
   path.

   Discovery reports locations, not execution readiness. With no backend,
   complete the question, design, scale, spec and capability audit; state
   `execution_ready=false`. Obtain a user-authorized checkout or existing
   source/commit lock when execution is required. No public canonical backend
   URL is assumed. See [runtime and sources](references/runtime-and-sources.md).

3. Route the request:

   ```bash
   python3 scripts/backend_router.py route \
     --source local \
     --input-type raw-counts \
     --analyses deg,enrichment \
     --json
   ```

   Use the script for deterministic routing and data-scale warnings. Apply
   scientific judgment when the user's request spans backends.

4. Read only the relevant backend reference:

   - Generic local/GEO matrix workflows: [references/rnaseq-templates.md](references/rnaseq-templates.md)
   - TCGA/TARGET/GTEx or cancer multi-omics: [references/tcga-toolkit.md](references/tcga-toolkit.md)
   - Mixed or ambiguous requests: [references/routing.md](references/routing.md)
   - Analysis spec and claim gating: [references/analysis-spec.md](references/analysis-spec.md)
   - Final delivery and provenance: [references/output-contract.md](references/output-contract.md)
   - Manuscript figures, unbiased summaries, and Clean-ZIP delivery: [references/manuscript-figures-and-delivery.md](references/manuscript-figures-and-delivery.md)

5. Audit capability compatibility, not just the route. The router selects a backend and
   blocks scale-incompatible requests (e.g. TPM→DESeq2, exit code 3). Before
   any confirmatory/predictive claim, write a BulkAnalysisSpec v1 (see
   [references/analysis-spec.md](references/analysis-spec.md)) and run:

   ```bash
   python3 scripts/preflight.py check --spec spec.json --mode audit
   ```

   The legacy field `claim_class` selects an explicitly supported mode; it is
   not a universal evidence ranking. A compatible audit returns `plan-only`
   with `execution_ready=false`; exit 3 means blocked and includes a remedy.
   Execution readiness is checked after locking the backend in step 7.
   This is not scientific assessment or approval of observed results.

   For a General run, populate the optional `workflow` block with every
   requested module, comparison, threshold and enrichment collection, plus the
   stable feature-ID type, display-label policy and entry interface. Treat this
   as the handoff contract to the backend, not a prose wish list. Declaring an
   enrichment collection means it must be covered by each requested ORA/GSEA
   module; split the workflow or change the declaration when module coverage
   intentionally differs.

6. Inspect real column names, group sizes, identifiers, and repository state
   before writing configuration. Reuse existing templates and task runners.
   For General, use `RNAseq_General` for interactive work and the CLI for batch
   execution; honor the user's preferred entry. Both call the same public
   stages and may produce a formal run after validation. Do not create a
   RunReview notebook or copy backend logic into project scripts by default.
   The five topic templates retain their existing runners; verify their
   individual notebook parity before treating them as interchangeable.

   Read `provenance/PROJECT_LAYOUT.json` or `provenance/PROJECT_MAP.json`
   when present; respect mapped source, run and result roots. In a v2 project, place
   config, scripts and source notebooks only under
   `workflows/bulk-rnaseq/`. Do not create top-level `scripts/` or
   `notebooks/`, `analysis/config/`, `analysis/scripts/` or an
   `analysis/backend/` checkout. A project without the layout manifest is
   legacy: preserve its established canonical source paths unless migration is
   separately requested.

   Keep the model key and display symbol separate. Configure
   `FEATURE_ID_COL` as the unique stable row key and `FEATURE_SYMBOL_COL` for
   labels/enrichment; if the count key is already a symbol, declare the same
   column for both. Use `ENRICHMENT_COLLECTIONS` for frozen GO/Reactome/KEGG/
   Hallmark-style collections rather than adding project-local ORA/GSEA loops.
   General supports one explicit categorical interaction, simple effects,
   differences of effects and an optional omnibus LRT on compatible revisions.
   Inspect cell replication, subject blocks, full rank and contrast direction.
   Never silently reduce an unsupported design to an additive comparison.

7. Lock the selected backend before execution. Follow
   [locked execution](references/locked-execution.md) for local SHA-256 releases
   of General and Upstream-Pipelines, or use a clean Git source and full commit:

   ```bash
   python3 scripts/backend_lock.py create \
     --backend rnaseq-templates --root <discovered-backend-root> \
     --output workflows/bulk-rnaseq/backend.lock.json
   python3 scripts/backend_lock.py verify \
     --lock workflows/bulk-rnaseq/backend.lock.json \
     --root <discovered-backend-root>
   ```

   Use backend ID `tcga-toolkit` instead when routing to that backend.
   Git materialization clones into an external cache. Git lock creation rejects
   a dirty checkout or a local-only origin. Explicit `freeze` stores an allowlisted
   local runtime with its own identity. Retain its exact files outside the project.

   Reuse the capability binding for that exact source and revision, or create it
   once from existing verifiable backend review/test artifacts using
   `preflight.py prepare-review` and `bind-capabilities`, as documented in
   [analysis spec](references/analysis-spec.md). Do not mark a template or
   untested assertion as a passing review. The bundled catalog is unbound.
   Then run:

   ```bash
   python3 scripts/preflight.py check --spec spec.json --mode execute \
     --capabilities <bound-capabilities.json> \
     --backend-lock workflows/bulk-rnaseq/backend.lock.json \
     --backend-root <discovered-backend-root>
   python3 scripts/preflight.py verify --spec spec.json \
     --readiness spec.readiness.json
   ```

   Proceed only when `execution_ready=true`. Verify re-reads the saved
   capability/lock paths and actual checkout, and hashes inputs, review
   artifacts, schemas and evaluator code. Stale records exit 4; a current
   blocked record still exits 3. A current planning record never permits a run.

8. Declare a namespaced run ID
   (`bulk-rnaseq__<run_label>`) and separate the complete backend-native bundle
   from reviewed deliverables before execution. Never use `notebooks/` as an
   implicit output root and never overwrite an existing run directory; use a
   new run label.

   For automated local General delivery use `scripts/run_general.py` after
   execute preflight. For paired reads use `scripts/run_upstream.py` first,
   review QC and bind the lock, receipt and handoff. External raw counts plus
   metadata can start directly at General. Recheck the exported inventory
   with `--verify-delivery`. Publication here is local and uncurated.

   Use one native bundle per actual execution, whether driven by notebook or
   CLI, under `analysis/runs/`. Reuse saved model/results for downstream changes
   with matching input and model parameters; do not rerun the whole pipeline
   just to change entry point, threshold, plot or delivery layout. See the
   "Execution and change scope" section of
   [references/output-contract.md](references/output-contract.md).

   For an RNAseq-Templates CLI run, make the run root explicit: enter
   `analysis/runs/bulk-rnaseq__<run_label>/` before invoking the locked central
   runner. Resolve the config argument before execution, and make
   every relative input/output path relative to that run root. Never rely on a
   template source directory as an implicit working directory.

9. Validate before execution. Prefer dry-runs, dependency checks, and bundled
   smoke tests.

   When reviewing historical results after a backend fix, use the historical
   result review procedure in [references/rnaseq-templates.md](references/rnaseq-templates.md).
   Match the actual old revision, entry point and configuration to a documented
   defect before deciding which outputs need recomputation. Verify capabilities
   at the locked revision; current skill instructions do not add new APIs to an
   older backend.

10. Execute the declared modules, comparisons and every threshold's dependent
    tasks. Check explicit completed, empty, not-applicable, disabled or failed
    states; a missing plot or an ORA failure is not a zero-result finding.
    For an RNAseq-Templates General bundle, audit the declared native coverage
    before registration:

    ```bash
    python3 scripts/audit_native_run.py --spec spec.json \
      --run analysis/runs/bulk-rnaseq__<run_label>
    ```

    This requires completed finalization, requested stage records, complete
    ORA/GSEA collection grids, and explicit `feature_id` plus `gene_symbol`
    columns when symbol display was declared. It verifies materialization only,
    not biological validity.
    Register the validated native bundle with `scripts/build_run_registration.py`
    (`--backend auto`, `rnaseq-templates` or `tcga-toolkit`). New runs are
    candidates; never select current results by timestamp or successful exit alone.
    Review declared comparison/module/threshold coverage before selecting artifacts.
    Summarize methods, parameters, warnings, result locations and provenance.

11. For a managed project, hand generic registration metadata to the installed
    project manager, then use its `manage_results.py` helper to publish an
    explicit artifact selection into the current results tree. Keep that
    integration optional: independently used bulk workflows may export using
    the backend and retain native/delivery manifests. Follow
    [references/output-contract.md](references/output-contract.md) for commands.
    Results may be grouped freely by question, comparison or audience; figure,
    table and report files are the management units. Panel labels are optional
    manuscript annotations. Preserve manual files, use reversible current-result
    updates, and freeze a release only for a named delivery milestone. A style or
    layout change does not require a new statistical fit. The project manager
    owns selection history/releases/archive dependency checks; this skill owns
    scientific coverage and whether existing analysis can be reused.

## Routing rules

- Route local raw-count, TPM, VST/rlog, and ordinary GEO expression-matrix
  workflows to **RNAseq-Templates**.
- Route TCGA, TARGET, GTEx, pan-cancer, MAF/TMB, CNV/GISTIC, methylation,
  molecular-subtype, stage, prognostic-model, TCGA-trained external
  validation, and drug-response workflows to the **TCGA toolkit**.
- Route a mixed study to both backends only when each has a distinct role.
  Define the handoff artifact explicitly, such as a DEG table, signature file,
  risk-model coefficients, or expression matrix.
- Keep public-cohort acquisition, cohort/sample/patient selection, clinical
  links and cancer multi-omics in the TCGA toolkit. A prepared matrix with
  explicit scale, identifiers and sample metadata may enter an ordinary
  RNAseq-Templates workflow. Cohort origin alone does not establish that
  matrix's statistical compatibility; run scale/design checks again.
- Treat the TCGA toolkit as authoritative for its supported tasks. Do not
  recreate a toolkit task in a notebook or inline script.
- Treat RNAseq-Templates notebooks, `RNAseq_lib/`, and the template CLI runners
  (`templates/<Topic>/run_analysis.R`) as authoritative for generic downstream
  workflows.

## Scientific guardrails

- Require integer-like raw counts for DESeq2. Do not silently run DESeq2 on
  TPM, FPKM, VST, rlog, or arbitrary normalized values.
- The implemented DESeq2, limma-voom and time-course routes share a raw-count
  whitelist. Direct TPM/log-TPM input to voom is blocked too; limma on
  appropriately modeled log-expression is a different workflow. Supported
  tximport/tximeta workflows elsewhere are not implemented by these routes.
- Never treat VST/rlog as TPM or attempt to invert it. TME workflows requiring
  abundance-scale input must use TPM or raw counts plus gene lengths.
- Match species, gene identifier type, genome annotation, and gene-set
  collection before enrichment or deconvolution.
- Preserve stable feature IDs through count filtering and model fitting. Use
  symbols only as an annotated display/enrichment field; report unmapped and
  duplicate-symbol resolution rather than overwriting or silently collapsing
  model rows before DESeq2.
- Model batch, pairing, repeated measures, and time as design variables when
  supported; do not substitute post-hoc batch correction for an appropriate
  statistical design. Secondary tests (GSVA scores, single-gene plots) must
  inherit the pairing structure too — under a paired design an unpaired
  t-test is the wrong model, not a simpler one.
- Inspect event coding, time units, missingness, and sample overlap before
  survival modelling.
- Apply all gates in
  [references/survival-analysis-gates.md](references/survival-analysis-gates.md)
  before executing survival analysis. Time zero definition, endpoint validity,
  competing risks assessment, model-complexity justification, and cutoff method must be declared
  before execution. Optimal cutoff selection is exploratory only.
- Predictive external validation needs actual model metadata and backend
  config plus hashed training/validation patient membership linked to the
  expression and clinical files. Three lock booleans do not establish this.
  Check the current external-model limitations in
  [analysis spec](references/analysis-spec.md); capability compatibility does
  not establish calibration, performance, causal mechanism or clinical utility.
- For calibration and discrimination assessment, follow
  [references/prediction-model-calibration.md](references/prediction-model-calibration.md).
  For absolute-risk prediction, report outcome-appropriate calibration and
  discrimination with uncertainty. If only a ranking score is available,
  state which calibration quantities require the missing prediction function.
- Report sample sizes and filtering losses. Flag underpowered comparisons and
  do not present exploratory thresholds as confirmatory findings.
- Keep counts, normalized matrices, metadata, and feature annotations as
  separate typed artifacts.
- Treat IOBR availability as a package-plus-data contract. Before enabling an
  offline TME run, verify that every requested method's reference bundle is
  cached; otherwise run the deterministic native ESTIMATE/ssGSEA path or report
  the network/cache requirement. Do not silently label an all-method failure as
  a completed deconvolution.
- Treat every online lookup as a network dependency, not just IOBR reference
  bundles: biomaRt/Ensembl ortholog conversion, annotation-DB queries, xCell,
  KEGG over the API, and public-cohort downloads can all fail mid-run (archive
  hosts time out; endpoints return 404/500). Prefer cached or offline paths —
  e.g. the RNAseq-Templates ortholog cache — and never report a network-failed
  step as complete.
- Before selecting an enrichment method (ORA, GSEA, GSVA, ssGSEA), apply the
  method requirements in
  [references/enrichment-decision-tree.md](references/enrichment-decision-tree.md).
  Input type, gene universe, and downstream use determine the correct method;
  familiarity alone is not a selection criterion.
- Invalidate cached intermediates when their inputs change. Recompute (do not
  reuse) a `deseq2_core_cache`, `tme_cache`, TPM matrix, or similar whenever the
  input table, sample set, filtering, gene universe, or a relevant parameter
  changes — a stale cache silently yields results from the wrong gene set.
- After a batch/headless run, confirm key figures are actually rendered
  (non-empty, plausible size). Grid-composite plots (UpSet, multi-panel GSEA)
  can silently produce blank PDFs from non-interactive `Rscript`.

## Template-first, three-zone isolation & closeout

- Check `RNAseq-Templates` (`RNAseq_lib/` and topic runners) and a sibling
  `Omics-Delivery` checkout before authoring any new project script. Do not
  reinvent core DESeq2/limma/ORA/GSEA loops, Leading-Edge clustering,
  4-quadrant pathway plots, PDF-to-PNG QA loops, or Clean-ZIP/`SHA256SUMS`
  builders inside a study directory.
- **Three-zone layout**: isolate disposable explorations, threshold trials, and
  preview scripts under `analysis/_scratch/`; keep canonical authored code in
  one `workflows/bulk-rnaseq/{config,scripts}/` root (target `<= 6` active
  project-specific scripts) and update role-based entrypoints in place instead
  of stacking `supplement_v2/`, `integration/`, or `appendix/` trees. When a
  design gap requires bypassing the template (e.g., fractional-count factorial
  `limma-voom`), record `template_bypass_reason` in `README.md` or `spec*.json`.
- **Closeout before sealing `SHA256SUMS`**: clear `analysis/_scratch/`,
  `analysis/**/failed_*`, and OS junk (`.DS_Store`); prune superseded
  intermediate runs and regenerable heavy R binaries (`workflow_state.rds`,
  `*_fit.rds`, raw per-job ORA/GSEA shards) once consolidated tables and reports
  are verified; squash retired one-off analysis scripts into
  `workflows/bulk-rnaseq/_legacy/`; and run
  `Omics-Delivery/python/audit_project_hygiene.py <project_root>` when available.

## Scope boundaries

- The downstream engines accept expression matrices or prepared cohort data.
  Route paired bulk FASTQ to the independent upstream skill. Its v1 handoff
  covers gene-level paired fragment counts for General. Transcript-level
  quantification requires a separate workflow.
- Single-cell clustering, integration, trajectory, and cell-level modelling
  are out of scope. A single-cell-derived gene signature may be validated
  against bulk cohorts through the TCGA toolkit.
- Do not merge the RNAseq-Templates and TCGA repositories. Bridge them through
  routing, shared contracts, and explicit handoff files.
- Unified registration and delivery do not make the two backends' statistical
  implementations equivalent. Reuse a common matrix implementation only through
  a tested supported handoff; keep remaining TCGA-native task limitations explicit.
