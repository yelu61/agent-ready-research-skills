# Wet Lab Experiment Tracking

Last checked: 2026-11-11.

Research projects often combine computational analysis with wet-lab experiments. This reference extends the project management framework to track wet-lab work, ensuring that biological materials, experimental batches, and their derived data are properly linked.

## Wet lab as a first-class project component

Wet-lab experiments are not simply "inputs" to computational analysis. They are project milestones with their own:
- Quality control checkpoints
- Provenance requirements (cell line passage, reagent lot numbers)
- Failure modes (batch effects, contamination)
- Traceability requirements (from biological material → library → sequencing → data)

## Biological material tracking

For each biological sample in a project, record:

```yaml
biological_sample:
  sample_id: "unique stable ID"
  material_type: "primary tumor | cell line | PDX | organoid | blood | tissue"
  source:
    patient_or_animal_id: "..."
    collection_date: "YYYY-MM-DD"
    collection_site: "..."
    passage_number: null  # for cell lines
  storage:
    location: "freezer_id / rack / box / position"
    storage_date: "YYYY-MM-DD"
    storage_condition: "-80°C | liquid N2 | ..."
  qc_status: "passed | failed | not-done"
  notes: "..."
```

Do not reuse sample IDs across projects. Sample IDs should be stable and human-readable (not auto-incremented integers that may collide).

## Experimental batch tracking

Record each distinct experimental execution (a "batch") as a provenance unit:

```yaml
experimental_batch:
  batch_id: "unique ID"
  experiment_type: "library preparation | immunostaining | Western blot | FACS | ..."
  date: "YYYY-MM-DD"
  operator: "..."
  samples_included: ["sample_id_1", "sample_id_2"]
  protocol:
    name: "protocol name and version"
    deviation: null  # any deviation from standard protocol
  reagents:
    - name: "reagent name"
      lot_number: "..."
      expiry_date: "YYYY-MM-DD"
  instrument: "instrument name and model"
  output_files: ["path/to/raw/data"]
  qc_outcome: "passed | failed | partial"
  notes: "..."
```

## Sample-to-data traceability chain

For sequencing experiments, the full traceability chain must be recorded:

```
Biological sample → Extracted nucleic acid → Library → Sequencing run → Raw FASTQ → Processed data
```

Each step should have:
- An ID
- A date
- QC metrics (yield, concentration, fragment size distribution, etc.)
- The person or batch that performed it

This chain is required for:
- Identifying the source of batch effects
- Reprocessing if a downstream error is found
- Connecting computational results back to biological material for follow-up experiments

## Wet-lab milestone types

Add these milestone types to project planning:

| Milestone type | Acceptance criteria |
|---|---|
| Sample collection / acquisition | QC metrics met, consent/ethics confirmed, storage confirmed |
| Library preparation | Concentration ≥ threshold, fragment size correct, duplicate rate < threshold |
| Sequencing run | Per-sample read count ≥ target, quality score distribution acceptable, MultiQC report reviewed |
| Wet-lab validation | Orthogonal assay confirms computational finding; negative control behaved as expected |
| Reagent validation | Antibody specificity confirmed, cell line authentication (STR), mycoplasma negative |

## Integration with provenance-contract.md

Wet-lab tracking extends the provenance model:
- `biological_sample` records are upstream of `RunRegistration` records
- Link computational runs to their source biological material via `source_sample_ids` field in RunRegistration
- Changes to biological sample metadata (re-QC, contamination discovered) trigger a staleness review of dependent computational results

## Failure tracking

Wet-lab failures are project events, not embarrassments to omit:
- Record failed experiments with their ID, failure mode, and what was learned
- Failed experiments still consume time and resources; track them for portfolio planning
- A failed validation experiment is scientific evidence (negative result) and should be recorded in the project's decision log
