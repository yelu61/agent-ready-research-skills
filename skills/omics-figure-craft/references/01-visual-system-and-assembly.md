# Layer 1 — Universal Visual System and Millimeter Assembly

These standards apply to multi-panel biomedical, single-cell, and multi-omics
manuscript figures regardless of plotting backend (Python or R). Copy the
*principles and contracts*, not fixed project-specific palettes.

## 1. Canvas Dimensions and Typography

Design at **final printed size** so font sizes, stroke weights, and point radii
never rely on downstream scaling.

| Target layout | Width (mm) | Typical height ceiling (mm) | Notes |
|---|---:|---:|---|
| Single column | 89 | 235–240 | Compact 1–2 panel displays |
| 1.5 column / wide strip | 120–136 | 120–200 | Intermediate composite panels |
| Double column (full page) | 183 | 235–240 | Standard multi-panel main figure |

### Font family and strict size ladder

Use one clean sans-serif stack across every panel of a manuscript:
`Arial`, `Helvetica`, `DejaVu Sans` / `sans-serif` fallback. Set text sizes
in points at the final millimeter canvas:

| Role | Size (pt) | Weight / style |
|---|---:|---|
| Panel tag (`a`, `b`, `c`…) | 8.0 | Bold, lowercase, top-left aligned |
| Panel title | 7.0–7.5 | Bold or semibold, short nominal phrase |
| Axis title / section header | 6.5–7.0 | Regular or medium |
| Tick labels, legend text, direct numeric annotations | 5.5–6.5 | Regular; **never below 5.5 pt** |
| Gene symbols | 5.5–6.5 | Italic where species convention expects it |
| Footer boundary / unit note | 5.5–6.0 | Muted ink, single concise line |

Hard rule: **treat 5.5 pt as the absolute print floor**. If text drops below
5.5 pt to fit, split or simplify the panel instead of shrinking labels.

## 2. Stroke Hierarchy and Layered Neutral Ink

Replace harsh pure black (`#000000`) with a restrained neutral ink scale so
dense multi-panel composites stay crisp and scannable:

| Token | Suggested hex | Role |
|---|---|---|
| `INK` | `#222931` | Titles, primary labels, key data outlines |
| `MUTED` | `#4F5A65` | Subtitles, footnotes, secondary counts |
| `LINE` | `#89939D` | Axis lines, ticks, paired dumbbell connectors |
| `RULE` | `#D9DEE3` | Section dividers, table horizontal rules |
| `GRID` | `#E9ECF0` | Subtle optional background guide lines |

Recommended final-size stroke widths:

- Axis spines and ticks: **0.35–0.8 pt** (keep left and bottom spines only;
  omit top and right spines).
- Subtle guide lines / section dividers: **0.3–0.4 pt**.
- Marker outlines and connectors: **0.4–0.9 pt**.
- Hatch strokes for sparse/unsupported bins: **0.35–0.45 pt**.

## 3. Semantic Color Principles

Treat color as a structured encoding contract, not decoration:

1. **Global identity lock**: bind every cell type, lineage, branch, or cohort
   to one unique hue (and, where space allows, a numbered circular badge `1..K`)
   reused identically across all main and supplementary figures.
2. **Orthogonal channel separation**:
   - Encode **identity / group** with hue.
   - Encode **condition / exposure** with marker fill or shape (standard
     convention: **open circle = control / baseline**, **filled circle =
     treatment / exposed**).
3. **Strict scale-type separation**:
   - **Non-negative continuous quantities** (mean expression, CPM, detection
     fraction, density): perceptually uniform **sequential** scale (avoid
     rainbow/jet colormaps and avoid red–green-only distinctions).
   - **Signed / centered quantities** (z-score, NES, log2 fold change, delta):
     **zero-centered diverging** scale (e.g., muted blue – off-white – muted
     red) with symmetric limits and explicit clipping labels (`<= −2`, `>= +2`).
4. **Dual-channel isolation in mixed matrices**: when one panel combines
   individual genes and aggregated module/pathway scores, isolate both *shape*
   and *color scale*:
   - Genes: **circle** (area = detection fraction; fill = sequential mean
     expression scale).
   - Modules / programs: **square** (fixed size; fill = diverging row z-score
     scale).
5. **Restrained highlight budget**: keep backgrounds white (black only for
   microscopy/fluorescence image plates) and reserve soft tint bands strictly
   to highlight sparse/low-count strata or key focal blocks.

## 4. Direct Labeling and Shared Legend Rules

- Use **numbered circular badges** (`1`, `2`, …) centered on embeddings and
  repeated on dot-plot rows/columns and composition x-axes to eliminate
  repeated long text labels and eye travel.
- Place **direct value labels** on thresholded shifts (e.g., `|Δ| >= 10 pp` on
  composition dumbbells) and key aligned endpoints rather than crowding every
  point.
- Collect identical legends into a **single shared legend bar** (usually along
  the bottom edge of the figure or bottom-right whitespace). Do not duplicate
  the same colorbar or exposure key across adjacent sub-panels.
- Always state units in the legend/axis title (`% of lineage`, `log1p CP10k`,
  `raw-UMI CPM`, `NES`, `percentage points`).

## 5. Millimeter-Exact Layout and同源 (Single-Source) Export

Drive composite placement from an explicit millimeter layout table
(`layout_mm.tsv`) instead of ad hoc manual dragging in presentation software:

```tsv
panel	x	y	width	height
a	0	0.45	183	51.55
b	0	53.3	102	46
c	104.8	53.3	78.2	46
d	0	101.05	183	63.65
e	0	167.13	80.5	60.9
f	83.6	167.13	99.4	60.9
```

From the same verified source tables, export both:

- Individual editable panels: `panels/FigureNa.{pdf,svg}` … `panels/FigureNf.{pdf,svg}`.
- Assembled composite page: `FigureN.{pdf,svg,png,tiff}`.

### Vector editability and determinism settings

**Python (matplotlib)**

```python
mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans", "sans-serif"],
    "axes.unicode_minus": True,
    "pdf.fonttype": 42,              # embed TrueType, never Type 3
    "ps.fonttype": 42,
    "svg.fonttype": "none",          # keep SVG <text> editable
    "svg.hashsalt": "fig-seed-v1",   # deterministic SVG IDs
    "hatch.linewidth": 0.42,
    "savefig.facecolor": "white",
})
```

**R (`svglite` / `cairo_pdf` / `ragg`)**

```r
svglite::svglite(paste0(stem, ".svg"), width = width_mm / 25.4, height = height_mm / 25.4)
# draw plot
dev.off()

grDevices::cairo_pdf(paste0(stem, ".pdf"), width = width_mm / 25.4, height = height_mm / 25.4, family = "Arial")
# draw plot
dev.off()

ragg::agg_tiff(paste0(stem, ".tiff"), width = width_mm / 25.4, height = height_mm / 25.4,
               units = "in", res = 600, compression = "lzw")
# draw plot
dev.off()
```

Keep one backend per figure pipeline (do not preview an R figure using Python
or vice versa). For large point clouds (> 20,000 points), either rasterize only
the scatter layer or use a dedicated vector check so file size stays manageable
while text and axes remain 100% vector.

### Semantic SVG groups

Wrap logical panel containers and dense point clouds in semantic SVG `<g id="...">`
groups (e.g., `id="Figure3_panel_a"`, `id="UMAP_points"`) so downstream editing
in vector illustration tools stays clean and script-auditable.

## 6. Pre-Save Canvas-Bounds Text Check

Block clipping before writing output files. In Python (matplotlib), draw once
and assert every visible `Text` artist stays inside `fig.bbox`:

```python
from matplotlib.text import Text

fig.canvas.draw()
renderer = fig.canvas.get_renderer()
bounds = fig.bbox
clipped = [
    t.get_text()
    for t in fig.findobj(Text)
    if t.get_visible() and t.get_text().strip()
    and not (
        bounds.contains(t.get_window_extent(renderer).x0, t.get_window_extent(renderer).y0)
        and bounds.contains(t.get_window_extent(renderer).x1, t.get_window_extent(renderer).y1)
    )
]
if clipped:
    raise ValueError(f"Text extends outside canvas bounds: {clipped}")
```

In R (`grid` / `ggplot2`), use explicit outer margins plus `coord_cartesian(clip = "off")`
only where controlled label overflow is inside reserved panel padding, and
verify rendered dimensions and label visibility with `scripts/verify_figure_exports.py`
plus direct visual inspection.

## 7. Raster Export Defaults

- **Print TIFF**: **600 dpi**, RGB, **LZW compression** (`compression="tiff_lzw"`
  in Pillow or `compression = "lzw"` in `ragg::agg_tiff`).
- **Review PNG**: **300–320 dpi**, white background, lossless.
- Always write new builds to a fresh versioned directory (see Layer 3) so
  previous accepted releases remain intact.
