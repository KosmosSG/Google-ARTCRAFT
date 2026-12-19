import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from golden_pretest_gate import GATES
from golden_pretest_run_audit import authenticate, audit, CONFIG, REPO

class TestRunAudit(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.config=json.loads(CONFIG.read_text())
        name, entry=next(iter(self.config["automatic_workflows"].items()))
        self.app=entry["app"]
        self.run=dict(id=123, name=name, path=entry["path"], head_branch=entry["branch"],
                      repository={"full_name":REPO}, head_repository={"full_name":REPO},
                      actor={"login":"KosmosSG"}, event="push", status="completed",
                      conclusion="success", head_sha="a"*40)
        self.apk=self.root/"candidate.apk"
        self.apk.write_bytes(b"synthetic-only")
        self.report=dict(schema_version=1, app=self.app, source_commit=self.run["head_sha"],
                         apk_sha256=hashlib.sha256(self.apk.read_bytes()).hexdigest(),
                         apk_size_bytes=self.apk.stat().st_size, baseline="fixture baseline",
                         review_method="fixture method", blocking_findings=[],
                         gates={g:dict(preflight_status="pass", method="fixture", evidence=["fixture"],
                                       device_pending=["device benchmark"]) for g in GATES},
                         optimization=dict(reference_size_bytes=100,decision="reduced",reason="fixture"))

    def write_report(self):
        (self.root/"golden-pretest-evidence.json").write_text(json.dumps(self.report))

    def test_known_workflow(self):
        self.assertEqual(authenticate(self.run,123,config=self.config),self.app)

    def test_bad_provenance(self):
        for k,v in [("id",124),("status","in_progress"),("conclusion","failure"),
                    ("head_branch","wrong"),("path",".github/workflows/other.yml"),
                    ("head_repository",{"full_name":"fork/artcraft-android"}),
                    ("actor",{"login":"other"}),("event","pull_request")]:
            with self.subTest(key=k):
                with self.assertRaises(ValueError):
                    authenticate(dict(self.run,**{k:v}),123,config=self.config)

    def test_manual_unregistered(self):
        run=dict(self.run,name="New candidate",path=".github/workflows/new-test.yml")
        with self.assertRaises(ValueError): authenticate(run,123,config=self.config)
        self.assertEqual(authenticate(run,123,"gridcraft",self.config),"gridcraft")

    def test_report_required(self):
        with self.assertRaises(ValueError): audit(self.run,self.app,self.root)
        self.write_report()
        result=audit(self.run,self.app,self.root)
        self.assertTrue(result["pretest_evidence_validated"])
        self.assertFalse(result["production_publication_authorized"])

    def test_changed_apk(self):
        self.write_report()
        self.apk.write_bytes(b"changed")
        with self.assertRaises(ValueError): audit(self.run,self.app,self.root)

    def test_ambiguous_apk(self):
        self.write_report()
        (self.root/"another.apk").write_bytes(b"other")
        with self.assertRaises(ValueError): audit(self.run,self.app,self.root)

if __name__ == "__main__":
    unittest.main()
