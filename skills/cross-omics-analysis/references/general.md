# Native inputs and analysis

Supply reviewed native General folders. Do not pass the RNA upstream FASTQ handoff or a filtered discovery list. Read RNA run_manifest.csv, workflow_status.csv, effective configuration, contrast_weights.csv, sample_metadata_used.csv, feature annotation, VST feature matrix and DESeq2 all-gene tables. For locked runs provide provenance/bulk-rnaseq/RUN/native.json as rna_inventory. Other native runs may be fingerprinted at import. Inspect protein manifest.tsv, parameters.json, handoff.json (proteomics-handoff/v1), samples, features, log2 intensities and all.tsv for the selected comparisons. Reject mismatched species, interactions and missing parents.

Paths in JSON resolve from the config file. Confirm names in the actual contrast tables. Minimal example for equivalent treatments in the same material:

```json
{
  "schema":"rna-protein/v1", "species":"human", "mode":"conditions",
  "evidence":"Study design documents a common treatment and vehicle at 8 h in the same cell model.",
  "rna_run":"../../analysis/runs/rna", "protein_run":"../../analysis/runs/protein",
  "rna_inventory":"../../provenance/bulk-rnaseq/rna/native.json",
  "comparisons":[{"id":"early","rna":"treated_vs_control","protein":"treat_vs_vehicle"}],
  "group_map":{"treat":"treated","vehicle":"control"},
  "alpha":0.05, "rna_min":0, "protein_min":0
}
```

- Name each real comparison once, in the intended order. Group mapping translates protein groups to RNA groups. Set reverse_protein to true on an individual comparison only for an explicitly opposite order. Record why. Confirm the sign multiplier in summary.tsv.
- A symbol must be unique within each source, exact case, with valid log2FC and adjusted p in both. Inspect exclusions in conditions/ID/mapping.tsv and coverage.tsv. Quadrants use raw RNA and aligned protein log2FC signs. The 3 × 3 grid uses adjusted p strictly below alpha and absolute effects at least the separate minima. No new joint FDR. NS is not evidence of no change.
- For mode specimens, add pairs pointing to a TSV with rna_sample, protein_sample, unit_id, specimen_id, timepoint, evidence. Document same material and donor or preparation. Match known parent IDs. Include each selected sample and independent unit once. Repeated measures are unsupported. Descriptive within-condition Spearman uses available pairs per feature with min_pairs at least 4. Report insufficient or constant rows. This is separate from per-contrast correlation across genes.
- Exact zero estimates are non-directional and labeled NS. Review common_background.tsv for the same measurable set across contrasts and paired_summary.tsv for effective pair counts in specimen mode.
- Optional panels is an object with path to a symbol GMT, species and optional `sha256` and `resource_id` (for pre-baked reference bundle provenance). Interpret coverage and direction as descriptive. A trajectory table follows configured order. Shared controls create dependence. Retain unmapped, ambiguous and untestable rows for audit.
