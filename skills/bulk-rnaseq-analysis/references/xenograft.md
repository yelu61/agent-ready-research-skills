# Paired human and mouse General analysis

For human-in-mouse CDX/PDX, offer this two-component path by default after
confirming the model. Keep a requested single compartment in scope and document
the missing compartment. No automatic species inference from gene names.
Use one specimen per independent animal. Multiple tumours per mouse,
longitudinal sampling, donor clustering and cage assignment need explicit
design review. Humanized mice may include human non-tumour cells.

## Intake

```bash
python3 scripts/backend_router.py route --source fastq --analyses xenograft,gsea --json
python3 scripts/backend_router.py route --source external --input-type raw-counts --analyses xenograft --json
```

- Paired FASTQ requires one human-graft/mouse-host split, separate audited
  component counts, both complete [v1 handoffs](bulk-handoff.md) and the
  upstream pairing receipt `bulk-xenograft-pair/v1`. Review every QC flag.
  Retain the original assignment TSV and exclude all three uncertain bins.
- For existing **separated integer count matrices**, document species
  assignment and reference provenance. Replace `pair` with
  `"external_split_source": "provider, method, reference versions, report ID"`.
  Remove `assignment` if unavailable. No component read fractions are inferred
  from counts. A single matrix aligned to one genome cannot supply two roles.
- If only TPM, normalized values or mixed counts are available, do not
  round, relabel or feed them to this entry point.

## Plan and run

1. Follow [locked execution](locked-execution.md) for **two** General
   configurations and specs, using the same new frozen General release with
   `templates/General/xenograft.R` and `RNAseq_lib/xenograft_utils.R`.
   Reassess the exact revision. Old locks and bindings do not transfer.
   Put both specs under `workflows/bulk-rnaseq/`. Run execute-mode preflight
   for each, pointing at its own input and readiness paths. Stop before
   invoking the individual fits if using automatic execution below.
2. Use `workflow.species` human and mouse, unit sample and an exploratory
   or descriptive claim. Match sample, animal_id and condition columns
   as text, biological metadata, covariates, contrasts, directions and
   weights. One shared specimen table is preferable. Use stable model keys,
   separate species annotation, independent filtering and normalization.
   Inspect sample depth, treatment-dependent composition and QC separately.
   A matched pair of species does not double replication or imply a paired
   design within each General model.
3. Copy [the plan](../assets/xenograft-plan.json) into that directory.
   All paths resolve from the plan. Replace source labels with actual
   resource/version information. Remove unused optional modules and their
   files. Supply at least one mapping. Use reviewed TSVs with these headers.

| Module | Columns | Scope |
|---|---|---|
| orthologs | human_id, mouse_id | Stable gene IDs, including exact version suffix if modelled. Supply all relationships to expose non-unique mappings, or a curated strict 1:1 list. |
| pathways | human_collection, human_id, mouse_collection, mouse_id | Reviewed equivalent terms by collection and term ID. Require matching signed ranking conventions and both complete frozen GSEA outputs. |
| ligand_receptor | ligand_species, ligand_id, receptor_id, evidence | human or mouse source, opposite species receptor, explicit evidence of cross-species compatibility per row. No same-symbol inference. |

```bash
python3 scripts/run_xenograft.py --project "$P" \
  --plan "$P/workflows/bulk-rnaseq/xenograft.json" --run-id bulk-rnaseq__joint01
python3 scripts/run_xenograft.py --verify-delivery "$P/results/bulk-rnaseq__joint01"
```

Use `--integrate-only` to reuse two intact locked General runs. If one side
failed, retain it, correct the cause, give the replacement run a fresh ID,
complete it via the normal launcher, then integrate both. Use a fresh joint ID
for changed crosswalks. Refit both for a changed inclusion set or comparison.
Do not edit a completed run. The standard launcher targets the ordinary
`analysis/runs`, `provenance/bulk-rnaseq` and `results` layout.

## Interpretation and delivery

Keep both General deliveries and the third, checksummed joint folder.
Read the paired QC table, crosswalk denominators, missing/invalid rows, and
actual contrast weights before interpreting direction. Log2 fold changes are
unshrunken and NES directions use complete GSEA tables. A significant finding
on just one side does not test a species difference. Species fractions measure
assigned RNA pairs, never cell fractions. Co-expression uses ranks of matched
VST values adjusted for the fitted design across all animals. Fewer than four
residual degrees of freedom, missing features or constant residuals give no
coefficient. Ligand–receptor rows are hypotheses only. No pooled P value,
test of communication, purity estimate or causal conclusion is produced.
