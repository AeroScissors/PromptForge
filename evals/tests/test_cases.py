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



class PackageTests(unittest.TestCase):
    def test_package_has_only_runtime_files(self):
        sys.path.insert(0, os.path.join(harness.EVALS, "tools"))
        import package_skill
        paths = package_skill.files()
        self.assertEqual(package_skill.check(paths), [])
        self.assertFalse(any(p.startswith("evals") for p in paths))

    def test_readme_lists_every_stage(self):
        readme = open(os.path.join(harness.REPO, "README.md")).read()
        skill = open(os.path.join(harness.REPO, "technical-prompt", "SKILL.md")).read()
        for stage in ("Analyse", "Preview", "Prompt only", "Go deeper", "Step by step", "Audit", "Implement", "Export skill", "Help"):
            self.assertIn(stage, readme)
            self.assertIn("**" + stage, skill)
        hint = [l for l in skill.splitlines() if l.startswith("argument-hint")][0].lower()
        for stage in ("analyse", "preview", "implement", "audit", "go deeper", "step by step", "prompt only", "export skill", "help"):
            self.assertIn(stage, hint)

    def test_description_within_spec(self):
        import re
        skill = open(os.path.join(harness.REPO, "technical-prompt", "SKILL.md")).read()
        d = re.search(r"^description: (.*)$", skill, re.M).group(1)
        self.assertLessEqual(len(d), 1024)
        if "CLAUDE_SKILL_DIR}/assets" in skill:  # only Claude Code fills this in, so other hosts need the plain wording too
            self.assertIn("if that still shows a variable, they are in the `assets` folder beside this file", skill)


class ActivationSetTests(unittest.TestCase):
    def test_dev_set_disjoint_from_sealed_holdout_by_id(self):
        dev = harness.load_jsonl(os.path.join(harness.EVALS, "activation", "dev.jsonl"))
        self.assertEqual(len({r["id"] for r in dev}), len(dev))
        self.assertTrue(all(not r["id"].startswith("AH2-") for r in dev))
        self.assertEqual(sum(r["should_trigger"] for r in dev), len(dev) // 2)


if __name__ == "__main__":
    unittest.main()
