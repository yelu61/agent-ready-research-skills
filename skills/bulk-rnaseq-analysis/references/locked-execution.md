# Verified General batch execution

Use Python 3.11+ from the analysis skill directory. The two independent
backends must expose the launch interfaces below. For an existing normalized
matrix, check the [scale rules](analysis-spec.md) and route to a compatible
method. This particular batch entry point requires unnormalized integer gene
counts. No FASTQ or upstream receipt is required for externally supplied counts.

Use trusted script sources and reviewed shell/R configs. A digest detects
changes relative to trusted evidence. It cannot establish authorship, validate
the study or sandbox executable configuration. Use a fresh run ID for each
analysis. Respect project layout overrides. This launcher targets the standard
`analysis/runs`, `results` and `provenance/bulk-rnaseq` paths.

## 1. Select an exact runtime for each needed backend

Set absolute paths for `P` (project), `CACHE` (external runtime cache),
`RNASEQ_TEMPLATES_ROOT` and, for reads only, `UPSTREAM_PIPELINES_ROOT`.
Use the source designated by the project. The examples use a v2 layout.

```bash
W="$P/workflows/bulk-rnaseq"
python3 scripts/backend_lock.py freeze --backend rnaseq-templates \
  --root "$RNASEQ_TEMPLATES_ROOT" --cache-root "$CACHE" \
  --output "$W/backend.lock.json" --json
```

Use the returned absolute `root` as `GENERAL`. Lock types are independent of
project layout version and the data handoff schema.

- `create` creates a v1 lock from a clean cloneable checkout with an exact
  commit. Use the checkout for execution. Git materialization uses the recorded
  origin and commit, with normal network permissions.
- `freeze` explicitly builds a v2 local release. Profiles cover RNAseq-Templates
  General, the paired-end Upstream-Pipelines runner and the
  [TCGA Toolkit runtime](tcga-toolkit.md#local-tcga-runtime-lock).
  Only profile files are copied. Inspect `files` before use, including any
  uncommitted source selected for the release. The lock contains a
  `sha256:` revision, content URN and SHA-256 for each file. Missing, changed,
  linked or additional files fail verification. Finder can add a regular
  file named exactly `.DS_Store` at any depth. It is ignored without editing
  the release or its lock. Links, special files and directories with that
  name fail, as do other additional files such as `._script.R` and `.Rprofile`.
  The working checkout can evolve.
  Preserve the exact external release directory with the lock. On a new
  machine restore it to `CACHE/<backend>/<digest>` and use `materialize`
  with that cache. A URN cannot retrieve lost bytes. There is no fallback
  from failed Git checks to a snapshot.

The materialized files are the runtime, not the full repository. Tool binaries,
installed packages, study inputs and genomic references need separate version
and integrity checks. Capture the actual upstream tool versions, reference
metadata and R session. Do not infer installed versions from environment recipes.

## 2. For paired FASTQ only

Follow [the upstream handoff](bulk-handoff.md) for library protocol,
reference bundle, sample sheet, QC and v1 settings. Use the external
Upstream-Pipelines Bash runner with support for checking the locked OUTDIR.
Use the returned `root` as `UP` for the upstream launcher.

```bash
python3 scripts/backend_lock.py freeze --backend upstream-pipelines \
  --root "$UPSTREAM_PIPELINES_ROOT" --cache-root "$CACHE" \
  --output "$W/upstream.lock.json" --json
# Use the returned release root for UP.
python3 scripts/run_upstream.py --root "$UP" --lock "$W/upstream.lock.json" \
  --config "$W/upstream.env" --outdir "$P/upstream"
```

The launcher verifies the lock and config before check-only, before processing
and after processing. Use a new OUTDIR with overwrite off. Inspect QC warnings
before proceeding. Keep the detached `provenance/locked_upstream.json` beside
the complete handoff. Binding the two upstream evidence inputs below is required
to report a locked upstream. Existing v1 handoffs remain usable without that claim.

## 3. Pair a spec with the project config

The example `$W/spec.json` uses external TSV files, human paired samples, and
two study arms. Paths in the spec are relative to the spec, while paths in
the R config are relative to the new native run directory. Record independent
subjects as `patient_id` with one corresponding `pair_id` each. Align `sample`
to raw count column names. Check quantifier, species, annotation release,
row key, preprocessing history and biological units even with an integer matrix.

```json
{
  "question": "Does the paired T versus C change differ between arms A and B?",
  "claim_class": "exploratory",
  "backend": "rnaseq-templates",
  "task": "deg",
  "input_scale": "raw-counts",
  "experimental_unit": "patient",
  "inputs": {
    "config": "config.R",
    "counts": "../../data/raw/counts.tsv",
    "metadata": "../../data/raw/samples.tsv",
    "features": "../../data/raw/features.tsv"
  },
  "design": {
    "formula": "~ pair_id + condition * arm",
    "pairing": true, "interaction": true, "modifier": "arm", "interaction_lrt": true,
    "contrasts": {"delta": ["T","C"], "at_A": ["T","C"]},
    "weights": {"delta": {"A":1,"B":-1}, "at_A": {"A":1}}
  },
  "workflow": {
    "entry_interface": "general-shared-stages", "require_native_bundle": true,
    "species": "human", "feature_id_type": "ensembl", "display_label": "symbol",
    "comparison_names": ["delta","at_A"], "threshold_names": ["standard"],
    "requested_modules": ["qc","deg","report"]
  }
}
```

```r
# $W/config.R
INPUT_FILE <- "../../../data/raw/counts.tsv"
SAMPLE_METADATA_FILE <- "../../../data/raw/samples.tsv"
FEATURE_ANNOTATION_FILE <- "../../../data/raw/features.tsv"
FEATURE_ID_COL <- "feature_id"
FEATURE_ID_TYPE <- "ensembl"
FEATURE_SYMBOL_COL <- "gene_symbol"
BIOTYPE_COL <- NULL
SPECIES <- "human"
GROUP_LEVELS <- c("C","T")
COMPARISONS <- list(c("delta","T","C"), c("at_A","T","C"))
DESIGN_FORMULA <- ~ pair_id + condition * arm
INTERACTION_FACTOR <- "arm"
INTERACTION_CONTRASTS <- list(delta=c(A=1,B=-1), at_A=c(A=1))
RUN_INTERACTION_LRT <- TRUE
RUN_ORA <- RUN_GSEA <- RUN_GSVA <- RUN_TF_ANALYSIS <- RUN_TME <- FALSE
KEY_GENES <- character()
GENERATE_HTML_REPORT <- TRUE
THRESHOLD_GRID <- subset(THRESHOLD_GRID, name=="standard")
```

For a standalone matrix without external annotation omit both `features` and
`FEATURE_ANNOTATION_FILE`. Set the actual key and label columns. Where symbols
are unavailable use `display_label="feature-id"` and omit `FEATURE_SYMBOL_COL`.
Keep any batch or other covariates explicit in the formula. For unpaired
additive analysis use `~ condition`, a named comparison with its direction,
remove the pairing/interaction fields and set the actual independent unit.

For a locked v1 handoff replace the spec's entire `inputs` object with

```json
{
  "config": "config.R",
  "handoff": "../../upstream/handoff/manifest.json",
  "upstream_lock": "upstream.lock.json",
  "upstream_receipt": "../../upstream/provenance/locked_upstream.json"
}
```

Replace the first seven R input assignments with
`HANDOFF_FILE <- "../../../upstream/handoff/manifest.json"`. Keep the explicit
species and reviewed design. Adjust the workflow to the bundle's declared IDs.

Use one categorical modifier. A single +1 estimates a within-arm effect.
A +1/−1 pair tests the difference of changes, here (T−C) in A minus (T−C)
in B. Require replication in all cells, residual degrees of freedom, and
complete paired sampling with a fixed arm within subject. Subject effects absorb
the arm intercept. Inspect the recorded design matrices and weights. The LRT
jointly tests the interaction columns. Use separate signed Wald effects for
direction. Mixed models, continuous interactions and multiple interactions
remain unsupported. Disable GSVA, single-gene tests, TF, TME and reversal for
this design. Use only reviewed, frozen collections for automated enrichment,
declaring the same collection names in the workflow and external files in inputs.

## 4. Verify evidence and run

Use [revision-specific review and binding](analysis-spec.md) on the actual
`GENERAL` release for the `rnaseq.deg` gate. Set `CAPS` to that bound catalog.
Verify review scope covers the requested behavior. A template, a successful
route or a disposable fixture's review is insufficient for a study.

```bash
python3 scripts/backend_lock.py verify --lock "$W/backend.lock.json" --root "$GENERAL"
python3 scripts/preflight.py check --mode execute --backend-root "$GENERAL" \
  --backend-lock "$W/backend.lock.json" --capabilities "$CAPS" --spec "$W/spec.json"
python3 scripts/run_general.py --project "$P" --spec "$W/spec.json" \
  --readiness "$W/spec.readiness.json" --run-id bulk-rnaseq__paired01
python3 scripts/run_general.py --verify-delivery "$P/results/bulk-rnaseq__paired01"
```

The launcher recomputes execute readiness, checks the config against the spec,
audits native files and compares hashes again before local publication. With
unchanged readiness and a saved native inventory, append `--delivery-only`
to the same run command to recover an absent export without model fitting.
Never reuse an existing delivery directory. Earlier failures retain diagnostics
under `provenance/bulk-rnaseq/<run-id>`. Start a fresh analysis for changed inputs.

Keep the original run under `analysis/runs/<run-id>`, including its HTML report
when requested. The staged portable export has its own `README.html`, manifest,
audit receipt, project-relative registration and SHA-256 inventory. Verification
after relocation checks the inventory within the export. Resolving the complete
registration also requires the original project. Inspect paths and sample IDs
before sharing. The command performs no external transfer, adoption into a
curated registry or scientific certification.
