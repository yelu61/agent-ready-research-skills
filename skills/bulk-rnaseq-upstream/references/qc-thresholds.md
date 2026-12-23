# QC Thresholds for Bulk RNA-seq Upstream

Last checked: 2026-12-21.

These are recommended starting thresholds. Adjust per assay type, organism, and sequencing protocol. Record any deviation and justification in the run configuration.

## Per-sample alignment QC (from MultiQC / HISAT2 summary)

| Metric | PASS | WARN | FAIL | Notes |
|---|---|---|---|---|
| Overall alignment rate | ≥ 70% | 50–70% | < 50% | Low rate suggests wrong reference, adapter contamination, or low-quality library |
| Uniquely mapped reads | ≥ 60% | 40–60% | < 40% | Multi-mappers excluded from featureCounts by default |
| rRNA-mapped reads | ≤ 30% | 30–50% | > 50% | High rRNA indicates failed rRNA depletion; poly-A selection usually < 5% |
| Duplication rate | Record only | — | — | Do not filter duplicates for RNA-seq unless protocol-specific (e.g. MARS-seq with UMIs) |
| Assigned fragments (paired featureCounts) | ≥ 50% | 30% to < 50% | < 30% | Assigned divided by the sum of the featureCounts status counts |
| Total assigned fragments | ≥ 1 M | 0.5–1 M | < 0.5 M | Per-sample starting point. Adjust for target gene complexity |

The v1 handoff status uses overall alignment and assignment only. The reader
also flags supplied rRNA estimates above 30%. Keep unmeasured rRNA as NA.
Review other metrics, including FastQC warnings, separately. Preserve the
denominator of each tool's summary when comparing runs.

## Strandedness consistency

Before counting, confirm strandedness is consistent across all samples in a batch. Mixing stranded and unstranded samples in a single featureCounts run produces systematically wrong counts.

- Run `infer_experiment.py` on strand-unaware pilot alignments spanning each batch. Check every library when practical.
- The Upstream-Pipelines paired-end pilot helper requires valid fractions and at least 50% informative reads. Divide the forward fraction by the sum of forward and reverse fractions.
- A forward share of 40%–60% suggests unstranded (`none/0`), ≥ 80% suggests forward (`FR/1`), and ≤ 20% suggests reverse (`RF/2`).
- Treat these as screening rules. Resolve intermediate, low-information or discordant calls against the protocol before counting. Keep the raw fractions, sample names and rationale in `STRANDEDNESS_EVIDENCE`.

## Sample-level outlier detection

After counting, run a PCA or hierarchical clustering on log-normalized counts (variance-stabilized). Flag samples that:
- Cluster apart from biological replicates without a known technical cause
- Show < 0.8 Pearson correlation with all other same-condition replicates
- Have median gene count < 50% of the batch median

Do not remove outliers automatically. Flag them and require the user to decide.

## Xenograft-specific thresholds

| Metric | Recommended | Notes |
|---|---|---|
| Human classification rate | Record per sample | Varies by tumor purity |
| Mouse classification rate | Record per sample | Background from stromal content |
| `both` + `ambiguous` reads | ≤ 15% | High ambiguity may indicate index-swap or reference mismatch |
| `neither` reads | ≤ 5% | High rate suggests reference gap; check for viral/plasmid sequences |

## Downstream handoff

Before handing the count matrix to `bulk-rnaseq-analysis`:
1. Confirm all samples in the count matrix appear in the sample metadata table.
2. Confirm gene identifiers match the annotation version used at alignment.
3. Confirm counts are non-negative integers (not normalized values).
4. Attach the MultiQC HTML report and the strandedness evidence file.

Do not proceed to differential analysis if any sample has FAIL status on alignment rate or assignment rate without explicit user authorization and justification.
