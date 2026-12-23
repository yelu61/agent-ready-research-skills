# Resource definitions

The bundled registry is the source of truth for supported resource IDs, public
metadata endpoints and count denominators. Registry metadata is curated static
context, not a live availability measurement.

| ID | Resource | Collected unit | What the metric means |
| --- | --- | --- | --- |
| `geo` | NCBI GEO | `series` | GEO Series matching `gse[ETYP]` in Entrez `gds` |
| `sra` | NCBI SRA | `records` | Records matching `all[filter]` in Entrez `sra` |
| `biostudies` | EMBL-EBI BioStudies | `submissions` | Total anonymous, unfiltered search hits |
| `gdc` | NCI GDC | `projects` | Project pagination total from the GDC API |
| `pride` | PRIDE Archive | `projects` | Project pagination total from the PRIDE API |
| `metabolights` | MetaboLights | `studies` | Number of identifiers in the studies response |

The exact URL, parser, definition, modalities and access reference are stored in
`assets/resource-registry.json`. Use those values in reports rather than
paraphrasing a count into a different unit. For the expanded 91-entry cancer,
single-cell, perturbation, proteomics and related catalog, read
[Tumor multi-omics registry](tumor-multiomics-registry.md). Only the six entries
above have automatic count adapters; the remaining entries have
`statistics: null` and retain an explicit unverified status.

## Interpretation rules

1. A count describes only its recorded query and denominator. GEO Series are not
   samples; SRA records are not necessarily biological samples; repository
   projects are not necessarily unique experiments.
2. Repositories overlap and have different inclusion rules. Never add their
   counts to claim a total number of worldwide public omics datasets.
3. `access` describes the general resource access model. `status` describes only
   the current metadata collection. Neither alone establishes file-level access.
4. A successful response establishes that this request returned a parseable
   value. It does not certify completeness, scientific quality or downstream
   download availability.
5. An error means the current value was not obtained. Retry only when useful;
   preserve the failure and avoid repeated attempts that cannot change the
   result.

## Extending or changing a resource

Add a registry entry with a unique ID, resource kind, category, scope and source
provenance. Use `statistics: null` for a metadata-only entry. To enable automatic
collection, additionally supply an HTTPS endpoint, explicit unit, durable
definition and one supported parser:

- `json_path:a.b.c` reads a nested nonnegative integer;
- `json_length:a.b` counts a nested JSON list.

Add a deterministic response fixture to the repository tests. If an endpoint,
unit or definition changes, treat old and new snapshots as incompatible unless
a separately justified conversion exists. Do not silently rewrite old snapshots
to make them comparable.

For response formats that need aggregation, pagination or authentication, add a
small explicit adapter rather than forcing the data into a misleading generic
metric. Keep credentials out of the registry, snapshots, URLs and reports.
