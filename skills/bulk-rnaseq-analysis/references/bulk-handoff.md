# bulk-rnaseq-handoff/v1

This optional, local data contract connects paired-end bulk HISAT2/featureCounts
to General. The producing and receiving skills remain independently installable.
Run the following checks from the respective skill root.

For automated execution via the external upstream repository follow
[locked execution](locked-execution.md). The detached upstream receipt is
outside this v1 data bundle. Supplied count matrices can enter General directly.

## Produce

Use a fresh output directory. Add the following example settings to a trusted
runner configuration after reviewing the reference, library protocol and samples.

```sh
HANDOFF_SAMPLES=/project/design/samples.tsv
HANDOFF_RUN_ID=counts_01
HANDOFF_SPECIES=human
HANDOFF_FEATURE_ID_TYPE=ensembl
HANDOFF_EXPERIMENTAL_UNIT=sample
RUN_MULTIQC=yes
STRANDEDNESS_SOURCE=library_protocol
STRANDEDNESS_EVIDENCE=/project/design/protocol.txt
```

Set HISAT2 and featureCounts orientation in that same file. Use one reviewed
pair (`none/0`, `FR/1`, or `RF/2`). The species must be human or mouse.
Use the actual identifier type of GTF gene_id (`ensembl`, `symbol`, `entrez`,
or `other`). The experimental unit is `sample` or `patient`. Supply patient_id
for the latter. Review repeated observations, technical replicates, library
preparation, patient mapping and biological independence separately.

Use UTF-8 tab-separated metadata. Keep unique sample IDs identical to FASTQ
prefixes. The runner reorders by ID and preserves additional design columns.

```tsv
sample	condition	pair_id
C1	Control	P1
C2	Control	P2
T1	Treatment	P1
T2	Treatment	P2
```

```sh
bash scripts/run_bulk_rnaseq_hisat2.sh /project/design/rnaseq.env --check-only
bash scripts/run_bulk_rnaseq_hisat2.sh /project/design/rnaseq.env
```

Quote paths containing spaces in the trusted shell configuration. For such
paths the runner uses temporary relative links during HISAT2 execution only.
The manifests retain original paths and the published members are regular files.

Omit all HANDOFF settings for the existing counts-only path. An enabled handoff
requires schema-2 reference fingerprints and MultiQC HTML. FASTQ hashes are
computed before processing and checked again before publication. Allow for two
additional sequential reads. Failed checks leave upstream diagnostics in place.
Only a verified bundle is renamed into `OUTDIR/handoff/`. Preserve original
inputs, reference, provenance and logs separately. Treat paths, QC reports,
sample records and copied protocol evidence as potentially sensitive.

## Verify and consume

Transfer the entire directory. Keep manifest and members together. Check
`manifest.json` against the [transport schema](../assets/schemas/bulk-rnaseq-handoff-v1.schema.json)
and verify the actual files with the bundled standard-library reader.

```sh
python3 scripts/bulk_handoff.py --manifest /project/upstream/handoff/manifest.json
python3 scripts/bulk_handoff.py --schema
```

The manifest declares completed status, no failed steps, run and reference IDs,
model, unit, orientation and unnormalized paired fragment counts. It binds 11
fixed local filenames by SHA-256. Never source files from the bundle.

| Members | Meaning |
|---|---|
| counts.tsv, features.tsv, samples.tsv | Gene-by-sample integer counts, distinct stable IDs and display symbols, exonic Length in bp, sample and design metadata |
| sample_qc.tsv, multiqc_report.html | HISAT2 overall alignment, featureCounts Assigned / sum of status counts and raw QC evidence |
| sample_manifest.tsv, fastq_sha256.tsv | Exact read-pair and BAM membership, original FASTQ digests |
| reference.meta.tsv, strandedness_evidence | Reference fingerprints and reviewed evidence |
| run_manifest.tsv, tool_versions.tsv | Configuration and input checksums, command, run parameters and tool versions |

The reader checks column and feature order, uniqueness, integer range, assigned
totals and file integrity. Missing optional rRNA and duplication percentages are
`NA`. Supply measured `rrna_percent` and/or `duplication_percent` in samples.tsv.
Without a supplied duplicate rate, two available raw FastQC mate summaries give
the mean of 100 minus each mate's deduplicated percentage. This is a sequence
QC estimate. It cannot establish PCR duplication or justify deduplicating counts.

For this v1 path an empty library, alignment below 50% or assignment below 30%
blocks automatic publication. Review alignment below 70%, assignment below 50%
and measured rRNA above 30%. Review missing QC metrics too. These are local
screening rules. Other assays may need separately reviewed handling. Never
drop a sample or edit a hash to make a check pass.

For General use `HANDOFF_FILE <- "/project/upstream/handoff/manifest.json"`,
matching SPECIES, explicit GROUP_LEVELS, COMPARISONS and an appropriate design.
Do not pass the featureCounts BAM header as sample IDs. In BulkAnalysisSpec set
`inputs.handoff` relative to the spec, backend `rnaseq-templates`, task `deg`,
input_scale `raw-counts`, the declared experimental_unit and
`workflow.entry_interface` = `general-shared-stages`. Validate every requested
module and apply the normal lock and capability checks. A valid handoff reports
`execution_ready=false`. The consuming skill reviews sample-level QC and design
before execution and audits the native input inventory afterwards.
