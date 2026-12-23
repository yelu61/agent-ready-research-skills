#!/usr/bin/env python3
"""Execute a verified General run, audit it, and publish one local delivery."""
from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backend_lock
from analysis_contract import read_json, sha256_file
from audit_native_run import audit_native_run
from build_run_registration import build_rnaseq, local_file, read_rows
from preflight import DEFAULT_CAPS, make_record


def dump(path, data):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(data,handle,sort_keys=True,indent=2,allow_nan=False)
        handle.write("\n")


def inventory(root, skip=()):
    files = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError("Linked or special file in run or delivery")
        name = path.relative_to(root).as_posix()
        if path.is_file() and name not in skip:
            files[name] = sha256_file(path)
    return files


def verify_delivery(root):
    index = root / "SHA256.json"
    if root.is_symlink() or index.is_symlink():
        raise ValueError("Linked delivery root or inventory")
    expected = read_json(index)
    actual = inventory(root, {"SHA256.json"})
    if not {"MANIFEST.tsv","README.html","registration.json","audit.json"} <= actual.keys() or actual != expected:
        raise ValueError("Delivery checksum or membership mismatch")
    return {"status":"verified", "files":len(actual)}


def current(spec_path, readiness):
    saved = read_json(readiness)
    if saved.get("mode") != "execute" or saved.get("verdict",{}).get("execution_ready") is not True:
        raise ValueError("A verified execute-mode readiness record is required")
    caps = Path(saved["capabilities_path"])
    catalog = read_json(caps)
    if {k:v for k,v in catalog.items() if k!="bindings"} != {k:v for k,v in read_json(DEFAULT_CAPS).items() if k!="bindings"}:
        raise ValueError("Capability declarations differ from installed catalog")
    actual = make_record(spec_path,caps,"execute",Path(saved["backend_lock_path"]),Path(saved["backend_root"]))
    if saved != actual or not actual["verdict"]["execution_ready"]:
        raise ValueError("Stale readiness or backend drift. Repeat preflight.")
    return saved


def validate_request(spec, project, source):
    w, d, inputs = spec.get("workflow",{}),spec["design"],spec["inputs"]
    if (spec["backend"]!="rnaseq-templates" or spec["task"]!="deg" or spec["input_scale"]!="raw-counts"
            or w.get("entry_interface")!="general-shared-stages" or not w.get("require_native_bundle")
            or not {"qc","deg"} <= set(w.get("requested_modules",[]))
            or not all(w.get(k) for k in ("comparison_names","threshold_names","feature_id_type","species"))
            or spec["experimental_unit"] not in ("patient","sample")):
        raise ValueError("Expected a complete General raw-count workflow with QC, DEG and native audit")
    if "config" not in inputs or ("handoff" not in inputs and not {"counts","metadata"} <= inputs.keys()):
        raise ValueError("Bind inputs.config and either handoff or counts plus metadata")
    for item in inputs.values():
        local_file(project,source.parent / item)
    names = w["comparison_names"]
    if not ((len(names)==1 and "contrast" in d and "contrasts" not in d)
            or ("contrast" not in d and set(d.get("contrasts",{}))==set(names))):
        raise ValueError("Declare the direction of each comparison exactly once")
    if "upstream_lock" in inputs or "upstream_receipt" in inputs:
        if not {"handoff","upstream_lock","upstream_receipt"} <= inputs.keys():
            raise ValueError("Locked upstream requires a handoff, lock and receipt together")
        lockfile = source.parent / inputs["upstream_lock"]
        lock = backend_lock.read_lock(lockfile)
        rec = read_json(source.parent / inputs["upstream_receipt"])
        if (lock["backend"]!="upstream-pipelines" or rec.get("schema")!="locked-upstream/v1"
                or rec.get("revision")!=lock["revision"] or rec.get("lock_sha256")!=sha256_file(lockfile)
                or rec.get("manifest_sha256")!=sha256_file(source.parent / inputs["handoff"])):
            raise ValueError("Upstream receipt does not identify this lock and handoff")


def check_outputs(run, spec):
    """Check actual output files in addition to the native stage markers."""
    workflow, design = spec["workflow"], spec["design"]
    def gene_ids(table, label, required, df=None):
        if not table.is_file():
            raise ValueError(f"Missing {label} output: {table.name}")
        ids=set()
        with table.open(newline="",encoding="utf-8-sig") as handle:
            rows=csv.DictReader(handle)
            if not required.issubset(rows.fieldnames or ()):
                raise ValueError(f"Incomplete {label} columns")
            for row in rows:
                key=row["feature_id"]
                if (not key or key in ids or any(row[k] is None for k in required)
                        or (df is not None and row["df"]!=str(df))):
                    raise ValueError(f"Invalid {label} row or duplicate feature")
                ids.add(key)
        if not ids:
            raise ValueError(f"Empty {label} output")
        return ids

    expected=None
    for comparison in workflow["comparison_names"]:
        table=run/"1-DEG/all_genes"/f"DESeq2_all_genes_{comparison}.csv"
        ids=gene_ids(table,"Wald",{"feature_id","log2FoldChange_raw","pvalue","padj"})
        if expected is not None and ids!=expected:
            raise ValueError("Inconsistent Wald feature sets")
        expected=ids
    if "report" in workflow["requested_modules"]:
        report=run/"RNAseq_report.html"
        if not report.is_file() or not report.stat().st_size:
            raise ValueError("Missing requested native report")
    if design.get("interaction"):
        full=read_rows(run/"0-Config/design_matrix.csv")
        reduced=read_rows(run/"0-Config/reduced_design_matrix.csv")
        weights=read_rows(run/"0-Config/contrast_weights.csv")
        if (not full or not reduced or not reduced[0].keys() < full[0].keys() or
                [r["sample"] for r in full]!=[r["sample"] for r in reduced]):
            raise ValueError("Inconsistent full and reduced interaction designs")
        for name in workflow["comparison_names"]:
            direction=design.get("contrasts",{}).get(name,design.get("contrast"))
            rows=[r for r in weights if r["comparison"]==name]
            if (len(rows)!=len(full[0])-1 or {r["coefficient"] for r in rows}!=set(full[0])-{"sample"}
                    or any([r["numerator"],r["denominator"]]!=direction for r in rows)
                    or not any(float(r["weight"]) for r in rows)):
                raise ValueError(f"Incomplete contrast weights: {name}")
        if design.get("interaction_lrt"):
            df=len(full[0])-len(reduced[0])
            ids=gene_ids(run/"1-DEG/interaction_LRT.csv","LRT",{"feature_id","stat","df","pvalue","padj"},df)
            if ids!=expected:
                raise ValueError("LRT and Wald feature sets differ")


def execute(args):
    if args.project.is_symlink():
        raise ValueError("Project root must not be a symlink")
    project = args.project.resolve(strict=True)
    spec_path = args.spec.resolve(strict=True)
    ready_path = args.readiness.resolve(strict=True)
    saved = current(spec_path,ready_path)
    spec = read_json(spec_path)
    validate_request(spec,project,spec_path)
    if not re.fullmatch(r"bulk-rnaseq__[A-Za-z0-9][A-Za-z0-9_.-]*",args.run_id):
        raise ValueError("Invalid namespaced run ID")
    backend = Path(saved["backend_root"])
    if backend.is_relative_to(project):
        raise ValueError("Backend must be external to the project")
    revision = saved["backend_binding"]["lock"]["revision"]
    run = project / "analysis/runs" / args.run_id
    final = project / "results" / args.run_id
    evidence = project / "provenance/bulk-rnaseq" / args.run_id
    for path in (run,final,evidence):
        if path.resolve()!=path or path.is_symlink():
            raise ValueError("Unsafe output path")
    if final.exists():
        raise ValueError("Refusing to overwrite a delivery")
    def check():
        if current(spec_path,ready_path) != saved:
            raise ValueError("Execution inputs changed during analysis")
    def invoke(script, arguments, log):
        with log.open("x") as stream:
            subprocess.run(["Rscript","--vanilla",backend/"tools"/script,*arguments],
                           cwd=run, check=True, stdout=stream,stderr=subprocess.STDOUT,
                           env={**os.environ,"RNASEQ_LIB_DIR":str(backend/"RNAseq_lib"),
                                "PYTHONDONTWRITEBYTECODE":"1"})
    stamp = evidence / "native.json"
    if not args.delivery_only:
        if run.exists() or evidence.exists():
            raise ValueError("Use a fresh run ID. Existing run or evidence path.")
        evidence.mkdir(parents=True)
        run.mkdir(parents=True)
        invoke("locked_general.R",[spec_path,ready_path,run],evidence/"general.log")
        check()
    audit = audit_native_run(spec,run,spec_path.parent)
    if not audit["complete"]:
        raise ValueError("Native audit failed: "+" | ".join(audit["errors"]))
    native = read_rows(run/"run_manifest.csv")
    receipt = read_json(run/"0-Config/locked_execution.json")
    if (len(native)!=1 or native[0]["backend_revision"]!=revision or native[0]["status"]!="completed"
            or native[0]["inputs_complete"]!="TRUE" or receipt["backend_revision"]!=revision
            or receipt["spec_hash"]!=saved["spec_hash"] or receipt["lock_sha256"]!=saved["backend_binding"]["lock_hash"]
            or receipt["config_sha256"]!=saved["input_hashes"]["config"]):
        raise ValueError("Native provenance differs from locked execution")
    check_outputs(run,spec)
    native_id = {"files":inventory(run),"readiness_sha256":sha256_file(ready_path)}
    if args.delivery_only:
        if stamp.is_symlink() or read_json(stamp)!=native_id:
            raise ValueError("Refusing delivery from changed native outputs or readiness")
    else:
        dump(stamp,native_id)
    final.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".general-",dir=final.parent) as tmp:
        stage = Path(tmp)/"bundle"
        invoke("export_results.R",[run,stage],evidence/(Path(tmp).name+".export.log"))
        check()
        if native_id["files"]!=inventory(run):
            raise ValueError("Native outputs changed during export")
        registration = build_rnaseq(project,run,"backend:rnaseq-templates/tools/locked_general.R",stage)
        prefix = stage.relative_to(project).as_posix()+"/"
        for row in registration["artifacts"]:
            if row["direction"]=="delivery":
                if not row["path"].startswith(prefix):
                    raise ValueError("Delivery path escapes staging")
                row["path"] = (final.relative_to(project)/row["path"][len(prefix):]).as_posix()
        registration["run"]["analysis_id"]="bulk-rnaseq"
        dump(stage/"registration.json",registration)
        dump(stage/"audit.json",{"complete":True,"revision":revision,"run_id":args.run_id,
             "scientific_certification":False, "readiness_sha256":native_id["readiness_sha256"],
             "upstream_receipt_checked":"upstream_receipt" in spec["inputs"]})
        dump(stage/"SHA256.json",inventory(stage))
        info=verify_delivery(stage)
        if final.exists() or final.is_symlink():
            raise ValueError("Refusing to replace an existing delivery")
        stage.rename(final)
    return {**info,"run_id":args.run_id,"delivery":str(final),"backend_revision":revision,
            "execution_ready":True,"scientific_certification":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for option in ("project","spec","readiness","verify-delivery"):
        parser.add_argument("--"+option,type=Path)
    parser.add_argument("--run-id")
    parser.add_argument("--delivery-only",action="store_true")
    args=parser.parse_args()
    try:
        if args.verify_delivery:
            result=verify_delivery(args.verify_delivery)
        else:
            if not all((args.project,args.spec,args.readiness,args.run_id)):
                parser.error("Required: --project --spec --readiness --run-id")
            result=execute(args)
        print(json.dumps(result,indent=2))
        return 0
    except (ValueError, KeyError, OSError, TypeError, csv.Error, backend_lock.BackendLockError,
            subprocess.CalledProcessError) as exc:
        print(f"General stopped: {exc}",file=sys.stderr)
        return 3


if __name__=="__main__":
    raise SystemExit(main())
