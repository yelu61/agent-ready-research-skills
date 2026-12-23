# General v1

Resolve the helper relative to this installed skill. If a trusted compatible backend is absent, audit the supplied tables and create a proposed config when requested. Explain the missing runtime before promising execution.

```sh
python3 scripts/proteomics.py discover --backend "$PROTEOMICS_TEMPLATES"
python3 scripts/proteomics.py check /path/to/config.json
python3 scripts/proteomics.py run /path/to/config.json /path/to/new-run
python3 scripts/proteomics.py audit /path/to/new-run
```

Set the environment variable or use `--backend PATH` for each command that invokes code. Discovery looks for exactly one compatible repository among the current directory, project ancestors and Shared-Resources. Confirm the checkout is trusted. The new run's parent must exist. CLI and notebook use the same R pipeline. A passing audit checks local materialization and hashes.

## Input

A wide TSV, CSV or Excel sheet contains one unique protein-group key per row. The independent sample table uses `sample_id`, `subject_id`, `source_column`, `group`. Add named design covariates or specimen_id and timepoint as needed. Use pseudonyms. Declare exclusions with include and exclusion_reason. Never infer pairing from group order. Relative paths resolve from the configuration file.

```json
{
  "schema":"proteomics-general/v1", "format":"wide", "species":"human",
  "matrix":"abundance.tsv", "samples":"samples.tsv", "id":"Protein accession",
  "symbol":"Gene name", "scale":"linear", "zero":"missing", "normalization":"none",
  "paired":false, "min_fraction":0.6, "min_n":2, "min_df":2, "sensitivity":true,
  "contrasts":[{"id":"drug_vs_control", "numerator":"drug", "denominator":"control"}]
}
```

- For MaxQuant use `maxquant`, one family of LFQ intensity or Intensity columns and reviewed exclusion flags. For DIA-NN use `diann` with a wide Protein.Group matrix. Both native modes expect linear data with zero marked missing. Use `wide` for other scales. Zero on a log scale may be a real measurement.
- Optional `peptides` with `min_unique`, `flags`, `q_column` with `max_q`, `factors` and `numeric` refer to actual column headers. Each contrast is fitted separately. A paired model uses complete within-subject differences for each protein, with within-pair covariate differences. Do not treat technical runs as independent donors. Choose explicit inclusion and detection rules appropriate to the study.
- Use `normalization` of none or median. Evaluate vendor processing first. `sensitivity` compares the alternate normalization without imputing missing values. A stable comparison cannot rule out informative missingness.
- Each `collections` item needs name, path, type (msigdb or gmt), species and version. Pin sha256 where known. Optional `resource_id` records the upstream bundle identifier (e.g., from a pre-baked `.symbol.gmt` bundle manifest). Use a single MSigDB collection with an explicit subset for split collections, e.g. CP:REACTOME. GMT requires exact species-specific symbols. Inspect coverage and the ORA background before reporting.
- The run-wide `gsea_exponent` is 1 for weighted GSEA or 0 for a classical unweighted analysis. Only undefined terms retry at higher initial permutation counts. Check nPermSimple and exponent in GSEA.tsv. If skewed ranks prevent estimation, inspect QC, preserve the failure and report any separate unweighted sensitivity run. Never switch per term or choose by significance.
- Set `gsva: true` on a collection to request descriptive per-sample scores. This uses the complete, variable representative symbols within each contrast. Compare eligibility across runs before comparing scores. No inferential test is attached to these scores.
- For auxiliary annotation use `annotations` items with name, path, key (feature_id or gene_symbol), source id column `id` and value column `field`. Keep unmatched and one-to-many mappings visible. No extension changes the abundance model.
- Start with REPORT.md, report.pdf, sample_qc.tsv, contrasts.tsv and pathway_jobs.tsv. Retain the complete comparison table and log2 matrix. Handoff fields are input evidence only. An independent reviewer of sample matching can use a project-level measurement/pair table when available.
