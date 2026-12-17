import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from release_gate import REQUIRED, evaluate


def fixture():
    return {"target":"1.0.0","criteria":{name:{"status":"passed","evidence":"test fixture"} for name in REQUIRED}}


class ReleaseGateTests(unittest.TestCase):
    def test_eligible(self):
        self.assertTrue(evaluate(fixture())["eligible_for_review"])

    def test_pending_and_failed_block(self):
        for status in ("pending", "failed"):
            document = fixture()
            document["criteria"]["narration_and_sync"] = {"status":status,"evidence":None}
            self.assertFalse(evaluate(document)["eligible_for_review"])

    def test_missing_blocks(self):
        document = fixture()
        del document["criteria"]["maintainer_acceptance"]
        with self.assertRaises(ValueError):
            evaluate(document)

    def test_evidence_required(self):
        document = fixture()
        document["criteria"]["narration_and_sync"]["evidence"] = " "
        with self.assertRaises(ValueError):
            evaluate(document)

    def test_invalid_status(self):
        document = fixture()
        document["criteria"]["narration_and_sync"]["status"] = "not-applicable"
        with self.assertRaises(ValueError):
            evaluate(document)
