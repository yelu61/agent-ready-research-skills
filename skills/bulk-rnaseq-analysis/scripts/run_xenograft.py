#!/usr/bin/env python3
"""Run or reuse two verified General fits and stage exploratory xenograft integration."""
from __future__ import annotations

import argparse
import csv
from html import escape
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from types import SimpleNamespace

import run_general as general
from analysis_contract import read_json, sha256_file
from build_run_registration import local_file, read_rows

ROLES = {"human":"graft", "mouse":"host"}
MAPS = ("orthologs", "pathways", "ligand_receptor")
SCHEMA = "bulk-xenograft/v1"


def check(value, message):
    if not value:
        raise ValueError(message)


def validate_id(value):
    check(isinstance(value,str) and re.fullmatch(r"bulk-rnaseq__[A-Za-z0-9][A-Za-z0-9_.-]*",value),
          "Expected namespaced run ID")


def specimens(path):
    data = read_rows(path, "," if path.suffix.lower()==".csv" else "\t")
    by_name, animals = {}, set()
    for row in data:
        for key in ("sample","animal_id","condition"):
            check(row.get(key) and row[key].strip()==row[key] and row[key]!="NA", f"Missing {key}")
        check(row["sample"] not in by_name and row["animal_id"] not in animals,
              "Expected one sample per animal. Repeated sampling requires a separate design.")
        by_name[row["sample"]] = {k:v for k,v in row.items() if k not in ("rrna_percent","duplication_percent")}
        animals.add(row["animal_id"])
    check(by_name, "No matched specimens")
    return by_name


def read_plan(project,source):
    plan = read_json(source)
    allowed = {"schema","pair","assignment","external_split_source",*ROLES,*MAPS}
    check(plan["schema"]==SCHEMA and not set(plan)-allowed, "Unknown xenograft plan or key")
    check(any(k in plan for k in MAPS), "Select at least one versioned cross-species mapping")
    provenance = {"plan":sha256_file(source),"launcher":sha256_file(Path(__file__)),
                  "sources":{}, "components":{}}
    job = {"runs":{}}
    def file(key, name):
        check(isinstance(name,str) and name.strip(), "Missing path: "+key)
        path = local_file(project,source.parent/name)
        provenance[key] = sha256_file(path)
        return path

    for key in MAPS:
        if key in plan:
            item = plan[key]
            check(set(item)=={"file","source"} and isinstance(item["source"],str) and item["source"].strip()
                  and not item["source"].strip().startswith("REPLACE"),
                  "Each mapping needs a reviewed source and version")
            provenance["sources"][key] = item["source"]
            job[key] = str(file(key,item["file"]))
    if "assignment" in plan:
        job["assignment"] = str(file("assignment",plan["assignment"]))

    tasks, metadata, manifests, specs, backends = {}, {}, {}, {}, {}
    for species in ROLES:
        part = plan[species]
        check(set(part)=={"spec","readiness","run_id"}, "Missing component spec, readiness or run ID")
        run_id = part["run_id"]
        validate_id(run_id)
        spec_path = file(species+"_spec",part["spec"])
        ready = file(species+"_readiness",part["readiness"])
        saved = general.current(spec_path,ready)
        spec = specs[species] = read_json(spec_path)
        general.validate_request(spec,project,spec_path)
        workflow = spec["workflow"]
        check(workflow["species"]==species, "Incorrect host/graft species")
        check(spec["experimental_unit"]=="sample","This workflow requires one independent animal per sample")
        check(spec["claim_class"] in ("exploratory","descriptive"), "Xenograft integration is exploratory only")
        if "orthologs" in plan or "ligand_receptor" in plan:
            check(workflow["feature_id_type"]!="symbol", "Use stable feature IDs for cross-species maps")
        if "pathways" in plan:
            check("gsea" in workflow["requested_modules"], "Both components must request frozen GSEA")
        inputs = spec["inputs"]
        if "handoff" in inputs:
            bundle = spec_path.parent/inputs["handoff"]
            check(read_json(bundle)["model_mode"]=="cross_species_component","Expected split component handoff")
            manifests[species] = saved["input_hashes"]["handoff"]
            meta = bundle.parent/"samples.tsv"
        else:
            meta = spec_path.parent/inputs["metadata"]
        metadata[species] = specimens(meta)
        backends[species] = saved["backend_root"]
        tasks[species] = SimpleNamespace(project=project,spec=spec_path,readiness=ready,run_id=run_id,delivery_only=False)
        job["runs"][species] = str(project/"analysis/runs"/run_id)
        provenance["components"][species] = {
            "run_id":run_id, "revision":saved["backend_binding"]["lock"]["revision"],
            "counts":saved["input_hashes"].get("counts") or saved["input_hashes"]["handoff_files"]["counts.tsv"],
            "upstream_receipt_checked":"upstream_receipt" in inputs}
    h, m = specs["human"], specs["mouse"]
    check(tasks["human"].run_id != tasks["mouse"].run_id, "Two distinct General run IDs required")
    check(provenance["components"]["human"]["counts"] != provenance["components"]["mouse"]["counts"],
          "Identical count files in both roles")
    check(metadata["human"]==metadata["mouse"], "Mismatched sample IDs, animals, conditions or covariates")
    job["comparisons"] = h["workflow"]["comparison_names"]
    check(h["design"]==m["design"] and job["comparisons"]==m["workflow"]["comparison_names"],
          "Contrasts, directions, weights and design must match")
    check(backends["human"]==backends["mouse"], "Use the same verified General release")
    backend = Path(backends["human"])
    check(not backend.is_relative_to(project), "General must be external to the project")
    for rel in ["RNAseq_lib/xenograft_utils.R","templates/General/xenograft.R"]:
        check((backend/rel).is_file(),"General release lacks xenograft support. Freeze and review the new release.")
        provenance[rel] = sha256_file(backend/rel)
    if manifests:
        check(set(manifests)==set(ROLES) and {"pair","assignment"} <= plan.keys()
              and "external_split_source" not in plan,"Two verified components and a split receipt required")
        pair = read_json(file("pair",plan["pair"]))
        check(pair["schema"]=="bulk-xenograft-pair/v1" and pair["roles"]==ROLES and
              pair["policy"]=="retain_for_qc_exclude_from_primary_counts" and
              pair["manifests"]==manifests and pair["sha256"]["assignment"]==provenance["assignment"]
              and pair["samples"]==sorted(metadata["human"]), "Pair does not identify these handoffs and split")
        provenance["split"] = pair
    else:
        explanation = plan.get("external_split_source")
        check("pair" not in plan and isinstance(explanation,str) and explanation.strip(),
              "Document the vendor's human/mouse separation method for external matrices")
        provenance["external_split_source"] = explanation
    return tasks,backend,job,provenance


def inspect(task):
    p, rid = task.project,task.run_id
    native = p/"analysis/runs"/rid
    delivery = p/"results"/rid
    stamp = p/"provenance/bulk-rnaseq"/rid/"native.json"
    for path in (native,delivery,stamp):
        check(path.resolve()==path and not path.is_symlink(),"Linked component path")
    general.verify_delivery(delivery)
    digest = sha256_file(task.readiness)
    check(read_json(stamp)=={"readiness_sha256":digest,"files":general.inventory(native)},
          "Component native inventory or readiness changed")
    rec = read_json(delivery/"audit.json")
    saved = read_json(task.readiness)
    spec = read_json(task.spec)
    check(rec["run_id"]==rid and rec["complete"] is True and rec["readiness_sha256"]==digest
          and rec["revision"]==saved["backend_binding"]["lock"]["revision"]
          and rec["upstream_receipt_checked"]==("upstream_receipt" in spec["inputs"]),
          "Incorrect component delivery or readiness")
    receipt = read_json(native/"0-Config/locked_execution.json")
    check(receipt["spec_hash"]==saved["spec_hash"] and receipt["backend_revision"]==rec["revision"]
          and receipt["config_sha256"]==saved["input_hashes"]["config"],"Stale component receipt")
    general.check_outputs(native,spec)
    audit = general.audit_native_run(spec,native,task.spec.parent)
    check(audit["complete"],"Native module audit failed: "+" | ".join(audit["errors"]))
    return {"native":sha256_file(stamp),"delivery":sha256_file(delivery/"SHA256.json")}


def report(stage, audit):
    coverage = read_rows(stage/"coverage.csv")
    check(coverage and all(int(row["requested"]) > 0 for row in coverage), "Missing coverage accounting")
    table = "".join("<tr>"+"".join(f"<td>{escape(row[key])}</td>" for key in
            ("comparison","module","requested","evaluable","both_up","both_down","opposite"))+"</tr>"
            for row in coverage)
    counts = read_rows(stage/"matched_samples.csv")
    flags = sum(1 for r in counts if "TRUE" in [r["human_qc_flag"],r["mouse_qc_flag"]])
    split = audit.get("split")
    note = ("Split receipt checked. Review individual QC flags." if split else
            "External matrices. Raw read classification was not verified here.")
    if "assignment" not in audit:
        note += " Read composition unavailable. No inference from library sizes."
    if split and any(split["qc_warnings"].values()):
        note += " Upstream QC warnings present. See audit.json."
    if not all(int(r["evaluable"]) for r in coverage):
        note += " One or more mapping sets had no evaluable pairs. Review coverage."
    files = sorted(x.name for x in stage.iterdir())
    links = "".join(f'<li><a href="{escape(f)}">{escape(f)}</a></li>' for f in files)
    (stage/"README.html").write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8">
<title>Human graft and mouse host</title><style>body{{font:16px/1.5 system-ui;color:#133044;
max-width:980px;margin:4em auto;padding:0 1em}}table{{border-collapse:collapse}}
th,td{{text-align:left;padding:.6em;border-bottom:1px solid #ccd8de}}a{{color:#0b6875}}
small{{color:#455e70}}li{{overflow-wrap:anywhere}}</style>
<small>EXPLORATORY · HUMAN GRAFT / MOUSE HOST</small><h1>Cross-species responses</h1>
<p>{len(counts)} matched animals. {flags} with General QC flags on either side. {note}</p>
<table><tr><th>Contrast</th><th>Mapping</th><th>Requested</th><th>Evaluable</th>
<th>Both up</th><th>Both down</th><th>Opposite</th></tr>{table}</table>
<p>Direction counts use raw log2 fold changes or GSEA NES without a significance filter.
Adjusted P values belong to separate species. A difference in significance does not test
a species difference. Missing, unusable and non-unique effects stay in the tables.</p>
<p>Read fractions use all input pairs and do not measure cell proportions. Any ligand–receptor
correlations use all matched animals once, after adjusting ranked VST expression for the design.
These are candidate associations, with no test of signalling, cell identity or causality.</p>
<h2>Evidence and tables</h2><ul>{links}</ul></html>""", encoding="utf-8")


def verify(root):
    check(not root.is_symlink(), "Linked delivery")
    actual = general.inventory(root,{"SHA256.json"})
    check({"audit.json","README.html","coverage.csv","overview.pdf","matched_samples.csv",
           "contrast_weights.csv"} <= actual.keys() and actual==read_json(root/"SHA256.json"),
          "Xenograft delivery checksum or membership mismatch")
    audit = read_json(root/"audit.json")
    check(audit["schema"]==SCHEMA and audit["complete"] is True, "Incomplete xenograft delivery")
    return {"status":"verified","files":len(actual),"scientific_certification":False}


def execute(args):
    check(not args.project.is_symlink(), "Linked project")
    project = args.project.resolve(strict=True)
    source = local_file(project,args.plan.absolute())
    validate_id(args.run_id)
    tasks,backend,job,provenance = read_plan(project,source)
    final = project/"results"/args.run_id
    check(args.run_id not in {t.run_id for t in tasks.values()} and final.resolve()==final
          and not final.exists() and not final.is_symlink(),"Use a fresh xenograft result ID")
    stage_script = backend/"templates/General/xenograft.R"
    parents = {}
    if not args.integrate_only:
        for t in tasks.values():
            check(all(not (project/p/t.run_id).exists() for p in ("analysis/runs","results","provenance/bulk-rnaseq")),
                  "Existing component. Verify both and use --integrate-only, or use new IDs.")
    for s,t in tasks.items():
        if not args.integrate_only:
            general.execute(t)
        parents[s] = inspect(t)
    with tempfile.TemporaryDirectory(prefix=".xenograft-",dir=final.parent) as tmp:
        folder = Path(tmp)
        stage = folder/"delivery"
        general.dump(folder/"job.json",job)
        subprocess.run(["Rscript","--vanilla",stage_script,folder/"job.json",stage],check=True,cwd=folder,
                       env={**os.environ,"RNASEQ_LIB_DIR":str(backend/"RNAseq_lib")})
        check(read_plan(project,source)[3]==provenance and {s:inspect(t) for s,t in tasks.items()}==parents,
              "Paired analysis input drift")
        audit = dict(provenance,schema=SCHEMA,run_id=args.run_id,parents=parents,complete=True,
                     scientific_certification=False,comparison_names=job["comparisons"],
                     modules={k:("requested" if k in job else "not_requested") for k in MAPS})
        general.dump(stage/"audit.json",audit)
        report(stage,audit)
        general.dump(stage/"SHA256.json",general.inventory(stage))
        result = verify(stage)
        check(not final.exists() and not final.is_symlink(),"Refusing to overwrite a delivery")
        stage.rename(final)
    return {**result,"delivery":str(final),"run_id":args.run_id}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("project","plan","verify-delivery"):
        parser.add_argument("--"+flag,type=Path)
    parser.add_argument("--run-id")
    parser.add_argument("--integrate-only",action="store_true",help="Require two already verified General results")
    args = parser.parse_args()
    try:
        if args.verify_delivery:
            result = verify(args.verify_delivery)
        else:
            if not all((args.project,args.plan,args.run_id)):
                parser.error("--project, --plan and --run-id are required")
            result = execute(args)
        print(json.dumps(result,indent=2))
    except (OSError,KeyError,TypeError,ValueError,csv.Error,subprocess.CalledProcessError,
            general.backend_lock.BackendLockError) as exc:
        print(f"Xenograft analysis blocked: {exc}",file=sys.stderr)
        return 3
    return 0


if __name__=="__main__":
    raise SystemExit(main())
