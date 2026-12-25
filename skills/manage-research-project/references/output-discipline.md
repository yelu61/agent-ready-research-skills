# Reduce batch growth and keep manuscript versions traceable

Apply this within the requested work. These are operating rules over existing
files and helpers, not automatic caching, deduplication or garbage collection.
Do not scan every project, migrate layouts or clean up files merely because
this reference is loaded. Use [result-lifecycle.md](result-lifecycle.md) for
commands and [provenance-contract.md](provenance-contract.md) for identity rules.

## Choose the smallest valid change

| Change | Reuse | Produce and check |
|---|---|---|
| Inputs, sample scope, method, model or analysis parameters | Unaffected verified upstream stages | Affected analysis outputs and actual execution records; reassess dependent claims/readiness |
| Font, color, layout, panel order or export format | Exact selected numerical outputs | Render derivative or documented manual edit; check labels, values, cropping and source correspondence |
| Manuscript wording, caption or numbering | Selected evidence | Owning text and affected mappings; check evidence support and cross-references |
| Task/status update | Existing run and result records | Only changed fields in their owning record |
| Interrupted/repeated request | Verified compatible completed stages | Supported unfinished stages or no-op; record an actual rerun if one occurs |

Before reuse, check relevant input identities, parameters, code/environment
bindings and completion/integrity evidence. Matching filenames or a prior PASS
alone is insufficient. If reuse cannot be established, state the specific gap
and execute only necessary authorized work; do not declare a cache hit.
Respect backend resume constraints. Immutable completed runs are not writable
workspaces: render into a small derivative location using original artifacts
as inputs. Preserve actual failure/completion states. Do not relabel a failed
whole run as completed because one stage is reusable; incomplete producer
records can block managed selection. Resolve that gap from real stage evidence.

Do not rerun statistics solely for a cosmetic change. Display changes that alter
shown samples, thresholds, transformations or interpretation need corresponding
domain checks. Retain unaffected numerical validation; assess staleness for
readiness bindings actually changed, including render code. Never invent a run
for a hand-edited figure or prose revision.

## Keep three responsibilities, without three full copies

- **Native evidence:** inputs, actual runs and immutable registered derivatives.
  Reference shared source/intermediate identities rather than copying large
  matrices into each run when supported by the backend. Keep required native
  bundles intact. Do not use hardlinks/symlinks that permit mutation or violate
  helper contracts. Preserve reconstructable code/config/environment evidence;
  a dirty Git commit alone does not capture executed code.
- **Current selection:** one entry point for the files adopted for the stated
  use. Keep stable destinations; source IDs/hashes identify revisions. Candidates
  do not automatically replace reviewed results. Select explicitly under the
  user's existing authorization and evidence, not by newest timestamp or largest
  version suffix. Record unresolved choices.
- **Milestone release:** freeze only for a requested review, submission, revision
  or other declared delivery. Keep its scope and identity immutable. Do not make
  a release after every run, chat or style adjustment.

Edit mutable authored sources in place with existing version control or one
scoped recoverable backup for a substantial replacement. Do not introduce Git,
auto-commit or copy the project for each edit. Unregistered scratch previews may
use a bounded working location; inspect contents before replacing them.
Registered outputs and releases retain their original bytes. Do not prune
history/backup files without checking dependencies and scope.

Reuse the current selection owner. Managed projects use
`results/RESULTS_MANIFEST.json`; manuscript indexes reference it rather than
independently selecting versions. Without registries, use the existing README,
project note or figure index to point to evidenced current files and label
unknown provenance. Preserve paths and manual curation; do not fabricate runs
or bootstrap registries just for navigation. If adoption is unknown, present
candidates without declaring a final version. Formal helper adoption needs a
separately scoped, evidence-backed registration/mapping step.

For managed updates, retain all unaffected current entries: `publish --selection`
consumes the complete next selection, not a patch. Keep its specification at the
existing path. Identical selection is a no-op; use the single helper rollback
slot instead of parallel dated copies. Do not edit managed destinations directly.

## Connect manuscript materials to evidence

When manuscript work needs it, extend the existing figure/deliverable index or
project note, not parallel figure, panel, version and submission spreadsheets.
For each affected item, record:

- stable result/claim key and manuscript location (figure/panel/table or section);
  numbering is presentation metadata, not result identity;
- selected artifact, source run and exact bytes where known;
- corresponding caption, Source Data, statistical/method details and composition
  dependencies for assembled figures, with file/version or hash references;
- intended use and actual review/acceptance state, including unresolved items.

Reuse existing IDs; a stable local key and honest provenance gaps suffice for
legacy navigation. Relabeling Figure 2A as Figure 3B changes the location, not
scientific identity. Reanalysis triggers review of dependent figures, tables,
Source Data, captions, numerical statements and method text. Update what changed
and mark unresolved dependent items stale. Directory/hash checks alone do not
establish that manuscript content was checked or scientifically accepted.

Before freezing, reconcile manuscript, figures, legends, supplements and Source
Data against the index and intended delivery list. Include relative resources
and check reports open without the live run tree. Exclude raw data and large
native objects unless needed and permitted. Record included/excluded scope in
the existing release record; review and submission may require different files.

The `release` helper copies **all current files**, including untracked notes;
it has no exclusion switch. Inventory contents first. If out-of-scope/private
material is present, do not call it a clean submission bundle. Preserve those
files; within authorized packaging scope, build a separate explicitly enumerated
delivery with hashes and provenance references, or resolve the precise scope
conflict. Store a custom package in the project's existing export/delivery area
outside helper-managed `releases/`, unless its manifest satisfies the helper's
bundle contract. `archive-plan` scans every directory in `releases/`
and refuses unknown bundles. Record the custom package's dependencies in the
existing delivery index and explicitly protect them during cleanup: the helper
does not automatically discover exports elsewhere. Do not create a second
current-selection owner, delete notes, alter frozen releases or invent CLI flags.
Manual-file checksums do not establish analysis lineage or acceptance.

## Plan retention from dependencies and cost

For cleanup, inspect the named project and prioritize large paths. Avoid
rehashing all raw data merely to list sizes; distinguish estimates from measured
bytes. Use existing manifests and verify relevant candidates before mutation.
Prefer one compact action list over a new report per folder.

Protect raw/source data, irreplaceable annotations, current/rollback/release
dependencies, and evidence cited by claims, decisions, validation or active work.
Include negative results and sensitivity analyses needed to explain the paper
even when absent from current figures. `archive-plan` covers registered delivery
ancestry; it does not search all prose, notebooks or scientific decisions. Its
candidate list is an upper bound for review, not proof of disposability.

Classify other material as retained evidence, reproducible cache/temporary
output, verified duplicate, cold-archive candidate or unknown. A proposed action
identifies path, size basis, dependency/reconstruction evidence, operation and
recovery route where applicable. Expensive or uncertain regeneration may justify
retention. Same hash does not authorize removing a path another tool uses; age,
failure status and filename suffix are not deletion criteria.

No automatic keep-last-N/age policy applies to evidence. Preserve interrupted
transactions and unknown/manual dependencies until resolved. Before authorized
cleanup, recheck freshness/references, stop competing writers, preserve required
recovery material and verify retained paths afterward. Do not broaden scope or
repeatedly request permission for already-authorized operations.

Moving to `archive/` on the same volume does not free space. Verify a cold copy
before authorized source removal; measure compression savings. Current-result
staging, rollback and releases also consume space: check available capacity
when large outputs make copying material. Helpers do not deduplicate or enforce
quotas. Report actual changes/checks and measured recovery when available; never
promise space savings from a plan.

## Unified external release checklist (Gate 1–3)

Before delivering any research bundle externally (regardless of L1/L2/L3 weight):

- **Gate 1 — Design & unbiased audit**: Verify scale, independent units,
  pairing/covariates, unbiased full-library summaries before targeted focus,
  and paired sensitivity checks.
- **Gate 2 — Visual & narrative QA**: Keep `S1` diagnostic plots out of final
  submissions; inspect rendered PDF/PPTX pages for zero overlaps, zero
  clipping, and zero blank pages; ensure claims stay within tested evidence
  and `NS` is not described as statistical equivalence.
- **Gate 3 — Clean-ZIP hygiene**: Ship one canonical version (older `v*` drafts
  archived outside the bundle), 0 symlinks, 0 OS/build junk (`.DS_Store`,
  `__MACOSX`, `*.validation.json`, checkpoints), 0 machine-local path leaks,
  file permissions `>= 0644`, closed-loop `SHA256SUMS.txt`, and valid ZIP CRC.
  When a sibling `Omics-Delivery` checkout is available, invoke its
  `python/audit_delivery_bundle.py --verify-sha256` and
  `python/render_visual_qa.py` helpers.

## Three-zone lifecycle & milestone closeout

To keep multi-round omics studies lean and prevent script/run sprawl before
sealing final checksums:

1. **Disposable exploration (`analysis/_scratch/`)**: threshold trials, outlier
   checks, one-off verification scripts, and figure previews stay here; never
   cite them from final tables/figures or checksum manifests.
2. **Canonical workspace (`workflows/<modality>/{config,scripts}/` +
   `analysis/runs/<canonical>/`)**: prefer `*-Templates` and `Omics-Delivery`
   before writing new project scripts; keep active project-specific scripts
   `<= 6` and update role-based entrypoints in place rather than stacking
   `supplement_v2/`, `integration/`, `appendix/`, or `reanalysis/` trees.
   Document justified template bypasses (`template_bypass_reason` or
   `pre-template legacy`) in `README.md` or `spec*.json`.
3. **Closeout before final `SHA256SUMS`**:
   - Delete `analysis/_scratch/`, `analysis/**/failed_*`, and `.DS_Store` /
     `._*` / `~$*` junk.
   - Prune superseded intermediate runs and heavy regenerable binaries
     (`workflow_state.rds`, `*_fit.rds`, raw per-job ORA/GSEA shards) after
     verifying consolidated tables, figures, and reports.
   - Move retired one-off historical scripts into `workflows/<modality>/_legacy/`.
   - Run `python3 <Omics-Delivery>/python/audit_project_hygiene.py <project_root>`
     when available before freezing final `SHA256SUMS.txt`.
