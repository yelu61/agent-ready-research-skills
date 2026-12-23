# Extended monitoring workflows

These helpers extend the base snapshot workflow. All report, dashboard,
notification-plan and handoff operations are offline. Only `stratify` performs
network reads, using the exact URLs in the supplied plan.

## Dimensioned statistics

Create an `omics-stratified-plan/v1` document with one explicit query per
combination of disease, species, omics type or other dimensions:

```bash
python3 scripts/extended_monitor.py stratify assets/stratified-plan.example.json \
  --output snapshots/stratified.json
```

Each query requires a unique ID, a registry `resource_id`, nonempty `dimensions`
and a complete `statistics` object containing URL, unit, definition and parser.
The URL must be HTTPS. The bundled example uses unqualified GEO cancer keywords
to illustrate the format; it is not a validated controlled-disease query.

The output schema is `omics-stratified-snapshot/v1`. Every result retains its
full dimensions and query provenance. A failed query has `metric: null` and an
error record; it is not zero. Different rows remain incomparable when their
units or definitions differ.

For real studies, map disease and species labels to appropriate controlled
vocabularies where available, and preserve the resource-native filter alongside
the normalized label. Do not infer a subgroup count from a total or assume that
a keyword implements a disease facet.

## Offline HTML dashboard

```bash
python3 scripts/extended_monitor.py dashboard old.json middle.json new.json \
  --output reports/omics-dashboard.html
```

The dashboard contains:

- latest snapshot success/failure summary;
- one single-series trend card per resource;
- inline SVG with accessible point titles and keyboard-focusable hit areas;
- a complete table containing every value, failure and statistical definition;
- selected light and dark color roles with no external CSS, fonts, scripts or CDN.

Each resource has its own y-axis; card heights must not be compared across
resources. Lines join only adjacent successful observations with an unchanged
unit and definition. Missing or failed observations remain visible as gaps. Any
definition change suppresses the numeric trend rather than silently combining
denominators.

The file is local output, not a deployed website. Rendering and visual review
are still required before claiming presentation quality or accessibility in a
particular browser.

## Notification plan without delivery

```bash
python3 scripts/extended_monitor.py notify-plan old.json new.json \
  --output notifications/events.json
```

The `omics-notification-plan/v1` payload includes collection status changes,
persistent failures, resource additions/removals and changed metric definitions.
Numeric changes are excluded by default; add `--include-numeric-changes` only
when such events are useful for the intended review.

`delivery_status` is always `not_sent` and `external_delivery` is false. This
command does not send Feishu, email, chat or other notifications. It can be called
by a scheduler after the user separately authorizes the schedule, destination,
delivery mechanism and credentials handling. No scheduler is installed by the
skill.

## Downstream handoff

```bash
python3 scripts/extended_monitor.py handoff snapshots/omics.json \
  --resources geo,gdc --accession GSE123 --intent dataset_search \
  --output handoffs/geo-gdc.json
```

Supported intents are `project_review`, `dataset_search` and `data_availability`.
The `omics-resource-handoff/v1` output preserves selected resource records,
source snapshot time and user-supplied accessions. Accessions are deduplicated
but not checked for existence or access permission.

`downstream_execution` is always `not_started`. A handoff does not modify a
research project, run a dataset search, download data or write a Data
Availability statement. The receiving workflow must perform its own evidence,
authorization and scope checks.

## Exit status and writes

- `0`: requested local artifact completed; for `stratify`, every query succeeded;
- `2`: invalid input, write failure, or at least one stratified query failed.

Outputs use the same non-overwrite default and `--force` behavior as the base
helper. Dashboard, notification-plan and handoff commands never modify input
snapshots and never access the network.
