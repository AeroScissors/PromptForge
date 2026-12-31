"""Case-file integrity tests. Run: python3 -m unittest discover -s evals/tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pf_eval import harness  # noqa: E402


class CaseFileTests(unittest.TestCase):
    def test_cases_valid(self):
        import run
        cases = harness.load_cases(run.CASE_FILES)
        self.assertEqual(run.validate_cases(cases), [])
        self.assertGreaterEqual(sum(c["source"] == "phase1-dev" for c in cases.values()), 92)

    def test_no_truth_reaches_runs(self):
        cases = harness.load_cases(__import__("run").CASE_FILES)
        for c in cases.values():
            self.assertFalse((c.get("fixture") or "").startswith("_truth"))



class ActivationSetTests(unittest.TestCase):
    def test_dev_set_disjoint_from_sealed_holdout_by_id(self):
        dev = harness.load_jsonl(os.path.join(harness.EVALS, "activation", "dev.jsonl"))
        self.assertEqual(len({r["id"] for r in dev}), len(dev))
        self.assertTrue(all(not r["id"].startswith("AH2-") for r in dev))
        self.assertEqual(sum(r["should_trigger"] for r in dev), len(dev) // 2)


if __name__ == "__main__":
    unittest.main()
