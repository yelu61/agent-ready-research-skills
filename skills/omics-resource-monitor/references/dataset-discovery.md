# Dataset Discovery Workflow

Last checked: 2026-11-11.

This reference covers how to find relevant public datasets for a research question,
going beyond point-and-count resource monitoring to purposeful dataset discovery.

## Discovery vs. monitoring

| Task | Use | Output |
|---|---|---|
| Count how many datasets exist in a resource | `collect` mode | Snapshot with counts |
| Find datasets relevant to a biological question | Discovery workflow (this reference) | Accession list with provenance |
| Check whether a specific dataset is accessible | `lookup` + access policy | Access status record |
| Supply accessions to a downstream workflow | `handoff` mode | Handoff JSON |

Do not use resource-level counts for dataset discovery. A total GEO series count
does not help find pancreatic cancer scRNA-seq datasets; a targeted search does.

## Step 1: Translate the biological question into search dimensions

Before searching, record:

```yaml
discovery_intent:
  biological_question: "What is the question the data needs to answer?"
  disease_or_tissue: "e.g., pancreatic ductal adenocarcinoma, liver, blood"
  species: "human | mouse | other"
  assay_type: "RNA-seq | scRNA-seq | ATAC-seq | proteomics | spatial | ..."
  sample_type: "primary tumor | cell line | PDX | organoid | blood"
  required_metadata: ["treatment", "survival", "paired_normal"]
  minimum_sample_size: null  # or a number; justify it
  controlled_access_acceptable: true  # or false
```

This prevents scope creep and makes the search reproducible.

## Step 2: Choose the right resource for the question

| Assay / Data type | Primary resource | Secondary |
|---|---|---|
| Bulk RNA-seq (human disease) | GEO, SRA | ArrayExpress / BioStudies |
| scRNA-seq (human cancer) | GEO, TISCH2, CELLxGENE, HTAN | SRA |
| Pan-cancer multi-omics (TCGA/TARGET) | GDC | cBioPortal, UCSC Xena |
| Proteomics / phosphoproteomics | PRIDE, CPTAC/PDC | ProteomeXchange |
| Spatial transcriptomics | GEO, HTAN, 10x Genomics public data | SRA |
| Metabolomics | MetaboLights, METABOLOMICS WORKBENCH | GEO |
| Immune repertoire | ImmPort, VDJdb | SRA |
| Drug sensitivity / cell line | DepMap/CCLE | GDC |

Do not search all resources by default. Select 1–3 based on the assay type and
whether the question requires clinical annotation (use GDC/cBioPortal) or
experimental perturbation data (use GEO/SRA).

## Step 3: Construct and document the search query

For each resource, record the exact query used:

```yaml
search_query:
  resource_id: "geo"
  query_string: "pancreatic cancer[MeSH] AND scRNA-seq[All Fields]"
  filters_applied: ["organism:Homo sapiens", "study_type:Expression profiling by high throughput sequencing"]
  date_range: "2020-01-01 to present"  # if applied
  search_url: "https://..."
  search_date: "YYYY-MM-DD"
  result_count: 42
```

Do not use unqualified keyword searches and report counts as discoveries.
"cancer" in GEO returns hundreds of thousands of records; most are irrelevant.

## Step 4: Pre-screening criteria

Before inspecting individual accessions, define inclusion/exclusion:

| Criterion | Required | Notes |
|---|---|---|
| Assay type matches | Yes | Confirm from metadata, not just title |
| Species matches | Yes | Mixed-species studies need explicit flagging |
| Sample type appropriate | Yes | Cell lines ≠ primary tumors for most translational questions |
| Minimum sample / patient count | Yes | State the minimum and justify it |
| Required metadata available | Preferred | Survival, treatment, clinical stage |
| Controlled access manageable | Depends | Record if dbGaP / EGA application needed |
| Public release date | Record | Embargo lifted vs. pre-publication |

## Step 5: Record the final accession list

After screening, produce a discovery record:

```yaml
discovery_record:
  schema: "omics-discovery-record/v1"
  generated_at: "YYYY-MM-DDThh:mm:ssZ"
  discovery_intent: {...}  # from Step 1
  search_queries: [...]    # from Step 3
  accessions:
    - accession_id: "GSE12345"
      resource: "geo"
      title: "..."
      sample_count: 24
      metadata_completeness: "survival: yes, treatment: yes, stage: yes"
      access: "public"
      relevance_note: "matched inclusion criteria"
    - accession_id: "GSE99999"
      resource: "geo"
      excluded: true
      exclusion_reason: "bulk RNA-seq, not scRNA-seq as title implied"
  total_found: 42
  total_included: 8
  total_excluded: 34
  exclusion_summary: "27 wrong assay type, 4 insufficient samples, 3 no matching metadata"
```

Record excluded accessions with reasons. This documents the selection process
and enables reproducibility review.

## Step 6: Handoff to downstream workflows

After discovery, use the `handoff` mode to pass accessions to downstream work:

```bash
python3 scripts/extended_monitor.py handoff snapshots/omics.json \
  --resources geo,gdc \
  --accession GSE12345,GSE67890 \
  --intent dataset_search \
  --output handoffs/pancreatic-scrna.json
```

The handoff JSON can then be used by:
- `bulk-rnaseq-upstream` skill: for downloading and processing FASTQ files
- `bulk-rnaseq-analysis` skill: for importing processed count matrices
- `manage-research-project` skill: for recording the data acquisition milestone

## Limitations to declare

For every discovery record, state:
- Search date and resource-index freshness (indexes lag deposits by days to weeks)
- Whether "not found" means "does not exist" or "not indexed yet"
- Controlled-access datasets that were identified but not screened (access required)
- Known relevant datasets that could not be retrieved (institutional access, embargoes)

## Local reference deduplication & update review

When a local `Omics-Resources` registry is present, keep external monitoring
offline-safe and non-destructive:

1. **Cohort deduplication before downloading**: Check the local shared cohort
   cache first (e.g., `check_updates.py check-cohort <accession_or_keyword>`)
   so the same public cohort is never downloaded repeatedly into separate
   project folders.
2. **Candidate release review (never auto-overwrite)**: When tracking newer
   releases of MSigDB, GENCODE, OrgDb, or UniProt, record a
   `candidate_release.json` and run `check_updates.py diff-candidates` against
   the active single-latest registry. Promote an upgrade only after staging,
   smoke testing, and explicit user review.
