# Dependencies and validation boundary

Each skill bundles its own authored instructions, helper scripts, schemas,
references and MIT license. External software, scientific datasets and other
skills are not bundled. No install or network access is required for reviewing
materials already supplied to the reasoning and paper-reading workflows.

| Package | Core runtime | Additional requirements for execution | Optional adapters and fallback |
|---|---|---|---|
| manage-research-project | A capable agent and accessible records for planning/review; Python 3.11+ and standard library for helpers | Safe helper writes require POSIX file operations; registry appends also require `fcntl` | Domain review skills can supply evidence; absent reviewers leave scientific readiness `not_assessed` while management, structure/provenance and handoff work complete |
| omics-resource-monitor | Python 3.11+ and standard library for registry, reporting and comparison helpers | HTTPS access to selected public metadata endpoints for live collection; offline report/compare needs only a local snapshot | No third-party package or credentials are bundled; source failures remain explicit and controlled-data download is not implemented |
| bulk-rnaseq-upstream | Bash, Python 3.9+, Unix utilities for local validation | HISAT2, SAMtools, featureCounts. UCSC converters for BED12, RSeQC for strand checks, FastQC and MultiQC for QC, Trimmomatic and Java for optional trimming, Xengsort in a separate environment for mixed species | See the [environment and evidence guide](skills/bulk-rnaseq-upstream/references/runtime-and-sources.md) for Apple Silicon recipes, launchers and validation scope |
| bulk-rnaseq-analysis | Python 3.11+, standard library for routing/preflight | An explicitly identified RNAseq-Templates or TCGA backend checkout and that backend's R environment; executable readiness requires revision-bound capability evidence | Project manager and other skills are optional. With no backend, deliver plan/audit with execution readiness false |
| proteomics-analysis | Python 3.9+ standard library for discovery and auditing | Trusted Proteomics-Templates checkout and R with limma, statmod, digest, jsonlite. Excel requires readxl and ranked enrichment uses enrichit. | Optional local gene sets and annotation tables. Review design and prepare a configuration when execution is unavailable. |
| cross-omics-analysis | Python 3.9+ helper. Backend requires Python 3.11+, pandas, NumPy, Matplotlib | Trusted CrossOmics-Templates checkout and two completed General runs | Review unit, contrast and mapping evidence without launching models if the backend is absent. |
| critical-paper-reading | A capable agent and supplied source material | Network/source tools only when fetching or verifying current external evidence | Other skills are optional; unavailable full text or lookup is an explicit evidence gap |
| scientific-reasoning | A capable agent; Python 3.11+ only for optional handoff validator | Supplied question, evidence and study context | scLucid, single-cell reviewer and named perspectives are optional; use native reasoning and generic lenses |
| scrna-analysis-core | A capable agent; Python 3.11+ for helper scripts | Inspecting `.h5ad` needs AnnData, NumPy, SciPy and pandas (plus their HDF5 dependencies) | scLucid and other skills are optional. Without numerical dependencies, complete a document-based review and mark object inspection unperformed |
| omics-figure-craft | A capable agent; Python 3.9+ standard library for `scripts/verify_figure_exports.py` | Optional Poppler (`pdfinfo`, `pdffonts`) and libtiff (`tiffinfo`) enable full embedded/Type-3 font verification; stdlib parsers handle SVG XML, PDF `/MediaBox`, PNG `IHDR`/`pHYs`, and TIFF IFD metadata | Standalone without sibling or third-party plotting skills; missing optional CLI utilities emit explicit warnings rather than false passes |
| agent-workspace-profile | A capable agent and Python 3.11+ standard library for the index helper | None for validation; reading the index requires regular file access and does not follow symlinks | `manage-research-project` owns project records; this skill adds no connector, sync agent or usage meter |

See each skill's source/runtime reference for exact commands, supported data
contracts and limitations. Dependency absence must never be reported as a
successful execution. This repository does not ship scLucid or persona skill
sources and has no runtime import from them.

The project manager's exploratory profile, layout mapping and sample-relation
checks add no external packages. The exploratory memory audit needs POSIX
no-follow reads; the sample CSV/TSV validator is read-only. A project map does
not add custom-path support to a separate analysis backend.

## Management capabilities and external systems

The unified manager supports project review, planning, milestone acceptance
and portfolio recommendations as agent workflows. Checkpointing can update
authorized local records. Existing helpers scaffold/audit workspaces, build
and verify source manifests, register run/artifact metadata, inspect declared
sample relationships and validate the supported readiness-v1 contract.

The skill does not bundle an external project-service adapter, persistent event
queue, transaction recovery system or scheduler. A live service operation
requires an actually available connector, verified schema and appropriate
authorization. A local derived view cannot replace an unavailable external
task owner. Writing instructions about conflict checks or deduplication does
not implement atomic updates or durable exactly-once behavior.

No analysis backend is needed to compare supplied project summaries or record
an administrative change. Scientific analyses retain their own data/runtime
requirements; management cannot substitute a passing structure check for
domain evidence.

## Repository checks

The optional General handoff requires MultiQC, a schema-2 reference and
reviewed strand evidence on the producing side. The reader uses Python 3.9+
standard library, including when launched from R. The analysis skill retains
its Python 3.11+ requirement. Both skill packages carry the same standalone
reader and schema. The real-tool integration test lives in RNAseq-Templates
as `tests/integration_bulk_handoff.py` and requires the separate workflows.

The standard-library test run checks contracts, routing helpers, reference
reachability, filesystem safety and synthetic shell workflows. It does not
measure automatic model skill selection. Numerical single-cell cases skip explicitly if the
AnnData stack is unavailable. To run those cases, use a separate environment:

```bash
python3 -m venv .venv-validation
.venv-validation/bin/python -m pip install -r tests/requirements-numerical.txt
.venv-validation/bin/python -m unittest discover -s tests -v
```

The numerical CI job checks imports before testing so a broken dependency stack
cannot silently turn all numerical cases into skips. Pins identify a regression
environment, not recommended analysis defaults or a certified production stack.
No full FASTQ-to-count run, real R backend analysis, or biological benchmark is
implied by passing these tests. Readiness v1 is the supported project-manager
interface; its experimental v2 library is not a supported command-line gate.

Skill `test-prompts.json` and reference evaluation cases are reusable requests
and expected outcomes. An independent agent run on synthetic records can test
scope, record updates and claim boundaries, but cannot establish live connector
behavior or long-term productivity. Report those runs separately from unit
tests, together with inputs, actual outputs and unperformed checks.
