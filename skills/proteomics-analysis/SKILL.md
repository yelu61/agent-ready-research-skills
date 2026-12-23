---
name: proteomics-analysis
description: "Analyze quantitative bulk proteomics matrices from DIA-NN, MaxQuant or vendor intensity tables. Use for 蛋白质谱定量、蛋白组质控、差异蛋白、蛋白富集、EV 蛋白及定位注释 and cross-omics handoff. Skip raw spectra search, RNA counts, single-cell proteomics, PTM site models and clinical interpretation."
---

# Proteomics Analysis

Review the scientific question, sample sheet and quantification columns before choosing a model. Run the external Proteomics-Templates General backend when requested. A request for advice or file inspection alone does not require a fit.

## Scope and entry

- Accept protein-group level DIA-NN matrices, MaxQuant proteinGroups, or continuous abundance tables. Use the same General workflow for plasma, tissue and EV data. Attach subcellular location and supplied marker memberships as optional annotations.
- For raw spectra, peptide-level summaries, TMT bridge-channel designs, PTM localization models, AP-MS bait controls or longitudinal mixed effects, explain which upstream or specialist model is required. Never convert intensities to RNA counts.
- Read [General inputs](references/general.md) for supported formats, minimal configuration and safe commands. Read [runtime and sources](references/runtime-and-sources.md) when inspecting the installation, dependencies or version evidence. This package can audit a plan without the external backend.

## Decide before fitting

1. Identify species, quantification software, protein-group key, linear versus log2 scale, non-detection codes and vendor normalization. Keep stable accessions and full protein groups. Use explicit sample columns and a separate gene-symbol field. Do not substitute relative values, ratios or vendor p-values for intensities.
2. Resolve the independent unit, group and contrast direction. Require one sample per subject per arm for paired data. Check subject_id, technical replicates, covariates, confounding, identification FDR, decoys, contaminants, unique peptide support and sample exclusions. Preserve missing values. A presence-only signal has a different meaning from a fitted abundance effect.
3. In a new formal project use `workflows/proteomics/` for configuration and source, and one new `analysis/runs/proteomics__<label>/` for each actual run. Honor mapped and historical layouts. Keep original matrices, vendor exports and prior runs intact. Use a separate scratch root for validation of historical studies. Reuse saved results for reporting changes.
4. Inspect the preflight counts. Review sample-level QC and model eligibility in the result. Report tested versus supplied protein groups, BH family, effect filter, normalization sensitivity, dropped rows, pairing and uncertainty. Large global shifts or unequal detection need investigation before mechanistic interpretation. For enrichment use the tested, uniquely mapped universe with a declared local reference.
5. Run the integrity audit. Use `proteomics-handoff/v1` for cross-omics input only. Matching IDs or equal sample counts do not verify biological pairing. Record donor, specimen and timepoint evidence separately. No EV origin, purity, efficacy, causal or external-validation claim follows from a hit or shared pathway. Report disabled, inapplicable and failed steps distinctly.

Return the output path, comparison directions, key denominators, limitations and exact checks executed. Inspect local reports before delivery. Keep manifests containing paths, subject metadata or internal IDs private.

Before external sharing or manuscript assembly, apply Gate 1–3 checks: unbiased cross-library Leading-Edge clustering audit alongside paired normalization/dissection sensitivity views, visually inspected PDF/PPTX pages, transparent dual-track main-figure options when confounders exist, and Clean-ZIP hygiene (0 symlinks, 0 junk, 0 machine-path leaks, permissions `>= 0644`, closed-loop `SHA256SUMS.txt`). Optional pre-baked `.symbol.gmt` bundles may pass `resource_id` and `sha256` for provenance; reuse a sibling `Omics-Delivery` checkout when available without creating a hard dependency.
