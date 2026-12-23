# Human graft in mouse host

For a confirmed CDX or PDX in mouse, offer both components as the standard option.
Keep the graft-only option when requested and report its limits. Confirm model
identity first. A mouse syngeneic tumour, same-species co-culture or humanized
host has different interpretation. The classifier identifies sequence species.

1. Review library preparation, paired read integrity and trimming. Use the
   [model guide](model_reference_routing.md) to freeze a two-species Xengsort
   index. Include each alignment genome FASTA unchanged in the correct set.
   Use the same reference IDs when preparing the component bundles. Retain
   the build manifest and labels `HOST_LABEL=mouse`, `GRAFT_LABEL=human`.
2. Preflight and run the [split config](../assets/xenograft_human_mouse.env.example)
   with `scripts/split_xenograft_xengsort.sh`. Use absolute paths.
   Inspect all five bins per sample against all input pairs and retain the
   excluded bins. Large shifts in assignability or very low library depth need
   review. Do not reassign ambiguous reads based on a desired result.
3. For each species use a distinct [v1 handoff](bulk-handoff.md). In both
   configs set `MODEL_MODE=cross_species_component`, `HANDOFF_EXPERIMENTAL_UNIT=sample`
   and `FASTQ_DIR=$SPLIT/species_split`. Supply one common reviewed UTF-8 TSV
   with `sample`, `animal_id`, `condition` and design covariates. Exactly one
   specimen per independent animal is supported. Animal pairing across species
   is automatic. Do not add a within-species pair_id solely to match compartments.

| Setting | Graft | Host |
|---|---|---|
| HANDOFF_SPECIES | human | mouse |
| R1_SUFFIX | .graft.1.fq.gz | .host.1.fq.gz |
| R2_SUFFIX | .graft.2.fq.gz | .host.2.fq.gz |
| REFERENCE_DIR | human bundle | mouse bundle |
| HANDOFF_RUN_ID and OUTDIR | new graft ID and directory | new host ID and directory |

4. Check strand evidence, library quality and MultiQC for each component.
   Run both trusted configurations using the requested locked launcher or
   standalone upstream workflow. After both succeed, create one detached receipt.

```bash
python3 "$SKILL_DIR/scripts/pair_xenograft.py" \
  --split "$SPLIT" --human "$HUMAN_OUT/handoff/manifest.json" \
  --mouse "$MOUSE_OUT/handoff/manifest.json" --output "$P/upstream/pair.json"
```

The pairing script rechecks both handoffs, species roles, component genomes
against the split index manifest, exact sample sets, metadata and split FASTQ
hashes. It checks the five-bin total and binds the assignment table. Run it
while classified files and the original index manifest are present. Reuse the
original split filenames and bytes. The receipt cannot verify the source animal
labels or determine classification accuracy. Keep both upstream receipts for
locked runs. An upstream-only request ends here.

For downstream work pass both complete v1 directories, `pair.json` and
`$SPLIT/qc/species_assignment.tsv` to the analysis skill. A single matrix
produced by aligning all reads to one species cannot reconstruct this pair.
