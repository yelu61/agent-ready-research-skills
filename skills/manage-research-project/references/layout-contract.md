# Research project layout contract v2

## Scope and alternatives

This contract applies to a project that explicitly declares fixed v2 ownership.
It is the default for new formal scaffolds, not a universal research layout.
Use [exploratory-profile.md](exploratory-profile.md) for a four-file pilot record
and [project-map.md](project-map.md) to retain established custom paths. Read
the project's actual declaration before enforcing any v2-only rule below.

## Ownership model

A v2 project has four non-overlapping layers:

1. `workflows/` owns human-authored executable analysis source.
2. `analysis/` owns immutable specifications, readiness records, native runs
   and optional scratch notebook output.
3. `results/` owns explicitly selected current deliverables; scientific review
   and claim acceptance remain separately recorded.
4. `provenance/` owns source, layout, artifact and execution identity.

The data layer is orthogonal: source bytes belong in `data/raw/`, metadata in
`data/metadata/`, deterministic reusable derived data in `data/processed/`,
and frozen external references in `data/references/`.

## Workflow contract

Use one stable lowercase kebab-case workflow ID. Authored files belong only
under:

    workflows/<workflow_id>/
    ├── README.md
    ├── config/
    ├── scripts/
    ├── notebooks/
    ├── _legacy/
    └── backend.lock.json

Do not create top-level `scripts/` or `notebooks/`, or `analysis/config/`,
`analysis/scripts/` or `analysis/notebooks/`. A project may contain multiple
workflow directories, but each executable entry point has one owner. At
milestone closeout, squash retired one-off historical scripts into
`workflows/<workflow_id>/_legacy/` rather than keeping stacked round-based
trees (`supplement_v2/`, `integration/`, `appendix/`, `reanalysis/`).

The backend lock records a cloneable source and immutable revision. Backend
source is materialized outside the project; it is not a second project
framework and must not be stored under `analysis/backend/`.

## Execution contract

Formal notebook and CLI runs use:

    analysis/runs/<workflow_id>__<run_label>/

The run is one immutable backend-native bundle. Names such as `0-Config`,
`1-DEG` or `3-Visualization` may exist inside it and do not define project
navigation. Run-local checkpoints and intermediates remain inside that run.

Notebook source stays under the workflow; generated outputs and execution
records belong to the native run. Validate the notebook from a clean kernel
and retain configuration, environment, execution order and provenance. A
script conversion or second full CLI run is not a prerequisite for delivery.
`analysis/_scratch/` is the sanctioned disposable exploration zone for
threshold trials, outlier checks, one-off sanity scripts, and figure previews;
never cite it from final tables, figures, or checksum manifests, and clear it
at closeout. `analysis/notebook_output/<workflow_id>/` remains an optional
scratch path for legacy compatibility, not a required second output tree or a
deletion policy.

## Curated results contract

Choose first-level folders for the audience: scientific question IDs or domain
modules, for example RNA-seq `01_qc/`, `02_degs/`, `03_ORA/`, `04_GSEA/`.
Question-oriented projects may keep the following optional layout:

    results/<question_id>/
    ├── tables/
    ├── figures/
    └── report/

Independent files, user-named collections and assembled figures are equally
valid. Do not require panel folders, figure numbering or these three subfolders.
Document the chosen layout once in `results/README.md` or its HTML index.
Complete reviewed modules and selected headline findings can coexist; source
intermediates stay in native runs. [Result lifecycle](result-lifecycle.md) supplies
explicit selection, safe current updates, one rollback snapshot and immutable
named releases. The current selection manifest references native artifact IDs;
separately registered immutable delivery copies have distinct IDs. Use physical files and relative report
resources so the delivery remains usable after copying outside the project.
Source-run paths belong in provenance; they must not be needed to open results.

## Layout identity and compatibility

New formal projects without a custom map declare v2 in `provenance/PROJECT_LAYOUT.json`. The manifest
contains the canonical roots, run-ID pattern and backend policy. Agents and
domain skills must read it before choosing project paths.

Projects with `PROJECT_MAP.json` use its explicit mapping; the two manifests
cannot coexist. Projects with neither manifest retain legacy paths (or an
explicit exploratory profile). Audit formal legacy projects against their
existing canonical entry points. Retrofit may add missing governance records
but must not create `workflows/`, move files or synthesize a v2 manifest.
Migration is a separate, explicitly approved operation.
