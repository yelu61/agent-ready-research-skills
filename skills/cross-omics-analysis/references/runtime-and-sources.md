# Runtime and provenance

This is an original offline adapter to CrossOmics-Templates. Its contracts were checked against RNAseq-Templates General native CSV tables and Proteomics-Templates General proteomics-handoff/v1. It contains no research inputs. The installed package can review a study plan without the separate backend. Each external folder must be trusted before executing code.

Run from this skill directory, substituting absolute study paths where appropriate.

```sh
python3 scripts/cross_omics.py discover
python3 scripts/cross_omics.py check /study/config.json
python3 scripts/cross_omics.py run /study/config.json /study/new_run
python3 scripts/cross_omics.py audit /study/new_run
```

Discovery uses CROSSOMICS_TEMPLATES or --backend PATH and conventional Shared-Resources locations. The helper uses the Python standard library. The selected backend interpreter needs Python 3.11+, pandas, NumPy and Matplotlib. Use CROSSOMICS_PYTHON to override it. There is no network or package installation step.

Check manifest.json and parents.tsv. File digests identify frozen content relative to trusted evidence. An import fingerprint cannot verify earlier custody. A passing local audit checks technical integrity only. Keep pair evidence, sample IDs and internal paths private.
