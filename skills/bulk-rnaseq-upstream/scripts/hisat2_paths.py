#!/usr/bin/env python3
"""Run HISAT2 with temporary relative names for paths its launcher cannot quote."""
import argparse
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-p", type=int, required=True)
    parser.add_argument("--rna-strandness", choices=("FR", "RF"))
    parser.add_argument("-x", type=Path, required=True)
    parser.add_argument("-1", dest="left", type=Path, required=True)
    parser.add_argument("-2", dest="right", type=Path, required=True)
    parser.add_argument("--new-summary", action="store_true", required=True)
    parser.add_argument("--summary-file", type=Path, required=True)
    args = parser.parse_args()
    # Some HISAT2 wrappers rejoin argv into a command string. Restrict only
    # the child process to short names, keeping original paths in provenance.
    with tempfile.TemporaryDirectory(prefix="hisat2-paths-") as temp:
        root = Path(temp)
        cmd = ["hisat2", "-p", str(args.p), "-x", "index"]
        if args.rna_strandness:
            cmd.extend(["--rna-strandness", args.rna_strandness])
        for suffix in ("ht2", "ht2l"):
            for part in range(1, 9):
                shard = Path(f"{args.x}.{part}.{suffix}")
                if shard.is_file():
                    (root / f"index.{part}.{suffix}").symlink_to(shard.absolute())
        for flag, path in (("-1", args.left), ("-2", args.right)):
            extension = path.suffix.lower()
            name = "read" + flag + ".fastq" + (extension if extension in (".gz", ".bz2") else "")
            (root / name).symlink_to(path.absolute())
            cmd.extend([flag, name])
        (root / "summary.txt").symlink_to(args.summary_file.absolute())
        cmd.extend(["--new-summary", "--summary-file", "summary.txt"])
        return subprocess.run(cmd, cwd=root).returncode


if __name__ == "__main__":
    raise SystemExit(main())
