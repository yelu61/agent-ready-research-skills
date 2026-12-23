---
name: omics-resource-monitor
description: "Collect, compare and report source-attributed statistics, access conditions and freshness for public or mixed-access omics data resources. Use for 公共组学资源统计、肿瘤多组学数据库整理、单细胞泛癌图谱、单细胞扰动资源、疾病/物种/组学类型细分统计、离线HTML仪表盘、快照趋势、异常通知载荷、下游交接、数据集发现和中国组学资源(NGDC/CNGB/GSA). Six live count adapters cover GEO, SRA, BioStudies, GDC, PRIDE and MetaboLights; a broader curated registry covers related resources. Skip gene annotation, omics analysis, controlled-data download and Data Availability writing. 边界：失败不等于零；不同口径不相加；待核验不冒充实测；不自动定时、发送或发布。"
---

# Omics Resource Monitor

Build reproducible snapshots of public omics-resource metadata. Keep resource
statistics, access conditions, collection health and update evidence separate.
The registry supplies stable definitions; live values come only from a successful
source response or an explicitly supplied prior snapshot.

The registry also contains a broader, explicitly unverified cancer-multiomics
catalog. Read [Tumor multi-omics registry](references/tumor-multiomics-registry.md)
for atlas/database/tool distinctions, screenshot provenance and deduplication.
Only six entries have implemented live count adapters; metadata-only entries
return `collector_unavailable` if selected for collection.

For Chinese and regional omics repositories (NGDC, CNGB, GSA, NODE, CGGA and
related resources), read [Chinese and regional resources](references/chinese-regional-resources.md).
These are registry-only entries without live adapters; use `lookup` mode and
verify access conditions and data sovereignty requirements before use.

For purposeful dataset discovery (finding relevant datasets for a research
question, not counting resource totals), read
[Dataset discovery](references/dataset-discovery.md). Discovery uses targeted
search with explicit inclusion/exclusion criteria and produces a provenance-tracked
accession list for downstream handoff.

## Select the requested mode

| Mode | Request | Outcome |
| --- | --- | --- |
| `lookup` | Explain or compare resource scope and access | Registry-backed comparison, labeled as curated rather than newly measured |
| `collect` | Obtain current resource statistics | JSON snapshot with values or explicit per-resource errors |
| `report` | Render an existing or newly collected snapshot | Chinese Markdown, CSV or JSON with source and metric definitions |
| `compare` | Show changes between two snapshots | Added/removed resources, status changes and compatible numeric differences |
| `validate` | Check a snapshot before use | Contract validation without network access |
| `stratify` | Collect explicit disease/species/assay query combinations | Dimensioned JSON with complete query provenance |
| `dashboard` | Render one or more snapshots | Offline HTML with accessible SVG trends and a full table |
| `notify-plan` | Prepare exception events for review or later authorized delivery | Notification JSON marked `not_sent`; no external delivery |
| `handoff` | Supply selected resources/accessions to another workflow | Standard handoff JSON with downstream execution `not_started` |
| `discover` | Find relevant datasets for a biological question | Accession list with provenance; read [Dataset discovery](references/dataset-discovery.md) |

For the four extended modes, read [Extended workflows](references/extended-workflows.md)
and use `scripts/extended_monitor.py`. They do not install schedulers, send
messages, deploy dashboards or execute downstream work.

Do not refresh every source for a conceptual question. Do not treat an old
snapshot as current: report its generation time and collect a new one when the
request requires current values. Read [Resource definitions](references/resource-definitions.md)
before interpreting counts or adding a resource.

## Collect only the requested sources

Resolve the helper from this skill's directory. The default resource set is
`geo,sra,biostudies,gdc,pride,metabolights`; use a comma-separated subset when
the request is narrower.

```bash
python3 scripts/monitor_resources.py collect \
  --resources geo,sra --output snapshots/omics.json
```

`collect` performs external reads but no remote writes. It writes no local file
unless `--output` is supplied. Existing outputs are preserved unless the user
has requested replacement and `--force` is supplied. A source failure remains an
error record: it is never converted to zero, and other sources are still
attempted. The command exits `2` when any requested source fails.

## Render and compare offline

```bash
python3 scripts/monitor_resources.py report snapshots/omics.json \
  --format markdown --output reports/omics-resources.md
python3 scripts/monitor_resources.py report snapshots/omics.json \
  --format csv --output reports/omics-resources.csv
python3 scripts/monitor_resources.py compare old.json new.json \
  --format markdown
python3 scripts/monitor_resources.py validate snapshots/omics.json
```

These commands perform no network access and never modify their input snapshots.
See [Snapshot and report contract](references/snapshot-and-report-contract.md)
for fields, overwrite behavior and exit codes.

## Preserve statistical meaning

- Keep `series`, `records`, `submissions`, `projects` and `studies` distinct.
- Do not sum resource totals or infer unique studies across overlapping archives.
- Compare numbers only when unit and definition are unchanged and both
  collections succeeded. Otherwise report `not_comparable`, `status_changed` or
  `unavailable` without calculating a numeric delta.
- Distinguish the resource's own update timestamp from `generated_at`, the local
  collection time. The current adapters leave `resource_updated_at` null when
  their count endpoints do not expose that evidence.
- Preserve source URL, retrieval time, parser and response SHA-256. A hash is
  evidence of the collected response, not proof that the resource's claim is
  scientifically correct.

## Access and update boundaries

Read [Source and access policy](references/source-and-access-policy.md) for
controlled-access, licensing and freshness decisions. Public metadata does not
make every underlying file public, and a successful count endpoint does not
prove that downloads, APIs or controlled-access applications are available.

Do not download controlled data, bypass authentication, treat registry access
notes as legal advice, start a scheduler, or publish a report unless separately
requested. A recurring monitor requires explicit scheduling authorization and a
chosen destination; constructing one snapshot does not establish a service.

## Completion

Return the requested report or comparison first, then state failed sources,
snapshot age, incompatible metrics and unverified update fields. For a live
collection, claim only responses actually obtained in that run. Registry and
fixture validation are engineering checks, not evidence that every external
endpoint is currently available.

[Evaluation requests](test-prompts.json) cover current-statistic requests,
offline reporting, failed endpoints, changed denominators, expanded-registry
provenance, dimensioned queries, dashboard gaps, notification-only payloads,
non-executing handoffs, near-miss routing and controlled-data boundaries.
Expected outcomes are review criteria, not claims that live external calls or
browser rendering have passed.

## Downstream integration

This skill produces accession lists and resource metadata that other skills consume:

- **`bulk-rnaseq-upstream`**: a `handoff` JSON with GEO/SRA accessions can guide
  FASTQ download and upstream processing. Record the accession, resource, and
  retrieval date in the upstream run configuration.
- **`bulk-rnaseq-analysis`**: a `discover` result identifying a cohort on GDC or
  cBioPortal informs which TCGA toolkit workflow to use.
- **`manage-research-project`**: a completed `discover` record is a data-acquisition
  milestone artifact; register it in the project provenance using the project
  manager's checkpoint mode.

A `handoff` output from this skill marks `downstream_execution: not_started`.
The receiving skill is responsible for its own access verification, preprocessing,
and scientific suitability assessment. Dataset accession alone does not establish
that the data matches the research question's design requirements.
