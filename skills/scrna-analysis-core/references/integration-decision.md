# Batch Integration Decision Guide

Method definitions checked against the linked official APIs on 2026-11-11.

## Decide from the intended analysis

Inspect batch, donor, condition, platform, and cell-type composition. Compare
an unintegrated baseline with candidate representations within populations
shared across batches. PCA and UMAP locate differences, while design metadata
and marker evidence help interpret them. A mixing score alone cannot establish
a technical artifact.

Integration can support joint annotation, neighborhoods, and mapping. For
condition effects, retain the sample-level design and an appropriate expression
assay. A corrected embedding supplies no automatic replacement for counts or
independent replication.

Full condition/batch confounding prevents separate identification of their
effects without additional information or assumptions. Mark that comparison as
unidentifiable. Other descriptive or identifiable questions may proceed.
Preserve biologically distinct states when their separation is relevant.

## Compare candidates

| Candidate | Capability | Decision-relevant checks |
|---|---|---|
| Unintegrated baseline | Preserves measured variation | Need for correction in the requested consumer |
| Harmony | Corrected low-dimensional representation | State preservation and neighborhood sensitivity |
| scVI | Model-based latent representation with batch covariates | Assay, design overlap, fit, seeds, and compute |
| scANVI | Label-informed mapping/integration | Label reliability, unseen states, and uncertainty |
| BBKNN | Batch-aware neighborhood graph | Compatibility of downstream graph consumers |

Covariates and semi-supervised labels require validation against the design.
Integration for visualization does not certify velocity input processing.

## Define metric scale and direction

Record package/version, labels, graph/embedding, neighbors, and scaling.
Compare matched populations using the same computation.

| Metric | Interpretation |
|---|---|
| Raw iLISI | Effective number of batches. Near 1 indicates one batch, larger values indicate more mixing. Attainable mixing depends on composition and overlap. |
| Scaled iLISI | `scib_metrics.ilisi_knn(..., scale=True)` returns [0, 1], with higher values representing better batch mixing. |
| Raw cLISI | Effective number of biological labels. Near 1 represents local label preservation, larger values indicate label mixing. |
| Scaled cLISI | `scib_metrics.clisi_knn(..., scale=True)` reverses/rescales into [0, 1], with higher values representing better preservation. |
| Batch silhouette / kBET | State the implementation and transformation. Interpret within shared labels and the available batch composition. |

High mixing can accompany loss of biology. Review rare/condition-specific
populations, markers, annotation uncertainty, and plausible representations.
Retain both technical-removal and biological-conservation results. A universal
kBET cutoff or loss of significant DEGs cannot establish correction quality.

## Use the installed API

`scib-metrics` uses the `scib_metrics` namespace and a `NeighborsResults`
object for LISI. Resolve the installed version's neighbor utilities first.

```python
import scib_metrics

# neighbors is an existing NeighborsResults for the reviewed representation.
ilisi = scib_metrics.ilisi_knn(neighbors, batch_labels, scale=True)
clisi = scib_metrics.clisi_knn(neighbors, cell_type_labels, scale=True)
```

The separate `scib.metrics.ilisi_graph` API accepts AnnData and requires
`batch_key` and `type_`, with `use_rep` relevant for embedding input.
Check its version-specific signature. Degenerate labels, absent overlap, and
unsupported inputs require an explicit unavailable result.

Use existing WorkflowReview parameter fields for the decision, candidates,
diagnostics, rationale, sensitivity, and affected downstream rerun scope.

## Sources

- [scib-metrics iLISI](https://scib-metrics.readthedocs.io/en/latest/generated/scib_metrics.ilisi_knn.html)
- [scib-metrics cLISI](https://scib-metrics.readthedocs.io/en/stable/generated/scib_metrics.clisi_knn.html)
- [scib ilisi_graph API](https://scib.readthedocs.io/en/v1.1.6/api/scib.metrics.ilisi_graph.html)
- [Luecken et al., integration benchmark](https://www.nature.com/articles/s41592-021-01336-8)
