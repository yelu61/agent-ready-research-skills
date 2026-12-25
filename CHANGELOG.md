# Changelog

All notable repository changes are recorded here. Skill releases use
skill-scoped semantic-version tags.

## Unreleased

### Added

- Add `omics-figure-craft` as a standalone skill distilling three layers for multi-panel biomedical, single-cell, and multi-omics manuscript figures: universal visual and millimeter-exact export standards, seven reusable component blueprints (C1–C7 covering atlas/markers, paired composition dumbbells, dual-scale mechanism/anchor matrices, pathway concordance grids, multi-cohort evidence alignment, developmental branching trajectories, and regulon heatmaps), and evidence-calibrated narrative and audit guardrails, bundled with a stdlib-only `scripts/verify_figure_exports.py` post-export verifier and unit tests.
- Enforce Template-First backend routing, Three-Zone physical isolation (`analysis/_scratch/` → canonical `workflows/<modality>/{config,scripts}/` with `<= 6` active scripts → Closeout squash to `_legacy/`), and `Omics-Delivery/python/audit_project_hygiene.py` checks across `proteomics-analysis`, `bulk-rnaseq-analysis`, `cross-omics-analysis`, `scrna-analysis-core`, and `manage-research-project` (plus `manuscript-figures-and-delivery.md` and `output-discipline.md`).
- Complete the `manage-research-project` contract and auditor integration for Three-Zone closeout hygiene (`layout-contract.md`, `workspace-setup.md`, `audit-and-handoff.md`, `project-decisions.md`, warning-level checks + `--max-workflow-scripts` in `scripts/audit_project.py`, and two unit tests), and align `omics-figure-craft` and `bulk-rnaseq-upstream` with Template-First reuse and `analysis/_scratch/` cleanup rules.
- Support an explicit local TCGA Toolkit v2 runtime lock and an extra source
  comparison for native tasks with separately managed cohort data. Git locks
  retain their clean-checkout requirement.
- Ignore only regular Finder `.DS_Store` files when verifying local v2
  releases. Reject links, non-regular entries and other unexpected files.

- Align `bulk-rnaseq-analysis`, `proteomics-analysis`, `cross-omics-analysis`, `omics-resource-monitor`, and `manage-research-project` with the two-dimensional `S1–S4 × L1–L3` omics governance model, Gate 1–3 quality/Clean-ZIP checks, dual-mode Leading-Edge clustering, 4-quadrant/5-class pathway panoramas, Option B/C transparent dual-track manuscript figures, and optional `Omics-Resources` / `Omics-Delivery` integration contracts.
- Add `skills/bulk-rnaseq-analysis/references/manuscript-figures-and-delivery.md`.
- Add optional `scRNA-Templates` (`scrna-backend/v1`, `scrna-pseudobulk-handoff/v1`) and `Omics-Delivery` Gate 1–3 bridge guidance to `scrna-analysis-core`.
- Add proteomics-analysis with an offline Proteomics-Templates adapter for protein-group matrices, design review, optional annotation, checked handoff and independent run audits.
- Add cross-omics-analysis for RNA and protein General parent checks, direction-aware comparisons, optional explicit specimen matching and offline output verification.

- Added a standard CDX/PDX human graft and mouse host route, a detached
  split-to-component receipt and a paired General launcher. Versioned maps
  support ortholog effects, pathway direction and exploratory ligand–receptor
  associations. Separate vendor matrices require documented classification.

- Added the Apple Silicon bulk and Xengsort recipes to the upstream runtime
  freeze profile when present. Documented micromamba activation and explicit exports.
- Added a validated optional `TRIMMOMATIC_MAX_HEAP` setting and manifest
  field. Clarified paired-fragment denominators and pilot strand screening.
- Updated the paired-end Xengsort index builder for 2.2.2 with k=25 and the
  default hash layout, recorded both settings, normalized the five pairs of
  output files, and switched split QC to FastQC's supported `--outdir`.
  Verified the separate Python 3.12 branch on synthetic pairs with real binaries.

- Added an explicit SHA-256 local release lock for Upstream-Pipelines and
  RNAseq-Templates General alongside clean Git locks. Added verified upstream
  execution and General batch delivery, native audit, recovery and relocation
  checks for paired FASTQ handoffs or external counts. The General specification
  supports a categorical interaction, named contrasts and optional omnibus LRT.
  Rebind revised capabilities against exact evidence before execution.

- Added opt-in `bulk-rnaseq-handoff/v1` production, standalone verification,
  paired-end FASTQ routing and Upstream-Pipelines discovery. General input
  readiness and native audit bind the manifest and its members. Independent
  synthetic tests cover QC, identity, drift and incomplete runs. The upstream
  runner also handles project paths containing spaces with HISAT2 launchers
  that reparse quoted arguments.

- Added `agent-workspace-profile` for the cross-tool configuration problem: one
  global profile, one routing contract and one machine-readable project index
  serve many AI tools without copying a profile into every project. Includes a
  four-step project vocabulary (`ask`, `frontier`, `local`, `deliver`),
  cross-family review discipline, a portable brief for windows that cannot read
  the workspace, and `profile_index.py`, which validates the index, reports
  declared paths that do not resolve and never reads project record contents.
  Projects outside the workspace — a synced folder or an external disk — are
  declared through one `project_anchor` and an `as_of_when` date rather than a
  fabricated relative path. Project state, readiness and handoff stay with
  `manage-research-project`.

- Added `omics-resource-monitor` with a six-resource registry, source-attributed
  GEO/SRA/BioStudies/GDC/PRIDE/MetaboLights snapshot collection, offline Chinese
  Markdown/CSV/JSON reports, compatible-metric comparisons and deterministic
  response-failure and schema-validation tests. Expanded the package to 91
  categorized entries covering tumor single-cell, perturbation, proteomics,
  spatial, immunology and related resources; screenshot-derived and suggested
  entries remain explicitly unverified, with no automatic collector implied.
  Added explicit dimensioned query plans, offline HTML/SVG dashboards with
  missing-data and denominator-change guards, notification-only event payloads
  and non-executing project/dataset/data-availability handoffs. No scheduler,
  message delivery, website deployment or controlled-data downloader is included.

### Changed

- Reconciled new method references with claim-specific evidence review. Defined
  raw/scaled LISI and distinct package APIs, corrected velocity model guidance,
  removed unsupported universal thresholds, and separated enrichment nulls,
  sample-level scoring, prediction ranking, and absolute-risk calibration.
  Added counterexample cases and revised cross-skill evaluation criteria.
- Restored self-contained packages by moving repository governance outside
  installable skills and preserving skill changelogs in repository docs.
  Aligned resource-comparison regression expectations with membership and
  status-change event semantics.

- Hardened `manage-research-project` audit routing and governance: every known
  formal control record now takes precedence over a retained exploratory marker,
  formal future update dates are reported, and an explicit `--data-governance`
  scaffold/audit option creates or requires the mapped governance record for
  declared sensitive-data projects. Narrowed research-only discovery and
  clarified independent-unit rules without changing readiness v1 semantics.

- Added change-scoped output discipline to `manage-research-project`: reuse
  verified upstream results, separate analysis/render/text edits, preserve a
  single current selection, and freeze only declared delivery milestones.
  Added legacy navigation without registry scaffolding, manuscript/source-data
  mapping, release scope checks and retention of scientific dependencies beyond
  registered delivery ancestry. Updated project instruction templates and
  behavioral scenarios; helper APIs and scientific acceptance rules are unchanged.

- Clarified conceptual versus resource novelty in paper review and removed the
  retired differential-review routing hint from bulk analysis discovery.

- Removed the optional differential-analysis-review handoff after reference-quality
  audit; scRNA inference review stays with the package statistical-inference reference.

- Clarified skill discovery boundaries for research planning, modality workflows,
  evidence reasoning and paper review without changing their execution procedures.
  Preserved task-scoped automatic selection and separated software planning from
  research project management.

- Added explicit artifact selection and portable current results to
  `manage-research-project`: free destination/group names, preview/apply,
  manual-file protection, rollback, frozen releases, integrity verification and
  dependency-aware archive planning. Figure panel IDs are optional presentation
  metadata; the existing RUNS/ARTIFACTS registries remain the sole native record.
- Extended the bulk run-registration adapter to both RNAseq-Templates and the
  TCGA toolkit with native checksum validation and preserved derivative lineage.
  Documented backend responsibilities, typed handoffs and change-scoped execution;
  successful execution does not automatically select a result or authorize claims.

- Integrated the authored `research-program-manager` draft into the existing
  `manage-research-project` entry, with on-demand project review, planning,
  milestone acceptance and portfolio modules. Retired the separate draft from
  installable packages; preserved existing helper interfaces and discovery name.
- Moved detailed workspace, checkpoint, audit/handoff and scientific-boundary
  instructions into package-local references so planning and small record edits
  do not load every lifecycle procedure.
- Reconciled local/external task ownership and management-state semantics:
  source-linked projections do not become competing masters, task completion
  does not imply milestone/scientific acceptance, and NEXT alone does not mean
  execution has started. Added synthetic management and regression requests.

- Narrowed implicit discovery for the five core research skills by putting
  task scope and exclusions before broad scientific keywords. Focused syntax,
  format and styling requests no longer imply a workflow or inference audit.
- Separated records-only project checkpoints from full structural audits,
  made handoff updates conditional on changed resumable state, and aligned
  the formal project instruction template and document contract.
- Scoped scRNA object inspection and stage review to decision-relevant
  evidence, and moved bulk request inspection before backend discovery.
  Existing scientific, provenance and execution gates remain in force where
  the requested analysis or claim depends on them.

- Made project management proportional to scope: added a four-file exploratory
  profile and narrow memory audit, explicit existing-layout mapping with mapped
  document/source checks, and mapped default source-baseline scopes. Existing
  formal profiles and fixed layout v2 remain compatible. Maps preserve paths,
  reject ownership aliases/collisions, and do not configure analysis backends.
- Added an optional read-only multimodal measurement/pair validator for donor,
  specimen, section, cell and longitudinal relationships. Partial/unpaired
  designs remain valid; ambiguous identity requests review, and record
  consistency never implies biological authenticity or scientific validation.
- Added regression fixtures for exploratory selection, non-overwriting mapped
  retrofit, source drift, unsafe/colliding paths, template rendering and
  multimodal pairing constraints; documented proportional checkpoint/archive use.

- Corrected scientific claim calibration: causal identification, local
  mechanism, replication, prediction and external validity are separate axes.
  Added material-backed paper-reading cases for replicated association,
  pseudoreplication, incomplete source material and justified local causality.
- Hardened bulk upstream reference/index byte validation, current-sample
  processing, count-column and integer validation, Xengsort identity/direction,
  and explicit strandedness evidence. Reference manifests now use schema 2;
  old unbound manifests require recovery/rebuild before execution.
- Hardened downstream input-scale compatibility, formula-derived interaction
  checks, patient-level external prediction validation, claim-class eligibility,
  and revision/capability-bound execution readiness. Planning remains possible
  without an execution backend.
- Marked project-manager readiness v2 as an experimental library with an explicit
  failing CLI; readiness v1 remains the supported interface. Added unsupported
  locking-runtime errors before registry mutation and documented proportional
  exploratory checkpoints.
- Made scLucid, named researcher perspectives and sibling skills optional,
  with native reasoning/review fallback and explicit unperformed execution.
- Added recursive standalone-resource validation, package licenses, dependency
  and methodological-source ledgers, and a numerical CI regression environment.

### Added

- Added a Chinese usage guide covering the six published skills, the unified
  manager's modes, concrete invocation examples and boundaries for lightweight
  work. Aligned README discovery/update instructions, dependencies, source
  provenance and contribution/publication guidance with the current packages.

- Promoted `scientific-reasoning` and `scrna-analysis-core` into this canonical
  public source collection. The private source is retired through local
  compatibility links after independent-install validation.
- Added compatible, package-local handoff validation and single-cell regressions
  covering same-file/alias overwrite prevention, atomic reports, invalid counts,
  missing labels, storage-consistent sampling and contrast estimability in
  disconnected batch-condition designs.
- Added MIT licensing at repository and standalone-package scope. External
  sources and runtimes retain their own rights and are not bundled.

### Earlier unreleased changes

- Added scoped historical-result review after backend defects: the bulk skill
  checks the actual revision, execution path and affected calculations; the
  manager preserves original runs and records correction lineage and dependent
  claim updates. Current skill capabilities must be checked against a project's
  locked backend, without inventing saved-state support for legacy runs.

- Aligned `bulk-rnaseq-analysis` and `manage-research-project` with formal
  notebook or CLI execution, complete declared-threshold coverage, dependency-
  scoped recalculation and portable module-oriented delivery. Updated generated
  project instructions and removed question-only result-layout audit errors.
  Capability preflight, execution verification and scientific assessment remain
  distinct; legacy projects and independent skill installation remain supported.
- Added native RNA-seq metadata mapping and a generic, idempotent run/artifact
  registry importer with checksum verification and delivery-parent links.
  Native reference handling verifies external annotation dependencies without
  copying them and deduplicates frozen reference snapshots within a run.
  Native path resolution honors explicit run-relative bases, supports legacy
  project-relative paths only with unique checksum matches, and rejects lost
  or ambiguous reference locations.
  Fixed mixed manifest commit values and portable delivery-relative paths in
  the project audit without suppressing missing-file or unsafe-path checks.

- Made the project AGENTS template load context by task: status and handoff
  first, analysis/design/data records when needed, and only relevant sections
  for narrow documentation or configuration edits. Readiness and data-governance
  checks remain required when applicable. Local checkout/link/update examples
  now use the `~/Skills/` source-root convention.

- Rebuilt `manage-research-project` around orthogonal source,
  implementation, execution, validation, readiness, claim, lifecycle and
  reproduction states. Structure audits now explicitly leave scientific
  readiness unassessed; project templates add estimands, independent units,
  data freezes, null findings, scoped readiness, artifact/run lineage and
  human-data access boundaries, with a non-upgrading migration rule for legacy
  `confirmed`/`supported` labels.
- Unified `manage-research-project` and `bulk-rnaseq-analysis` on the project
  layout v2 contract: authored sources live only under `workflows/`, specs and
  immutable native bundles under `analysis/`, curated deliverables under
  domain-selected `results/`, and lineage under `provenance/`. New projects
  receive a validated `PROJECT_LAYOUT.json`; legacy retrofit remains
  non-migrating and accepts the historical root `PIPELINE.md`.
- Synced `bulk-rnaseq-analysis` with the RNAseq-Templates backend: all six
  templates (General plus the five topic templates) now ship a
  `config.R` + `run_analysis.R` + `visualize_results.R` CLI runner, so the
  template-selection table lists a production runner per template, the routing
  rules reference the template CLI runners rather than only the General runner,
  and the backend reference documents the `tools/notebook_to_runner.R`
  notebook-to-runner converter.
- Renamed `manage-agent-ready-research-project` to `manage-research-project`;
  the original v1.0.0 release record remains below for historical accuracy.
- Clarified that the collection contains only user-authored, redistributable
  scientific skills and excludes third-party or client-managed installations.

### Added

- Added v2 structure-audit checks for parallel source roots, embedded Git
  backends and malformed layout manifests, plus an
  external backend-lock helper that records and verifies cloneable Git origins
  and full commits and materializes them in a project-external cache.
- Added policy-bound `research-readiness/v1` and generic AnalysisSpec
  validation; versioned gate-policy and source-manifest schemas;
  non-overwriting source/code baseline verification; typed, hash-bound evidence
  closure; structured claim-class authorization; symlink-safe scaffold writes;
  provenance/readiness templates; and adversarial regression tests for
  `manage-research-project`. The contracts now also separate requested claims
  from authorized claims, target validation from achieved validation, and
  declared readiness from contract/currency/policy/source-integrity states;
  bind domain and study-type applicability; reject placeholder scientific
  identities; require structured gate failure effects and technical-validation
  evidence fields; and restrict external-reference identities to DOI/URN while
  requiring mutable web content to be captured as a hash-bound artifact.
  The hardened contracts additionally bind assessor versions, explicit data
  requirements and code entry points; derive source IDs from path plus digest;
  validate artifact rows and byte sizes; require run input/output/validation
  IDs and logs to close; propagate assessed source IDs through artifacts; bind
  output artifacts back to runs; require scoped, dated decisions with reasons;
  and hash exact artifact, run, transitive run-artifact and log records so later
  rebinding cannot silently preserve readiness. Analysis units
  must also close against an explicitly ordered unit hierarchy, exposing common
  pseudoreplication-inducing declaration errors without claiming to validate
  the biological independence assumption itself.
- Added `bulk-rnaseq-upstream`, a self-contained paired-end FASTQ-to-count
  workflow with immutable shared-reference validation, HISAT2/featureCounts
  execution, transcript BED12 generation, human-mouse Xengsort routing,
  provenance manifests, forward-test prompts, and shell workflow smoke tests.
- Migrated and substantially refined `critical-paper-reading` with explicit
  source-completeness gating, claim–evidence provenance, causal calibration,
  domain-specific validity checks, reading modes, and forward-test prompts.
- Migrated `bulk-rnaseq-analysis` from RNAseq-Templates into the central skill
  collection while preserving RNAseq-Templates and TCGA as independent
  analysis backends.
- Added deterministic routing, backend discovery, scientific input-scale
  warnings, forward-test prompts, and automated router tests for
  `bulk-rnaseq-analysis`.

## manage-agent-ready-research-project-v1.0.0 - 2026-07-30

### Added

- Lifecycle modes: `init`, `retrofit`, `checkpoint`, `audit`, and `archive`.
- `minimal`, `research`, and `manuscript` project profiles.
- Safe non-overwriting project scaffold generator.
- Project-memory, portability, staleness, and manifest audit tool.
- Research and manuscript templates, conditional references, agent metadata,
  and forward-test prompts.
