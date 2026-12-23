# Chinese and Regional Omics Data Resources

Last checked: 2026-11-11.

This reference covers major Chinese and regional genomics/omics data repositories
that complement the six globally-focused live adapters (GEO, SRA, BioStudies,
GDC, PRIDE, MetaboLights). These resources are relevant to researchers accessing
data from Chinese clinical cohorts, national precision medicine programs, or
China-based biobanks.

> [!NOTE]
> None of the resources below currently have implemented live count adapters.
> All entries are `verification_status: unverified` until officially checked.
> Use `lookup` mode to retrieve curated registry metadata; do not select them
> in `collect` mode (returns `collector_unavailable`).

## National Genomics Data Center (NGDC) / CNGB

| Resource | ID (registry) | Description | Access |
|---|---|---|---|
| **NGDC** (国家基因组科学数据中心) | `ngdc` | The primary Chinese national repository for omics data; equivalent role to NCBI/EMBL-EBI | Mixed (public + controlled) |
| **CNGB** (中国国家基因库) | `cngb` | China National GeneBank; large-scale sequencing data, genomics, population data | Mixed |
| **GSA** (Genome Sequence Archive) | `gsa` | Sequence data archive within NGDC; equivalent to SRA | Mixed |
| **NODE** (National Omics Data Encyclopaedia) | `node` | Multi-omics data sharing platform within NGDC | Mixed |
| **OMIX** | `omix` | Omics data submission system at NGDC | Mixed |

**Access notes**: Controlled-access data in NGDC/GSA requires application via the Chinese Genomics and Bioinformatics (CGB) system. NGDC has reciprocal data sharing with INSDC (NCBI/EMBL-EBI/DDBJ) for some datasets.

## Cancer-Specific Chinese Resources

| Resource | Description | URL (unverified) |
|---|---|---|
| **CCGA** (Cancer Genome Atlas of China) | Chinese cancer multi-omics cohorts including BRCA, GC, LC | Hosted via NGDC |
| **ChiCTR** | Chinese Clinical Trial Registry; not a data archive but a trial registry relevant for cohort identification | chictr.org.cn |
| **Chinese Glioma Genome Atlas (CGGA)** | Glioma multi-omics cohort data from Chinese hospitals | cgga.org.cn |
| **FUSCC** (Fudan University Shanghai Cancer Center) | Dataset releases from major Shanghai cancer center | Via NGDC/NODE |

## Key Differences from Western Resources

| Aspect | NCBI/EBI | NGDC/CNGB |
|---|---|---|
| Controlled access process | dbGaP / EGA application | CGB system; may require institutional agreement |
| Data sovereignty | US/EU based | China; data may not be transferable outside China under regulations |
| Metadata language | English | Often Chinese; may require translation for query construction |
| INSDC membership | Yes (NCBI, EBI) | Observer/partial for some data types |

**Data sovereignty note**: Some datasets deposited in Chinese repositories may be
subject to China's Data Security Law (DSL) and Personal Information Protection
Law (PIPL). Do not assume that "public" access in NGDC means unrestricted
international transfer. Check the specific dataset's access conditions and
consult institutional compliance guidance before accessing controlled data.

## Integrating Chinese Resources in Discovery Workflow

When the research question involves:
- Chinese patient cohorts (BRCA, GC, HCC, NPC, LC from Chinese hospitals)
- Population genomics of East Asian populations
- Collaborations with Chinese institutions

Add NGDC/GSA to the resource selection in Step 2 of the discovery workflow
([dataset-discovery.md](dataset-discovery.md)) alongside GEO/SRA.

Adjust search queries for Chinese resource interfaces:
- GSA search may require Chinese disease terminology or ICD codes
- Accession format: `CRA` for GSA runs, `PRJCA` for BioProjects in NGDC

## Verification requirements before use

Before citing a count or dataset count from any of these resources in a report:
1. Access the official resource website and verify it is active
2. Record the URL, access date, and the specific count endpoint used
3. Add the resource to `assets/resource-registry.json` with an appropriate parser
4. Create a deterministic test fixture before enabling live collection
5. Set `verification_status: adapter_implemented` only after all above steps

Do not add these resources to `--resources` in `collect` commands until their
adapters are implemented and tested.
