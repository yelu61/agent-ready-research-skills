# Runtime and sources

Original local instructions and Python helper. The standalone package includes its own MIT license. There are no data files, project references or sibling-skill imports.

Python 3.9+ standard library handles discovery and auditing. Executing General requires Rscript, a trusted external Proteomics-Templates checkout with a proteomics-backend/v1 descriptor, limma, statmod, jsonlite and digest. readxl handles Excel and enrichit enables ranked enrichment. The host provides matrices, metadata and any approved local gene sets. No network call or automatic software installation is needed for preflight.

Optional complete-case sample scores use GSVA and BiocParallel in serial mode.

The executable contracts are verified against the external General v1 entry points and its recorded backend file hashes. The implementation uses the installed limma lmFit and eBayes functions and enrichit gsea for multilevel preranked enrichment. Track actual package versions in sessionInfo.txt. Review assay-specific identification and normalization methods in the source reports. The helper cannot certify biological replicate identity or correct upstream database search settings.
