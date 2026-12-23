# Flexible result selection and delivery

Use `scripts/manage_results.py` for an authorized change to current results,
one-step rollback, a named delivery release, or a reference-aware archive plan.
This is a local file workflow, not an analysis runner or a scientific acceptance
decision. `register_run.py` remains the sole writer of `RUNS.tsv` and
`ARTIFACTS.tsv`; the lifecycle helper reads those immutable identities.

Read [output-discipline.md](output-discipline.md) for batch prevention, legacy
navigation, manuscript mapping and the limits of dependency discovery.

## Select files, not required panels

Each selected item is a registered output artifact plus a destination relative
to the project's results root. Collections and labels are optional descriptive
text. A single figure, assembled figure, complete result table, or report can
be selected. Different analyses, backends and runs may coexist. No `panel_id`,
figure numbering, or fixed `tables/figures/report` hierarchy is required.

```json
{
  "schema_version": "research-results-selection/v1",
  "items": [
    {
      "artifact_id": "ART-REPLACE-WITH-REGISTERED-ID",
      "destination": "immune-related/pathways.pdf",
      "collection": "Immune-related findings",
      "label": "Pathway comparison"
    }
  ]
}
```

The selection is the **complete next managed selection**, not an append request.
For a one-file revision, retain every unaffected entry in the next selection;
do not submit only the replacement file.
Leaving an old managed file out removes it from current results after preserving
one rollback snapshot. A successful new analysis stays a candidate until this
explicit selection names its artifacts. Do not choose a run by newest timestamp.
For HTML, include every relative resource needed to open it; this helper does
not parse HTML or discover dependent JavaScript, images or style sheets.

```bash
python scripts/manage_results.py /path/to/project publish --selection workflows/bulk-rnaseq/selection.json
python scripts/manage_results.py /path/to/project publish --selection workflows/bulk-rnaseq/selection.json --apply
python scripts/manage_results.py /path/to/project verify
python scripts/manage_results.py /path/to/project rollback --apply
python scripts/manage_results.py /path/to/project release --name submission-2026-09 --apply
python scripts/manage_results.py /path/to/project verify --bundle releases/submission-2026-09
python scripts/manage_results.py /path/to/project archive-plan
```

Omit `--apply` to preview any mutation. Relative selection and bundle paths are
project-relative. Scripts are resolved from the installed skill directory.
Read `PROJECT_MAP.json` or fixed-v2 `provenance/PROJECT_LAYOUT.json` for the
results root; without either, the explicit default is `results/`. Existing
nonstandard delivery paths need a verified map before using this helper.

## Current results, rollback and portable releases

- `results/RESULTS_MANIFEST.json` is the current selection owner. It binds copied
  files to existing artifact IDs and freezes the relevant artifact/run rows,
  ancestor links, checksums and run metadata. `.result-provenance/` includes
  config, invocation, spec, readiness-report and log files where recorded.
  Source matrices and all native intermediates are not automatically copied.
- `provenance/result-lifecycle/previous/` holds just one previous managed
  selection. Repeating the identical selection creates nothing new. A rollback
  swaps the selected files while retaining today's untracked manual notes.
- `releases/<name>/` freezes **all current files**, including manual notes and
  manually assembled figures. Its `manual_files` inventory records checksums
  and `origin=manual_unregistered`; it does not invent an artifact ID, run,
  source lineage or scientific acceptance. A release name cannot be rebound.
  Register a manual analysis output and its real dependencies when provenance
  is needed. Hashes show byte consistency, not authenticity.

Inventory current contents against delivery scope before release; there is no
exclusion option. Preserve unrelated/private notes rather than silently including
or deleting them for submission. See the explicit-package alternative in
[output-discipline.md](output-discipline.md) when scopes differ. Large selections
need capacity for staging, rollback and release copies; helpers do not deduplicate
storage or check quotas.

Current selection does not add a parallel mutable artifact registry. References
to native IDs stay in the generated selection manifest. If an immutable release
is separately registered as an artifact, link it to its native sources through
the existing importer; do not register a changing current file as immutable.
An optional manuscript figure manifest can describe composition or ordering,
but must not become a second current-result authority. `panel_id` stays blank
unless actual manuscript layout needs it.

Publication requires a completed producing run and no recorded nonzero exit
code, validates selected and ancestor source bytes, and verifies copies before
installation. A blank historical exit code remains unknown; completion does
not establish scientific readiness. `scientific_readiness=not_assessed` is
explicit. Use the separate readiness contract for claims and acceptance.

Untracked current files are preserved. Unmanaged collisions, altered managed
files, path traversal, symlinks and case/Unicode path aliases are refused.
Do not automatically adopt or overwrite a manually curated legacy tree. Select
nonconflicting destinations or review a separate migration. Manual files travel
in releases but their provenance remains visibly unverified.

## Concurrency and interrupted updates

The helper shares the provenance-directory POSIX lock used by `register_run.py`.
It builds a validated sibling staging directory, rechecks the current file
inventory, renames the old tree aside, and installs the new tree. This protects
cooperating processes and detects edits during staging. The two directory
renames are **not one atomic filesystem transaction**: readers may observe a
brief missing results directory, and unrelated editors do not take this lock.
Do not edit current files during an update. No crash-durability or network-drive
transaction guarantee is claimed.

An interrupted switch retains `provenance/result-lifecycle/transaction.json`.
It names the project-relative `results` and `work` paths; mutations and archive
planning stop until recovery is reviewed. Inside `work`, `old/` is the original
tree when it has been moved, `new/` is the candidate when it has not been
installed, and `previous/` is the staged old managed snapshot. Ordinary caught
install failures restore the original results immediately and retain this
journal and candidate for inspection.

Recovery is explicit and manual in this version:

1. Stop other project writers. Read the journal; check that both paths stay
   inside the project and contain no symlinks. Preserve this recovery directory.
2. If `work/old/` exists, it is the pre-switch tree. Preserve any currently
   installed results separately, then rename `work/old/` back to the recorded
   results path. Do not replace a tree without first preserving it.
3. If `work/old/` is absent and current manifest's `manifest_sha256` matches
   `old_manifest_sha256`, the caught failure already restored the old tree.
   Verify the current bundle. For an initial unmanaged tree (no old manifest),
   inspect preserved files directly; do not infer identity from missing hashes.
4. Keep the inspected candidate if useful. Once the restored tree and previous
   snapshot are checked, remove the transaction journal to unblock commands.
   Remove only reviewed temporary staging content; do not delete native runs.

## Archive plans protect references and fail closed

`archive-plan` never deletes or moves files. It follows selected artifacts,
parent artifact IDs and producing-run input IDs across current results, the
rollback snapshot and all releases. It recognizes mapped native-run roots and
registered `runs/` / `tcga_runs/` paths. Unknown directories are not candidates.
Also inspect dependencies in manuscript claims, decisions, validation and active
work before cleanup. These are not automatically discovered; unselected negative
or sensitivity results may remain essential evidence.

The JSON includes `protected_run_ids`, `protected_native_directories`, and an
explicit `candidate_native_directories` allowlist. A populated legacy result
tree without a manifest, or any unregistered manual file with unknown
dependencies, leaves this allowlist empty. `unreferenced_registered_directories`
is review information and **must never authorize cleanup**. Register actual
manual dependencies before regenerating the plan; preserving extra native runs
is preferable to guessing whether a handwritten report uses them.

`project_root` and `freshness.sha256` bind registry and delivery bytes;
`freshness.scope_files` binds complete current/previous/release file inventories
so added files invalidate a previously generated plan. A backend cleanup must
check these fields immediately before applying its explicit candidate allowlist
and must retain its native dependency protections. Age or a failed status alone
does not authorize cleanup. This snapshot does not synchronize an unrelated
cleanup process with concurrent publication; stop concurrent publishers during
an archive operation or use the same project lock.
