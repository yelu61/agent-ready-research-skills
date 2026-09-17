# Curated results

This directory contains explicitly selected current deliverables. Scientific
readiness and claim acceptance are recorded separately. Choose question or domain-module
navigation for the intended audience and document the current delivery here.
For example, a question-oriented layout is:

    results/
    └── <question_id>/
        ├── tables/
        ├── figures/
        └── report/

RNA-seq may instead use `00_report/`, `01_qc/`, `02_degs/`, `03_ORA/`,
`04_GSEA/`, and `05_custom_genes/`, with tables and figures within each module.
These examples are optional. Independent files and freely named collections are
valid; panel folders and figure numbering are not required. Create directories
when they have deliverables or explicit empty-result records. Complete
backend-native output stays in analysis/runs/<run_id>/; temporary intermediates
stay inside that run. Every managed curated file must link to its registered
native artifact and source run in RESULTS_MANIFEST.json. The provenance
registries retain immutable identities; the current manifest owns selection.

Use manage_results.py to update the explicit selection, preserve manual files,
roll back one update or freeze releases/<name> at a meaningful milestone.
Release snapshots include handwritten notes with visibly unregistered origin.

Share physical files and included relative report resources. Provenance records
identify source runs, but opening this delivery must not require those runs.
Complete reviewed module output and a short headline report may coexist.
