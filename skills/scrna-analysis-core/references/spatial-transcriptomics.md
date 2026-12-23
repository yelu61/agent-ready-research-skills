# Spatial Transcriptomics — Integration with scRNA-seq

Last checked: 2026-11-11.

This reference covers analysis decisions specific to spatial transcriptomics data (Visium, Xenium, MERFISH, Slide-seq) and their integration with single-cell reference atlases.

## Data types and their properties

| Technology | Resolution | Throughput | Key feature | Main limitation |
|---|---|---|---|---|
| 10x Visium (HD) | ~8 µm (HD), 55 µm (standard) | Whole tissue section | RNA-seq depth per spot | Spots contain multiple cells (standard); spatial deconvolution required |
| 10x Xenium | Single-cell | 100–500 genes | Subcellular resolution | Panel-limited; no transcriptome-wide |
| MERFISH | Single-cell | ~1000 genes | High multiplexing | Specialized hardware |
| Slide-seq V2 | ~10 µm | Gene-level | Near single-cell | Lower sensitivity per bead |

## Spot deconvolution (Visium standard)

Visium standard (55 µm) spots typically contain 2–20 cells. **Never treat spots as single cells.** Use deconvolution to estimate cell type composition per spot.

Methods:
- **RCTD** (`spacexr`): robust, accounts for platform effects, recommended as first choice
- **cell2location**: Bayesian, good for rare cell types, slower
- **Stereoscope**: generative model, good documentation
- **CARD**: fast, spatially aware, R-based

Requirements for deconvolution:
1. A matched or tissue-appropriate single-cell reference (same tissue type, ideally same species and developmental stage)
2. The reference must contain cell types expected in the spatial data
3. Record reference source, version, and cell type labels used

**Output**: proportion matrix (spots × cell types). This is a composition estimate, not a cell-level annotation.

## Spatial autocorrelation

Expression patterns in spatial data are not independent — nearby spots are correlated. This violates standard independence assumptions.

Before claiming a "spatially variable gene" or spatially enriched pathway:
- Test with **Moran's I** (R: `spdep::moran.test`; Python: `squidpy.gr.spatial_autocorr`)
- Moran's I ∈ (-1, 1); values > 0.2 indicate spatial clustering of expression
- Use spatial-aware tests (e.g., `SpatialDE`, `NNSVG`) for spatially variable gene identification
- Do not use standard Wilcoxon test to compare spatially defined regions — spots within a region are correlated

## Cell-cell communication in spatial context

Ligand-receptor analysis without spatial context (e.g., CellChat on scRNA-seq) infers putative interactions but cannot confirm spatial proximity. With spatial data:
- Filter interactions to pairs where sender and receiver cell types are spatially co-located (within neighborhood radius)
- Use `squidpy.gr.ligrec` or `Cellphonedb` with spatial neighbor graph
- Report the neighborhood radius used and justify it based on the biology (paracrine vs. juxtacrine)

## Integration of spatial + scRNA-seq

Common use case: label transfer from scRNA-seq atlas to spatial data to annotate spots with cell type identities.

Methods:
- **Seurat v5 `FindTransferAnchors`**: CCA-based; requires overlapping highly variable genes
- **scANVI / totalVI**: generative model; can handle different feature sets
- **Tangram**: deep learning, spot-to-cell mapping; needs GPU

Validation of label transfer:
1. Known spatial markers should be enriched in spots labeled with the expected cell type
2. Check that anatomically expected cell types are in the correct tissue regions
3. Report the number of spots with high-confidence vs. ambiguous transfer scores

## Minimum required metadata for spatial data

| Field | Required | Notes |
|---|---|---|
| Tissue section ID | Yes | Each section is an independent spatial replicate |
| Donor/sample ID | Yes | Multiple sections from same donor are NOT independent |
| Capture area / batch | Yes | Visium capture area is a technical batch |
| Tissue coordinates (obs.obsm["spatial"]) | Yes | Required for neighbor graph construction |
| Resolution / technology | Yes | Determines whether deconvolution is needed |

**Spatial replication**: each tissue section is one biological observation, not each spot. For donor-level inference, treat sections as the unit of analysis (or use nested mixed-effects models).

## Scope note

This reference addresses analysis decisions for Visium/Xenium-class data commonly integrated with scRNA-seq. It does not cover raw FASTQ processing for spatial data (Space Ranger, Baysor) or specialized optical clearing / 3D reconstruction workflows.
