import copy
import hashlib
import tempfile
import unittest
from pathlib import Path
from golden_pretest_gate import GATES, validate

class TestPretestGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.apk = Path(self.tmp.name) / "candidate.apk"
        self.apk.write_bytes(b"synthetic-test-fixture")
        self.sha = hashlib.sha256(self.apk.read_bytes()).hexdigest()
        self.source = "a" * 40
        self.report = dict(schema_version=1, app="designcraft", source_commit=self.source,
                           apk_sha256=self.sha, apk_size_bytes=self.apk.stat().st_size,
                           baseline="fixture baseline", review_method="fixture method",
                           blocking_findings=[], gates={g: dict(preflight_status="pass",
                           method="fixture", evidence=["synthetic fixture"],
                           device_pending=["tablet measurement"]) for g in GATES},
                           optimization=dict(reference_size_bytes=100, decision="reduced", reason="fixture"))

    def check(self, report=None):
        return validate(self.report if report is None else report, self.apk,
                        "designcraft", self.source, self.sha)

    def test_pass(self):
        self.assertTrue(self.check())

    def test_missing_gate(self):
        del self.report["gates"]["gpu"]
        with self.assertRaises(ValueError): self.check()

    def test_mismatch(self):
        for key, value in [("source_commit", "b"*40), ("apk_sha256", "b"*64),
                           ("apk_size_bytes", 1), ("app", "wordcraft")]:
            with self.subTest(key=key):
                report=copy.deepcopy(self.report)
                report[key]=value
                with self.assertRaises(ValueError): self.check(report)

    def test_changed_apk(self):
        self.apk.write_bytes(b"changed")
        with self.assertRaises(ValueError): self.check()

    def test_blocker(self):
        self.report["blocking_findings"]=["unresolved"]
        with self.assertRaises(ValueError): self.check()

    def test_core_cannot_skip(self):
        self.report["gates"]["security"].update(preflight_status="not_applicable", reason="fixture")
        with self.assertRaises(ValueError): self.check()

    def test_device_pending_explicit(self):
        del self.report["gates"]["input"]["device_pending"]
        with self.assertRaises(ValueError): self.check()

    def test_missing_evidence(self):
        self.report["gates"]["memory"]["evidence"]=[]
        with self.assertRaises(ValueError): self.check()

    def test_retained_under_standing_approval(self):
        self.report["optimization"]["decision"]="retained"
        self.assertTrue(self.check())
        del self.report["optimization"]["reference_size_bytes"]
        self.assertTrue(self.check())

    def test_best_effort_only_for_optional_gates(self):
        for gate in ("code_review", "apk_size"):
            self.report["gates"][gate].update(preflight_status="best_effort", reason="optional work limited")
        self.assertTrue(self.check())
        for gate in ("security", "regression", "input"):
            report=copy.deepcopy(self.report)
            report["gates"][gate].update(preflight_status="best_effort", reason="fixture")
            with self.assertRaises(ValueError): self.check(report)

    def test_best_effort_requires_reason(self):
        self.report["gates"]["code_review"].update(preflight_status="best_effort")
        with self.assertRaises(ValueError): self.check()

    def test_reduced_requires_reference(self):
        del self.report["optimization"]["reference_size_bytes"]
        with self.assertRaises(ValueError): self.check()

    def test_false_reduction(self):
        self.report["optimization"]["reference_size_bytes"]=1
        with self.assertRaises(ValueError): self.check()

if __name__ == "__main__":
    unittest.main()
