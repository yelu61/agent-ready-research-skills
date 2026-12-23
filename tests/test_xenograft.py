"""Cross-species routing complements the General execution and handoff suites."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILLS = Path(__file__).resolve().parents[1] / "skills"
DS = SKILLS / "bulk-rnaseq-analysis"
US = SKILLS / "bulk-rnaseq-upstream"
sys.path[:0] = [str(DS/"scripts"),str(US/"scripts")]
import pair_xenograft as pair
import run_xenograft as joint


class Xenograft(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="paired species ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def test_assignments_preserve_all_pairs_and_reject_bad_inputs(self):
        p = self.root/"assignment.tsv"
        header = "sample\tinput_pairs\thost\tgraft\tboth\tneither\tambiguous\tclassified_total\n"
        good = "01\t10\t3\t4\t1\t1\t1\t10\n"
        p.write_text(header+good)
        self.assertEqual(pair.assignments(p)["01"]["host"],"3")
        for line in (good*2, good.replace("10","11"),good.replace("3","3.0"),good.replace("3","0"),
                     good.replace("01","../bad"),good.replace("10","-10")):
            p.write_text(header+line)
            with self.assertRaises(ValueError):
                pair.assignments(p)

    def test_subject_ids_are_text_and_not_additional_replicates(self):
        p = self.root/"animals.tsv"
        p.write_text("sample\tanimal_id\tcondition\n01\t001\tC\nB\t1\tT\n")
        self.assertEqual(joint.specimens(p)["01"]["animal_id"],"001")
        for bad in ("01\t002\tC","C\t001\tT","C\tNA\tT"):
            p.write_text("sample\tanimal_id\tcondition\n01\t001\tC\n"+bad+"\n")
            with self.assertRaises(ValueError):
                joint.specimens(p)

    def test_independent_packages_expose_both_commands(self):
        for path in (US/"scripts/pair_xenograft.py",DS/"scripts/run_xenograft.py"):
            result = subprocess.run([sys.executable,path,"--help"],cwd=self.root,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)

    def test_external_preflight_rejects_bad_roles_design_and_duplicate_counts(self):
        p = self.root/"project"
        p.mkdir()
        backend = self.root/"lib"
        for f in ["RNAseq_lib/xenograft_utils.R","templates/General/xenograft.R"]:
            path = backend/f
            path.parent.mkdir(parents=True)
            path.touch()
        (p/"samples.tsv").write_text("sample\tanimal_id\tcondition\n01\ta\tC\n02\tb\tT\n")
        (p/"links.tsv").touch()
        plan = {"schema":joint.SCHEMA, "external_split_source":"fixture v1",
                "orthologs":{"file":"links.tsv","source":"fixture"}}
        path = p/"plan.json"
        for s in joint.ROLES:
            (p/(s+".ready")).touch()
            plan[s] = dict(spec=s+".json", readiness=s+".ready", run_id="bulk-rnaseq__"+s)
        def prepare(mouse="mouse",contrast=None,same=False):
            for s in joint.ROLES:
                spec = dict(experimental_unit="sample",claim_class="exploratory",inputs={"metadata":"samples.tsv"},
                            design={"contrast":contrast if s=="mouse" and contrast else ["T","C"]},
                            workflow={"species":"human" if s=="human" else mouse,
                                      "feature_id_type":"ensembl","comparison_names":["T_vs_C"]})
                (p/(s+".json")).write_text(json.dumps(spec))
            path.write_text(json.dumps(plan))
            def record(spec,ready):
                return {"input_hashes":{"counts":"same" if same else spec.stem},"backend_root":str(backend),
                        "backend_binding":{"lock":{"revision":"test"}}}
            with patch.object(joint.general,"current",side_effect=record), patch.object(joint.general,"validate_request"):
                return joint.read_plan(p,path)
        self.assertEqual(prepare()[2]["comparisons"],["T_vs_C"])
        for options in [dict(mouse="human"),dict(contrast=["C","T"]),dict(same=True)]:
            with self.assertRaises(ValueError):
                prepare(**options)
        del plan["external_split_source"]
        with self.assertRaisesRegex(ValueError,"vendor"):
            prepare()

    def test_example_is_incomplete_without_reviewed_mapping(self):
        path = self.root/"plan.json"
        plan = json.loads((DS/"assets/xenograft-plan.json").read_text())
        self.assertEqual(plan["schema"],joint.SCHEMA)
        path.write_text(json.dumps(plan))
        with self.assertRaisesRegex(ValueError,"source and version"):
            joint.read_plan(self.root,path)
        for k in joint.MAPS:
            plan.pop(k)
        path.write_text(json.dumps(plan))
        with self.assertRaisesRegex(ValueError,"mapping"):
            joint.read_plan(self.root,path)
