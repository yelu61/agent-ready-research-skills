"""Isolated distribution checks for the portable proteomics runner."""
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "proteomics-analysis"


class ProteomicsTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.home = Path(d.name)
        self.script = self.home / "standalone/scripts/proteomics.py"
        shutil.copytree(SKILL, self.home/"standalone")

    def call(self, *args):
        return subprocess.run([sys.executable, str(self.script), *map(str,args)],
                              cwd=self.home, capture_output=True, text=True)

    def test_discovery_rejects_an_arbitrary_r_script(self):
        script = self.home/"templates/General/run_analysis.R"
        script.parent.mkdir(parents=True)
        script.write_text("stop('never execute')")
        result = self.call("discover","--backend",self.home)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("never execute",result.stderr)

    def test_existing_results_protected(self):
        out = self.home / "results"
        out.mkdir()
        (out/"keep").write_text("original")
        result = self.call("run","missing.json",out)
        self.assertNotEqual(result.returncode,0)
        self.assertEqual((out/"keep").read_text(),"original")

    def test_audit_rejects_incomplete_bundle(self):
        result = self.call("audit",self.home)
        self.assertNotEqual(result.returncode,0)

    def test_audit_path_traversal(self):
        d = self.home/"results"
        d.mkdir()
        (d/"manifest.tsv").write_text("path\tbytes\tsha256\n../secret\t1\t"+"a"*64+"\n")
        result = self.call("audit",d)
        self.assertNotEqual(result.returncode,0)
        self.assertIn("unsafe",result.stderr)

    def test_rehashing_the_manifest_alone_cannot_mask_a_stale_handoff(self):
        out = self.home/"bundle"
        out.mkdir()
        def write(name, text):
            path = out/name
            path.parent.mkdir(exist_ok=True,parents=True)
            path.write_text(text)
        def obj(name, **kw):
            write(name,json.dumps(kw))
        def sha(name):
            return hashlib.sha256((out/name).read_bytes()).hexdigest()
        def seal():
            files = [f for f in out.rglob("*") if f.is_file() and f.name!="manifest.tsv"]
            with (out/"manifest.tsv").open("w") as stream:
                table=csv.writer(stream, delimiter="\t", lineterminator="\n")
                table.writerow(["path","bytes","sha256"])
                for f in files:
                    table.writerow([f.relative_to(out),f.stat().st_size,sha(f)])
        common = dict(id="test", numerator="B",denominator="A")
        obj("parameters.json", species="mouse",contrasts=[common])
        obj("run.json",schema="proteomics-run/v1",status="complete",warnings=[])
        obj("preflight.json",samples=2,hashes={"matrix":"a"*64})
        write("inputs.tsv","role\tsha256\nmatrix\t"+"a"*64+"\n")
        sources = ["templates/General/pipeline.R","templates/General/run_analysis.R",
                   *["Proteomics_lib/"+n+".R" for n in ("input","model","pathways","report")]]
        write("backend.tsv","source\tsha256\n"+"".join(s+"\t"+"b"*64+"\n" for s in sources))
        write("samples.tsv","sample_id\nA1\nB1\n")
        write("features.tsv","feature_id\tidentification_pass\nP1\tTRUE\n")
        write("abundance_log2.tsv","feature_id\tA1\tB1\nP1\t2\t4\n")
        write("contrasts.tsv","id\tnumerator\tdenominator\ttested\tfdr_hits\ntest\tB\tA\t1\t0\n")
        write("pathway_jobs.tsv","contrast\tcollection\tmethod\tstate\ntest\tnone\tall\tdisabled\n")
        write("comparisons/test/all.tsv","feature_id\ttested\tfdr_hit\nP1\tTRUE\tFALSE\n")
        for rel in ["REPORT.md","sessionInfo.txt","sample_qc.tsv","comparisons/test/design.tsv",
                    "comparisons/test/discoveries.tsv","comparisons/test/ranked_genes.tsv"]:
            write(rel,"fixture\n")
        write("report.pdf","%PDF-fixture\n")
        names = ["samples.tsv","features.tsv","abundance_log2.tsv","contrasts.tsv",
                 "comparisons/test/all.tsv","comparisons/test/ranked_genes.tsv"]
        obj("handoff.json",schema="proteomics-handoff/v1",scale="log2",unit="protein_group",
            species="mouse",pairing_across_modalities="unverified",downstream_execution="not_started",
            files=[dict(path=n,sha256=sha(n)) for n in names])
        seal()
        result = self.call("audit",out)
        self.assertEqual(result.returncode,0,result.stderr)
        write("abundance_log2.tsv","feature_id\tA1\tB1\nP1\t4\t2\n")
        self.assertIn("integrity failure",self.call("audit",out).stderr)
        seal()
        self.assertIn("handoff checksum",self.call("audit",out).stderr)

    def test_metadata_has_phase_one_limits(self):
        text = (self.home/"standalone/SKILL.md").read_text()
        for token in ("DIA-NN","MaxQuant","proteomics-handoff/v1","subject_id","raw spectra"):
            self.assertIn(token,text)
