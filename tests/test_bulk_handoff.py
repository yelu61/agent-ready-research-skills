"""Independent producer/consumer fixtures. No bioinformatics executables required."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "scripts" if (ROOT / "PIPELINE.md").exists() else ROOT / "skills/bulk-rnaseq-upstream/scripts"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class HandoffTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(prefix="bulk handoff ")
        self.addCleanup(scratch.cleanup)
        self.root = root = Path(scratch.name)
        out = root / "out"
        self.env = dict(os.environ, OUTDIR=str(out), HANDOFF_SAMPLES=str(root / "table.tsv"),
                        HANDOFF_RUN_ID="toy", HANDOFF_SPECIES="mouse", HANDOFF_FEATURE_ID_TYPE="other",
                        HANDOFF_EXPERIMENTAL_UNIT="sample", STRANDEDNESS_SOURCE="library_protocol",
                        STRANDEDNESS_EVIDENCE=str(root / "strand.txt"), REFERENCE_DIR=str(root))
        (root / "table.tsv").write_text("sample\tcondition\tpair_id\nB\tT\tP01\n01\tC\tP01\n")
        (root / "strand.txt").write_text("unstranded fixture\n")
        (root / "run.env").write_text("fixture configuration\n")
        (root / "genes.gtf").write_text('a\t.\texon\t1\t100\t.\t+\t.\tgene_id "001"; gene_name "X";\n')
        ref = dict(bundle_schema_version="2", reference_id="toy", annotation_id="r1",
                   gtf_sha256=digest(root / "genes.gtf"))
        for name in ["fai", "fasta", "bed12", *(f"index_{i}" for i in range(1, 9))]:
            ref[name + "_sha256"] = "1" * 64
        self.kv(root / "reference.meta.tsv", ref)
        self.out = out
        self.manifest = out / "handoff/manifest.json"

    def kv(self, path, obj):
        path.write_text("key\tvalue\n" + "".join(f"{k}\t{v}\n" for k, v in obj.items()))

    def command(self, script, *args, ok=True):
        result = subprocess.run([sys.executable, str(script), *args], cwd=self.root,
                                capture_output=True, text=True, env=self.env)
        self.assertEqual(result.returncode == 0, ok, result.stderr + result.stdout)
        return result.stdout if ok else result.stderr

    def prepare(self):
        root, out = self.root, self.out
        self.command(UP / "build_bulk_handoff.py", "check", "--", "01", "B")
        self.assertFalse(out.exists())
        for d in ("provenance", "counts", "hisat2", "multiqc_report"):
            (out / d).mkdir(parents=True)
        prov = out / "provenance"
        records = ["sample\tr1\tr2\tbam\n"]
        for name in ("01", "B"):
            for mate in ("1", "2"):
                (root / (name + mate)).write_text("reads")
            records.append(f"{name}\t{name}1\t{name}2\t{name}.sorted.bam\n")
            (out / "hisat2" / f"{name}.hisat2.log").write_text(" Overall alignment rate: 91.30%\n")
        (prov / "sample_manifest.tsv").write_text("".join(records))
        (prov / "tool_versions.tsv").write_text("tool\tversion\nhisat2\t2\nsamtools\t1\nfeatureCounts\t2\nmultiqc\t1\n")
        self.kv(prov / "run_manifest.tsv", dict(
            model_mode="single_species", reference_id="toy", annotation_id="r1", sample_count=2,
            hisat2_strandness="none", featurecounts_strand="0", strandedness_source="library_protocol",
            strandedness_evidence="strand.txt", strandedness_evidence_sha256=digest(root / "strand.txt"),
            config="run.env", config_sha256=digest(root / "run.env"), gtf="genes.gtf",
            reference_meta="reference.meta.tsv", reference_meta_sha256=digest(root / "reference.meta.tsv")))
        self.command(UP / "build_bulk_handoff.py", "start")
        self.counts = out / "counts/gene_counts.txt"
        self.counts.write_text("# command\nGeneid\tChr\tStart\tEnd\tStrand\tLength\t01.sorted.bam\tB.sorted.bam\n"
                               "001\ta\t1\t100\t+\t100\t8\t4\n")
        (out / "counts/gene_counts.txt.summary").write_text(
            "Status\t01.sorted.bam\tB.sorted.bam\nAssigned\t8\t4\nUnassigned\t2\t6\n")
        (out / "multiqc_report/multiqc_report.html").write_text("<html>QC</html>")

    def publish(self):
        self.prepare()
        self.command(UP / "build_bulk_handoff.py", "finish")
        return json.loads(self.manifest.read_text())

    def test_shuffled_metadata_warnings_and_portability(self):
        data = self.publish()
        self.assertEqual(data["schema"], "bulk-rnaseq-handoff/v1")
        bundle = self.manifest.parent.rename(self.root / "relocated")
        output = self.command(UP / "bulk_handoff.py", "--manifest", bundle / "manifest.json")
        self.assertEqual(json.loads(output)["qc_warnings"], ["B"])
        self.assertFalse(json.loads(output)["execution_ready"])
        self.assertEqual((bundle / "counts.tsv").read_text(), "feature_id\t01\tB\n001\t8\t4\n")
        self.assertEqual((bundle / "features.tsv").read_text(), "feature_id\tgene_symbol\tLength\n001\tX\t100\n")
        self.assertEqual((bundle / "samples.tsv").read_text(), "sample\tcondition\tpair_id\n01\tC\tP01\nB\tT\tP01\n")
        self.assertEqual(set(data["files"]), set(json.loads(
            self.command(UP / "bulk_handoff.py", "--schema"))["properties"]["files"]["required"]))

    def test_hisat2_paths_with_spaces_are_preserved(self):
        # Some HISAT2 launchers concatenate arguments before invoking the aligner.
        aligner = self.root / "hisat2"
        aligner.write_text(f"#!{sys.executable}\n" + """
import sys
from pathlib import Path
args = sys.argv[1:]
assert not any(' ' in arg for arg in args)
assert args[args.index('--rna-strandness') + 1] == 'RF'
assert Path(args[args.index('-x') + 1] + '.8.ht2l').read_bytes() == b'index'
for flag, text in [('-1', 'left'), ('-2', 'right')]:
    path = Path(args[args.index(flag) + 1])
    assert path.name.endswith('.gz') and path.read_text() == text
Path(args[args.index('--summary-file') + 1]).write_text('summary')
print('alignment')
""")
        aligner.chmod(0o700)
        self.env["PATH"] = str(self.root) + os.pathsep + self.env["PATH"]
        self.env["TMPDIR"] = str(self.root)
        for name, text in (("read 1.gz", "left"), ("read 2.gz", "right"), ("my index.8.ht2l", "index")):
            (self.root / name).write_text(text)
        result = self.command(UP / "hisat2_paths.py", "-p", "2", "--rna-strandness", "RF",
                              "-x", "my index", "-1", "read 1.gz", "-2", "read 2.gz",
                              "--new-summary", "--summary-file", "my summary")
        self.assertEqual(result.strip(), "alignment")
        self.assertEqual((self.root / "my summary").read_text(), "summary")
        self.assertFalse(list(self.root.glob("hisat2-paths-*")))

    def test_invalid_experiment_or_sample_set_blocks_check(self):
        for change in ({"HANDOFF_EXPERIMENTAL_UNIT": "patient"}, {"RUN_MULTIQC": "no"},
                       {"HANDOFF_SPECIES": "unknown"}, {"STRANDEDNESS_SOURCE": "unknown"}):
            env = self.env
            self.env = dict(env, **change)
            self.command(UP / "build_bulk_handoff.py", "check", "--", "01", "B", ok=False)
            self.env = env
        self.command(UP / "build_bulk_handoff.py", "check", "--", "01", "C", ok=False)
        (self.root / "table.tsv").write_text("sample\tcondition\n01\tC\n01\tT\n")
        self.command(UP / "build_bulk_handoff.py", "check", "--", "01", "B", ok=False)

    def test_failed_inputs_do_not_publish_partial_handoffs(self):
        self.prepare()
        for file, before, after in (
            (self.root / "011", "reads", "changed"),
            (self.counts, "01.sorted.bam", "other.bam"),
            (self.counts, "\t8\t4", "\t8\t4.3"),
            (self.counts, "\t8\t4", "\t8\t3"),
            (self.out / "hisat2/B.hisat2.log", "91.30", "32"),
            (self.out / "multiqc_report/multiqc_report.html", "<html>QC</html>", ""),
        ):
            with self.subTest(file=file, after=after):
                original = file.read_text()
                file.write_text(original.replace(before, after))
                self.command(UP / "build_bulk_handoff.py", "finish", ok=False)
                self.assertFalse(self.manifest.parent.exists())
                file.write_text(original)
        self.command(UP / "build_bulk_handoff.py", "finish")
        self.command(UP / "build_bulk_handoff.py", "finish", ok=False)

    def test_rejects_changed_input_scale_schema_files_and_symlinks(self):
        data = self.publish()
        for key, value in (("input_scale", "tpm"), ("schema", "v0"), ("failed_steps", ["qc"]),
                           ("featurecounts_strand", "2"), ("files", {"../counts.tsv": "a"*64})):
            self.manifest.write_text(json.dumps({**data, key: value}))
            self.command(UP / "bulk_handoff.py", "--manifest", self.manifest, ok=False)
        self.manifest.write_text(json.dumps(data))
        counts = self.manifest.parent / "counts.tsv"
        original = counts.read_bytes()
        counts.write_bytes(original + b"\n")
        error = self.command(UP / "bulk_handoff.py", "--manifest", self.manifest, ok=False)
        self.assertIn("SHA-256 mismatch", error)
        counts.write_bytes(original)
        external = counts.rename(self.root / "outside.tsv")
        counts.symlink_to(external)
        self.command(UP / "bulk_handoff.py", "--manifest", self.manifest, ok=False)

    def test_consumer_preflight_and_native_audit_fail_closed(self):
        ds = ROOT / "skills/bulk-rnaseq-analysis/scripts"
        self.assertEqual((UP / "bulk_handoff.py").read_bytes(), (ds / "bulk_handoff.py").read_bytes())
        expected = json.loads(self.command(UP / "bulk_handoff.py", "--schema"))
        for scripts in (UP, ds):
            schema = scripts.parent / "assets/schemas/bulk-rnaseq-handoff-v1.schema.json"
            self.assertEqual(json.loads(schema.read_text()), expected)
        data = self.publish()
        spec = dict(question="test", claim_class="exploratory", backend="rnaseq-templates", task="deg",
                    input_scale="raw-counts", experimental_unit="sample", design=dict(formula="~ pair_id + condition", pairing=True),
                    inputs=dict(handoff="out/handoff/manifest.json"),
                    workflow=dict(entry_interface="general-shared-stages", feature_id_type="other"))
        path = self.root / "spec.json"
        check = (ds / "preflight.py", "check", "--spec", path, "--mode", "audit")
        for key, value in (("experimental_unit", "patient"), ("input_scale", "tpm"),
                           ("inputs", dict(spec["inputs"], metadata="table.tsv"))):
            path.write_text(json.dumps({**spec, key: value}))
            self.command(*check, ok=False)
        path.write_text(json.dumps(spec))
        self.command(*check)
        record = self.root / "spec.readiness.json"
        self.assertEqual(json.loads(record.read_text())["input_hashes"]["handoff_files"], data["files"])
        self.assertFalse(json.loads(record.read_text())["verdict"]["execution_ready"])
        self.command(ds / "preflight.py", "verify", "--spec", path, "--readiness", record)
        (self.root / "workflow_status.csv").write_text("stage,status\ninput,completed\n")
        audit = (ds / "audit_native_run.py", "--spec", path, "--run", self.root)
        self.command(*audit, ok=False)
        receipt = self.root / "0-Config/upstream_handoff.json"
        receipt.parent.mkdir()
        receipt.write_bytes(self.manifest.read_bytes())
        roles = {"counts.tsv": "primary", "samples.tsv": "sample_metadata",
                 "manifest.json": "upstream_handoff"}
        inventory = self.root / "run_inputs.csv"
        entries = ["role,path,path_base,md5,status\n"]
        for name in [*data["files"], "manifest.json"]:
            md5 = hashlib.md5((self.manifest.parent / name).read_bytes()).hexdigest()
            entries.append(f"{roles.get(name, name)},out/handoff/{name},run,{md5},present\n")
        inventory.write_text("".join(entries))
        self.assertTrue(json.loads(self.command(*audit))["complete"])
        receipt.write_bytes(receipt.read_bytes() + b" ")
        self.command(*audit, ok=False)
        receipt.write_bytes(self.manifest.read_bytes())
        inventory.write_text("".join(entries).replace("sample_qc.tsv,run,", "sample_qc.tsv,project,"))
        self.command(*audit, ok=False)
        inventory.write_text("".join(entries))
        (self.manifest.parent / "samples.tsv").write_text("sample\tcondition\n01\tT\n")
        error = self.command(ds / "preflight.py", "verify", "--spec", path, "--readiness", record, ok=False)
        self.assertIn("STALE", error)
