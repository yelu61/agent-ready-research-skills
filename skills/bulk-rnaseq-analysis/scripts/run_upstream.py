#!/usr/bin/env python3
"""Execute the separate paired-end upstream runner against an exact lock."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from backend_lock import BackendLockError, read_lock, verify_checkout, digest_file, UP
from bulk_handoff import key_values, validate


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("config","lock","root","outdir"):
        parser.add_argument("--"+name, type=Path, required=True)
    args=parser.parse_args()
    try:
        config=args.config.resolve(strict=True)
        lock=read_lock(args.lock)
        if lock["backend"]!="upstream-pipelines":
            raise ValueError("Expected an Upstream-Pipelines lock")
        config_hash=digest_file(config)
        lock_hash=digest_file(args.lock)
        output=args.outdir.resolve()
        if args.outdir.is_symlink() or (output.exists() and any(output.iterdir())):
            raise ValueError("Expected a fresh output directory")
        command=["bash",args.root/UP/"run_bulk_rnaseq_hisat2.sh",config]
        for flags in (["--check-only"],[]):
            verify_checkout(lock,args.root)
            if digest_file(config)!=config_hash or digest_file(args.lock)!=lock_hash:
                raise ValueError("Config or upstream lock changed")
            child=subprocess.run(command+flags,check=True,stdout=subprocess.PIPE if flags else None,
                                 env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1",
                                      "BULK_LOCKED_OUTDIR":str(output)})
            if flags:
                if b"Locked OUTDIR verified" not in child.stdout.splitlines():
                    raise ValueError("Upstream backend does not verify the locked OUTDIR")
                sys.stdout.buffer.write(child.stdout)
                sys.stdout.buffer.flush()
        verify_checkout(lock,args.root)
        manifest=output/"handoff/manifest.json"
        record=validate(manifest)
        if (digest_file(config)!=config_hash or digest_file(args.lock)!=lock_hash or
                key_values(manifest.parent/"run_manifest.tsv")["config_sha256"]!=config_hash):
            raise ValueError("Input drift or incorrect output directory")
        receipt={"schema":"locked-upstream/v1","revision":lock["revision"],"lock_sha256":lock_hash,
                 "manifest_sha256":record["manifest_sha256"],"config_sha256":config_hash,
                 "run_id":record["run_id"],"qc_warnings":record["qc_warnings"]}
        with (output/"provenance/locked_upstream.json").open("x") as handle:
            json.dump(receipt,handle,indent=2)
        print(json.dumps(receipt))
        return 0
    except (ValueError,KeyError,OSError,BackendLockError,subprocess.CalledProcessError) as exc:
        print(f"Upstream stopped: {exc}",file=sys.stderr)
        return 3


if __name__=="__main__":
    raise SystemExit(main())
