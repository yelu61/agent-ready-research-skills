# Snapshot and report contract

The helper uses Python's standard library and supports four subcommands.

## `collect`

```bash
python3 scripts/monitor_resources.py collect [--resources geo,sra] \
  [--timeout 20] [--output SNAPSHOT.json] [--force]
```

The default selects the six resources with implemented adapters. Additional
metadata-only registry entries can be selected by ID, but return a structured
`collector_unavailable` error without a network request. Output is JSON on
stdout unless `--output` is supplied. Timeout must be positive. Responses are
capped at 8 MiB.

The snapshot schema is `omics-resource-snapshot/v1`:

- `generated_at`: timezone-aware local collection time;
- `resources[]`: stable resource ID, name, modalities and access metadata;
- optional catalog context: category, resource kind, scope, aliases, upstream
  relationships, source basis, verification status and publication hint;
- `status`: `ok` or `error` for this collection attempt;
- `metric`: `{value, unit, definition}` on success, otherwise null;
- `source`: query URL, retrieval time, HTTP status, parser and response SHA-256;
- `resource_updated_at`: null unless an adapter actually collects that evidence;
- `error`: stable code and explanation on failure, otherwise null.

`metric_unit` and `metric_definition` remain present on failures so the report
can identify the attempted measurement without inventing a value.

## `report`

```bash
python3 scripts/monitor_resources.py report SNAPSHOT.json \
  --format markdown|csv|json [--output PATH] [--force]
```

The report schema for JSON output is `omics-resource-report/v1`. Markdown is
Chinese and includes a summary table followed by per-resource definitions and
sources. CSV has one row per resource and uses an empty `metric_value` for a
failed collection. Reporting does not access the network.

## `compare`

```bash
python3 scripts/monitor_resources.py compare OLD.json NEW.json \
  --format markdown|csv|json [--output PATH] [--force]
```

The comparison schema is `omics-resource-comparison/v1`. Possible states are:

- `added` or `removed` for resource membership changes, regardless of whether
  the available collection attempt succeeded; `old_status` and `new_status`
  preserve that attempt's result, with null for the absent side;
- `comparable` when both values and statistical definitions are compatible;
- `not_comparable` when unit or definition changed;
- `status_changed` when a resource appears in both snapshots and only one
  attempt succeeded;
- `unavailable` when a resource appears in both snapshots and both attempts failed.

Only `comparable` rows receive a numeric `change`. Comparison never modifies
its inputs and does not access the network.

## `validate`

```bash
python3 scripts/monitor_resources.py validate SNAPSHOT.json
```

Validation rejects duplicate IDs, invalid timestamps, negative or non-integer
success values, missing success evidence and missing error details. Snapshot
input is capped at 32 MiB.

## Writes and exit status

Local outputs use a temporary sibling followed by atomic replacement. Existing
outputs are not replaced unless `--force` is explicitly supplied after the user
has requested that destination update. Parent directories are created as needed.

- `0`: the requested local operation completed; for `collect`, every source succeeded;
- `2`: invalid input, write failure, or one or more failed collection attempts.

A completed report can therefore contain failed source records. Report the
failures rather than describing the entire monitoring run as fully successful.
