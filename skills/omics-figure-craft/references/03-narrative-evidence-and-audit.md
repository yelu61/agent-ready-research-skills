# Layer 3 — Scientific Narrative, Evidence Grading, and Audit Discipline

Visual polish cannot rescue a fragile claim. Apply this layer *before* choosing
final panel sizes and *again* before delivering exported files.

## 1. One Figure, One Question

Write a one-sentence **figure contract** before arranging panels:

```text
Core question:        <one answerable question or supported comparison>
Experimental unit:    <donor / animal / independent culture / library count>
Evidence progression: <system → primary difference → state/mechanism → boundary>
Demoted to supplement:<fragile, redundant, or method-diagnostic panels>
Unresolved boundary:  <what this figure explicitly does NOT establish>
```

Keep panel progression narrative-driven:

1. Establish the biological system and identity criteria (e.g., C1).
2. Show the main condition- or stage-associated difference (e.g., C2).
3. Dissect state-specific responses, mechanisms, or regulation (e.g., C3, C4, C7).
4. Contextualize with continuity or multi-cohort evidence (e.g., C5, C6).
5. Place robustness checks, sparse strata, and competing directions in plain
   sight rather than hiding them in text.

### Hypothesis-revision rule

When observed data contradict an initial simplified hypothesis (for example,
an expected monotonic baseline trend fails to appear, or a single gene diverges
from its broader module):

- **Revise the figure hypothesis and title** to match the actual data—do not
  force the old story onto mixed evidence.
- **Reallocate canvas weight**: demote unstable or secondary analyses (e.g.,
  noisy multi-gene curves or multi-cohort overviews that dilute the main line)
  to Supplementary / Extended Data figures, and elevate the most robust,
  discriminating evidence.
- **Preserve falsifying and null results**: explicitly report what the data
  rule out; narrowing a hypothesis is a stronger scientific contribution than
  defending an unsupported linear claim.

## 2. Four-Tier Evidence Grading

Assign every figure claim one explicit evidence state and keep titles,
annotations, and legends inside that boundary:

| Evidence state | Criteria | Permitted wording |
|---|---|---|
| `confirmed` | Independent biological replicates plus orthogonal or perturbational validation | Causal / mechanistic wording proportional to perturbation design |
| `supported` | Multiple donors/samples and consistent across methods, sensitivities, or cohorts | Associative / reproducible difference ("is higher", "tracks with", "replicates across") |
| `exploratory` | Single library per condition, descriptive comparison, pseudotime, inferred regulon, or cell–cell interaction | Descriptive / hypothesis-generating ("exhibits", "is associated with", "nominates") |
| `superseded` | Replaced by a corrected dataset, tighter scope, or improved analysis | Retain only as historical audit trail; never cite as an active main claim |

## 3. Experimental-Unit and Wording Guardrails

Audit every figure title, axis label, callout, and caption against these rules:

| Situation | Avoid | Use instead |
|---|---|---|
| One sequencing library per condition (`n = 1` / unknown pooling) | Animal-level `P` values, significance stars (`*`/`**`), "significantly increased" | Descriptive `Δ`, exact `n` cells, footer note (e.g., `One library per condition`), gene-set FDR labeled explicitly as *gene-set-null* |
| Relative cell proportions without absolute counts/histology | `depletion`, `loss`, `recruitment`, `expansion` | `reduced/increased relative abundance`, `representation`, `redistribution of states` |
| RNA expression or module scores alone | `higher protein`, `active enzyme`, `stronger uptake`, `functional maturity`, `vascular injury` | `higher transcript level`, `pathway/program score`, `transcriptional context` (flag protein/function as pending validation) |
| Pseudotime / trajectory ordering | `differentiates into`, `developmental progression`, `immature → mature proof` | `transcriptional continuum`, `ordering along pseudotime`, `root prior` |
| Inferred regulon / ligand–receptor communication | `drives`, `directly binds`, `signals to cause injury` | `inferred regulon activity`, `candidate TF`, `predicted ligand–receptor pair` |
| Non-significant small-`n` comparison | `no difference`, `equivalent`, `plateau` | `not detected as statistically different under current sample size/power` |

## 4. Legend, Source-Data, and Version Traceability

Maintain end-to-end consistency across **Artwork ↔ Legend ↔ Body Text ↔
Editable Tables ↔ Frozen Source Data**:

1. **Numeric reconciliation**: every number quoted on a panel, in a caption, in
   a results summary, or inside an accompanying table must match its source TSV
   under the stated rounding rule and denominator.
2. **Self-contained legends**: specify `n` and experimental unit, exact group
   abbreviations, denominator definition, error/interval type, statistical test
   and multiple-testing scope, color/shape mappings, and missing/sparse markers
   (e.g., hatched bins, `×` rank discordance, unbridged gaps).
3. **Version and provenance lock**:
   - Record upstream object/model version, script path, random seed (if any),
     and input source-table SHA-256 hashes in a compact JSON receipt.
   - Write revised figures to a **fresh versioned output directory** (never
     silently overwrite an accepted release); keep a `before/` snapshot or
     archive pointer when replacing a figure in a manuscript deck.
4. **Slide/manuscript assembly hygiene**: avoid embedding cropped rasters when
   an editable PDF/SVG fits; track exact source paths, hashes, and crop boxes
   in a build manifest so every slide or submission plate is reproducible.

## 5. Four-Layer Post-Export Audit Checklist

Run all four layers before marking a figure ready for submission or review:

1. **Entry data invariants**: assert expected total rows/cells, unique IDs,
   finite numeric values, valid category sets, composition sums equal to 100%,
   and exact crosswalk joins before drawing. Record input SHA-256 hashes.
2. **Pre-save visual bounds**: check every visible text artist stays inside
   the figure canvas bounding box so axis labels, delta annotations, and
   footnotes cannot clip silently.
3. **Post-export vector & text verification** (run `scripts/verify_figure_exports.py`):
   - PDF: single page, exact millimeter dimensions (within `0.2 mm`), embedded
     fonts, zero `Type 3` fonts (via `pdffonts` when installed).
   - SVG: valid XML, matching `viewBox` dimensions, editable `<text>` nodes,
     font sizes inside target bounds (floor `5.5 pt`), key required labels
     present, and no unintended embedded raster `<image>` elements.
4. **Raster & visual inspection**:
   - Confirm preview PNG (`300–320 dpi`) and print TIFF (`600 dpi`, LZW) pixel
     dimensions and DPI metadata.
   - Inspect the final rendered PDF/PNG visually at 100% print scale for
     label collisions, uneven alignment, unreadable faint strokes, legend
     clarity, and colorblind/grayscale distinguishability.

Automated checks verify structural integrity and formatting—they never certify
scientific validity or statistical identifiability.
