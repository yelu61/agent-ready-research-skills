# Tumor multi-omics resource registry

The registry contains 91 entries: six implemented count adapters, 37 resources
transcribed or consolidated from user-supplied screenshots, and 48 additional
candidates suggested for complementary coverage. The latter two groups are
`verification_status: unverified`; their names and classifications are working
catalog metadata, not claims that an official site, publication, endpoint or
current maintenance status has been checked.

## Coverage

- Tumor and general single-cell atlases, including TISCH/TISCH2, CancerSCEM,
  3CA, HTAN, CELLxGENE, HCA and Single Cell Expression Atlas.
- Single-cell perturbation resources: PerturBase, scPerturb and Perturbseq.db.
- Cancer proteomics and general proteomics, including CPTAC, TCPA, PDC,
  ProteomeXchange, MassIVE, Panorama Public, PeptideAtlas and ProteomicsDB.
- Cancer multi-omics and genomics portals, including cBioPortal, UCSC Xena,
  ICGC/ARGO, Project GENIE, DepMap and CCLE.
- Spatial and tissue atlases, functional genomics, immune-repertoire resources,
  controlled human archives, metabolomics and microbiome resources.

HUPO/HPP is classified as a consortium, not a database. CellMarker 2.0 is a
knowledgebase; TIMER2.0, TIDE and similar entries are analysis portals. These
labels affect what can be counted and how a result may be interpreted.

## Registry fields

In addition to the base metadata, entries may carry:

- `category`: scientific/operational grouping;
- `resource_kind`: `archive`, `atlas`, `knowledgebase`, `analysis_portal`,
  `project`, `consortium` or `data_portal`;
- `scope`: bounded description of the resource's role;
- `aliases`: alternative names, including versions consolidated into one record;
- `upstream_resources`: known non-exhaustive source or hosting relationships;
- `source_basis`: `user_screenshot`, `assistant_recommendation` or
  `official_public_endpoint`;
- `verification_status`: `unverified` or `adapter_implemented`;
- `publication_hint`: an unverified year/journal label from a screenshot.

`adapter_implemented` means only that a parser and endpoint are bundled. It does
not mean a live request has passed. No `last_verified` date is assigned until
someone actually checks the corresponding official evidence.

## Deduplication and identity

The following relationships must remain visible in reports and analysis:

- ProteomeXchange is an umbrella for member repositories including PRIDE and
  MassIVE; do not add their totals as independent datasets.
- cBioPortal and UCSC Xena can host derived versions of GDC/TCGA cohorts; a
  hosted analysis copy is not a new primary cohort.
- SRA, ENA and DDBJ participate in INSDC exchange; mirrored records are not
  independent evidence of global dataset growth.
- CPTAC is a research program, while PDC is a hosting archive and TCPA is a
  distinct proteome analysis portal.
- DepMap and CCLE are closely connected but are not aliases.
- CELLxGENE Discover and CELLxGENE Census are platform and access-layer roles,
  not two independent data archives.
- The Cancer Immunome Atlas (`tcia-immunome`) is distinct from The Cancer Imaging
  Archive, which shares the TCIA acronym.

The current relationship fields are navigation aids, not complete lineage.
Before quantitative deduplication, inspect record-level identifiers and actual
upstream accessions.

## Verification workflow

For each unverified entry, check the official site or publication before adding
a confirmed homepage, publication citation, access label, statistic or update
statement. Record the checked URL and date. Resolve ambiguous names such as
Pan-B, Neutrophil Portal and ICB-Portal rather than guessing an endpoint.

An entry with `statistics: null` is metadata-only. Selecting it in `collect`
returns a structured `collector_unavailable` error without making a network
request. Add a live adapter only after its endpoint, denominator and response
format are known and covered by a deterministic fixture. Until then, manually
reported values need their own source and verification date.
