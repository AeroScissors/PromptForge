"""Platform package builder tests. Run: python3 -m unittest discover -s evals/tests"""
import os
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import build_packages as bp  # noqa: E402


class PackageBuilderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = tempfile.mkdtemp()
        cls.res = bp.build_all(cls.out, None)

    def read(self, target, name):
        with zipfile.ZipFile(os.path.join(self.out, bp.TARGETS[target]["file"])) as z:
            return z.read("technical-prompt/" + name).decode()

    def test_empty_checker_embeds_frozen_templates(self):
        import base64
        import json
        from pathlib import Path
        root = Path(bp.ROOT)
        page = root / "Check-empty-previews.html"
        if not page.exists():
            page = root / "evals/native/Check-empty-previews.html"
        files, _ = json.JSONDecoder().raw_decode(page.read_text(encoding="utf-8").split("const files=", 1)[1])
        self.assertEqual(set(files), {"diagram", "ui", "game", "storyboard"})
        for name, data in files.items():
            self.assertEqual(base64.b64decode(data), (root / "technical-prompt/assets" / (name + ".html")).read_bytes())

    def test_transformed_body_bytes(self):
        with open(os.path.join(bp.ROOT, "technical-prompt", "SKILL.md"), "rb") as f:
            expected = f.read().split(b"\n---\n", 1)[1]
        for target in bp.TARGETS:
            body = self.read(target, "SKILL.md").encode().split(b"\n---\n", 1)[1]
            self.assertEqual(body, expected, target)

    def test_every_target_valid(self):
        for t, r in self.res.items():
            self.assertEqual(r["problems"], [], t)

    def test_argument_hint_only_for_claude_code(self):
        self.assertIn("argument-hint:", self.read("claude-code", "SKILL.md"))
        for t in ("codex", "claude-ai", "universal", "skill"):
            self.assertNotIn("argument-hint", bp.split_frontmatter(self.read(t, "SKILL.md"))[0], t)

    def test_instructions_identical_across_targets(self):
        bodies = {t: bp.split_frontmatter(self.read(t, "SKILL.md"))[1] for t in bp.TARGETS}
        self.assertEqual(len(set(bodies.values())), 1)
        canon = open(os.path.join(bp.ROOT, "technical-prompt", "SKILL.md")).read()
        self.assertEqual(bodies["claude-code"], bp.split_frontmatter(canon)[1])

    def test_agents_metadata_only_where_used(self):
        for t, want in (("codex", True), ("claude-code", True), ("claude-ai", False), ("universal", False)):
            with zipfile.ZipFile(os.path.join(self.out, bp.TARGETS[t]["file"])) as z:
                self.assertEqual("technical-prompt/agents/openai.yaml" in z.namelist(), want, t)

    def test_reproducible(self):
        with tempfile.TemporaryDirectory() as t2:
            again = bp.build_all(t2, None)
        for t in self.res:
            self.assertEqual(self.res[t]["sha256"], again[t]["sha256"], t)

    def test_validator_catches_bad_archives(self):
        with tempfile.TemporaryDirectory() as d:
            bad = os.path.join(d, "bad.zip")
            with zipfile.ZipFile(bad, "w") as z:
                z.writestr("SKILL.md", "---\nname: technical-prompt\ndescription: x\nargument-hint: y\n---\nbody")
                z.writestr("technical-prompt/evals/holdout.jsonl", "{}")
            probs = bp.validate_archive(bad, "claude-ai")["problems"]
            self.assertTrue(any("root" in p for p in probs))
            self.assertTrue(any("evaluation" in p or "unexpected" in p for p in probs))


if __name__ == "__main__":
    unittest.main()
