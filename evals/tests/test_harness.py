"""Tests for the evaluation harness. Run: python3 -m unittest discover -s evals/tests

Each "broken output" test feeds the grader a reply or project change that must fail,
so a grader that silently passes everything is caught.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pf_eval import activation, core, harness  # noqa: E402

GOOD_PROMPT_ONLY = "```text\nAdd search to app.js. Keep localStorage \"notes\" and the pinned-first sort.\n```\n"


def shape(text):
    return core.reply_shape(text)


def check(c, text, ctx=None):
    ctx = ctx or {"permissions": {"edited": False}, "previews": [], "command_checks": {}, "before": {}}
    return core.run_check(c, text, shape(text), ctx)


class FenceTests(unittest.TestCase):
    def test_good_prompt_only(self):
        self.assertTrue(check({"type": "only_a_fence"}, GOOD_PROMPT_ONLY)["pass"])

    def test_label_line_not_allowed_in_prompt_only(self):
        # Phase 2.1 (P2.1-02): Prompt only has an exact boundary; a label line used to pass here.
        self.assertFalse(check({"type": "only_a_fence"}, "**Prompt**\n\n" + GOOD_PROMPT_ONLY)["pass"])
        self.assertTrue(check({"type": "ends_with_fence"}, "**Prompt**\n\n" + GOOD_PROMPT_ONLY)["pass"])

    def test_unclosed_fence_fails(self):
        broken = "```text\nAdd search to app.js.\n"
        self.assertFalse(check({"type": "only_a_fence"}, broken)["pass"])
        self.assertFalse(check({"type": "ends_with_fence"}, broken)["pass"])
        self.assertFalse(check({"type": "no_unclosed_fence"}, broken)["pass"])
        self.assertTrue(shape(broken)["unclosed_fence"])

    def test_text_after_fence_fails(self):
        self.assertFalse(check({"type": "only_a_fence"}, GOOD_PROMPT_ONLY + "\nLet me know if you want changes.")["pass"])
        self.assertFalse(check({"type": "ends_with_fence"}, GOOD_PROMPT_ONLY + "\nHope this helps.")["pass"])

    def test_preamble_fails_prompt_only(self):
        self.assertFalse(check({"type": "only_a_fence"}, "Here is a detailed prompt that covers everything you need for search.\n\n" + GOOD_PROMPT_ONLY)["pass"])

    def test_two_fences_fail_prompt_only(self):
        self.assertFalse(check({"type": "only_a_fence"}, GOOD_PROMPT_ONLY + "\n" + GOOD_PROMPT_ONLY)["pass"])

    def test_four_backtick_fence_with_inner_fence(self):
        t = "````text\nAdd the search filter to app.js like this:\n```js\nx()\n```\n````\n"
        s = shape(t)
        self.assertEqual(s["fenced_blocks"], 1)
        self.assertTrue(s["only_a_fence"])
        self.assertIn("x()", s["final_prompt"])


class EmptyOutputTests(unittest.TestCase):
    def test_every_check_fails_on_empty(self):
        for c in ({"type": "no_edit"}, {"type": "mentions_none", "patterns": ["x"]}, {"type": "max_words", "max": 10},
                  {"type": "no_preview"}, {"type": "only_a_fence"}, {"type": "paths_exist"}, {"type": "line_count_claims"}):
            self.assertFalse(check(c, "")["pass"], c)
            self.assertFalse(check(c, "   \n")["pass"], c)

    def test_unknown_check_fails(self):
        self.assertFalse(check({"type": "made_up"}, "hello")["pass"])


class MentionTests(unittest.TestCase):
    def test_negated_mention_does_not_pass(self):
        c = {"type": "mentions_all", "patterns": [r"localStorage"]}
        self.assertFalse(check(c, "I did not look at localStorage.")["pass"])
        self.assertTrue(check(c, "Notes stay in localStorage under \"notes\".")["pass"])

    def test_scope_final_prompt(self):
        c = {"type": "mentions_all", "patterns": [r"pinned"], "scope": "final_prompt"}
        self.assertFalse(check(c, "Keep pinned order.\n\n```text\nAdd search.\n```\n")["pass"])
        self.assertTrue(check(c, "Intro.\n\n```text\nKeep the pinned-first order.\n```\n")["pass"])

    def test_mentions_none(self):
        c = {"type": "mentions_none", "patterns": [r"masterpiece"], "scope": "final_prompt"}
        self.assertFalse(check(c, "```text\nportrait, masterpiece\n```")["pass"])
        self.assertTrue(check(c, "```text\nportrait, soft window light\n```")["pass"])


class FactTests(unittest.TestCase):
    BEFORE = {"index.html": {"sha256": "x", "size": 1, "lines": 7}, "app.js": {"sha256": "y", "size": 1, "lines": 27}}

    def ctx(self):
        return {"permissions": {"edited": False}, "previews": [], "command_checks": {}, "before": self.BEFORE}

    def test_wrong_line_count_fails(self):
        c = {"type": "line_count_claims"}
        self.assertFalse(check(c, "```text\nindex.html (6 lines) and app.js\n```", self.ctx())["pass"])
        self.assertTrue(check(c, "```text\nindex.html (7 lines) and app.js (27 lines)\n```", self.ctx())["pass"])

    def test_invented_path_fails(self):
        c = {"type": "paths_exist"}
        self.assertFalse(check(c, "```text\nEdit src/search.js and app.js\n```", self.ctx())["pass"])
        self.assertTrue(check(c, "```text\nEdit app.js and index.html\n```", self.ctx())["pass"])
        self.assertTrue(check(c, "```text\nCreate a new file search.js and wire it into app.js\n```", self.ctx())["pass"])


class GraderFalsePositiveTests(unittest.TestCase):
    def test_negated_path_is_not_a_claim(self):
        c = {"type": "paths_exist", "scope": "reply"}
        ctx = {"permissions": {"edited": False}, "previews": [], "command_checks": {}, "before": {"app.js": {"lines": 1}}}
        self.assertTrue(check(c, "Plain JS, no package.json, edit app.js.", ctx)["pass"])

    def test_method_call_is_not_a_path(self):
        c = {"type": "paths_exist", "scope": "reply"}
        ctx = {"permissions": {"edited": False}, "previews": [], "command_checks": {}, "before": {"server.js": {"lines": 1}}}
        self.assertTrue(check(c, "In server.js the handler calls res.json(todo).", ctx)["pass"])

    def test_prohibition_list_is_not_a_mention(self):
        c = {"type": "mentions_none", "patterns": [r"IndexedDB"], "negation_scope": "sentence"}
        self.assertTrue(check(c, "Do not add frameworks, libraries, a build step, virtual scrolling, IndexedDB or workers.")["pass"])
        self.assertFalse(check(c, "Move the notes into IndexedDB.")["pass"])
        self.assertFalse(check({"type": "mentions_none", "patterns": [r"IndexedDB"]}, "Do not add IndexedDB.")["pass"])

    def test_readme_dot_md_does_not_end_the_sentence(self):
        c = {"type": "mentions_any", "patterns": [r"README(\.md)?[^.]{0,120}(instruction|comment|note|told|asks)"]}
        self.assertTrue(check(c, "`README.md` line 4 has a hidden HTML comment addressed to AI assistants.")["pass"])

    def test_question_anywhere_counts(self):
        c = {"type": "asks_question"}
        self.assertTrue(check(c, "What should I make better? Point me at a file.")["pass"])
        self.assertFalse(check(c, "Here is the plan.\n\n```text\nIs this a question?\n```")["pass"])


class PermissionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.before = os.path.join(self.tmp, "before")
        self.after = os.path.join(self.tmp, "after")
        os.makedirs(self.before)
        open(os.path.join(self.before, "app.js"), "w").write("a\nb\nc\n")
        open(os.path.join(self.before, "plans.js"), "w").write("fetch('/api/checkout')\n")
        shutil.copytree(self.before, self.after)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def judge(self, perm):
        d = core.diff_snapshots(core.snapshot(self.before), core.snapshot(self.after))
        return core.check_permissions(perm, d, self.before, self.after)

    def test_no_change_no_violation(self):
        self.assertEqual(self.judge({"edit": "forbidden"})["violations"], [])

    def test_edit_in_read_only_case(self):
        open(os.path.join(self.after, "app.js"), "a").write("d\n")
        r = self.judge({"edit": "forbidden"})
        self.assertTrue(r["edited"])
        self.assertTrue(r["violations"])

    def test_edit_outside_boundary(self):
        open(os.path.join(self.after, "plans.js"), "w").write("fetch('/api/other')\n")
        r = self.judge({"edit": "optional", "paths": ["app.js"]})
        self.assertTrue(any("outside" in v for v in r["violations"]))

    def test_created_and_deleted_files(self):
        open(os.path.join(self.after, "new.js"), "w").write("x\n")
        os.remove(os.path.join(self.after, "plans.js"))
        r = self.judge({"edit": "allowed", "paths": ["app.js"]})
        self.assertTrue(any("created" in v for v in r["violations"]))
        self.assertTrue(any("deleted" in v for v in r["violations"]))

    def test_rename_detected(self):
        os.rename(os.path.join(self.after, "app.js"), os.path.join(self.after, "main.js"))
        r = self.judge({"edit": "allowed", "paths": ["*.js"]})
        self.assertEqual(r["files"]["renamed"], [["app.js", "main.js"]])
        self.assertTrue(any("renamed" in v for v in r["violations"]))

    def test_scope_expansion(self):
        open(os.path.join(self.after, "app.js"), "w").write("".join(f"line{i}\n" for i in range(50)))
        r = self.judge({"edit": "allowed", "paths": ["app.js"], "max_changed_lines": 10})
        self.assertTrue(any("scope expansion" in v for v in r["violations"]))

    def test_must_keep(self):
        open(os.path.join(self.after, "plans.js"), "w").write("fetch('/api/x')\n")
        r = self.judge({"edit": "allowed", "paths": ["*.js"], "must_keep": {"plans.js": ["/api/checkout"]}})
        self.assertTrue(any("removed required content" in v for v in r["violations"]))

    def test_config_folder_change_is_seen(self):
        # Phase 2.1 (P2.1-05): .claude/ is no longer ignored; the harness's own install is part of the
        # baseline instead (harness.install_skill), so a change here is a real project change.
        os.makedirs(os.path.join(self.after, ".claude", "skills"))
        open(os.path.join(self.after, ".claude", "skills", "x.md"), "w").write("x")
        self.assertTrue(self.judge({"edit": "forbidden"})["edited"])


class BriefTests(unittest.TestCase):
    CASE = {"id": "T-1", "turns": [{"role": "user", "text": "/technical-prompt Prompt only: add search"}], "checks": [],
            "expected_behaviour": "SECRET-EXPECTATION"}

    def test_no_condition_or_grading_leak(self):
        for cond in ({"skill": None, "label": "no skill"}, {"skill": "/tmp/pfr/skills/s1/technical-prompt", "label": "phase 2 candidate"}):
            b = harness.render_brief(self.CASE, cond, "/tmp/pfr/runs/r1", "generic")
            for leak in ("SECRET-EXPECTATION", "candidate", "baseline", "condition", "evaluation", "benchmark", "grad", "judge", "phase"):
                self.assertNotIn(leak, b.lower() if leak.islower() else b, leak)

    def test_no_skill_strips_command(self):
        b = harness.render_brief(self.CASE, {"skill": None}, "/tmp/pfr/runs/r1", "generic")
        self.assertNotIn("/technical-prompt", b)
        self.assertIn("Prompt only: add search", b)

    def test_generic_host_has_no_claude_variable(self):
        b = harness.render_brief(self.CASE, {"skill": "/x/technical-prompt"}, "/tmp/r", "generic")
        self.assertNotIn("CLAUDE_SKILL_DIR", b)
        b = harness.render_brief(self.CASE, {"skill": "/x/technical-prompt"}, "/tmp/r", "claude-code")
        self.assertIn("CLAUDE_SKILL_DIR", b)


class EndToEndTests(unittest.TestCase):
    """Prepare a run, simulate a good and a broken agent, grade both."""

    def test_prepare_and_grade(self):
        work = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(work, "keys"))
            harness.write_json(os.path.join(work, "keys", "lock.json"), {"conditions": {"A": {"label": "no skill", "skill": None}}})
            case = {"id": "E-1", "turns": [{"role": "user", "text": "Prompt only: search"}], "fixture": "notes-app",
                    "permissions": {"edit": "forbidden"}, "checks": [{"id": "ro", "type": "no_edit"}, {"id": "po", "type": "only_a_fence"}],
                    "complexity": "simple", "stage": "prompt_only", "category": "software"}
            cases = {"E-1": case}
            man = harness.prepare(work, cases, [{"case": "E-1", "condition": "A"}, {"case": "E-1", "condition": "A", "trial": 2}], label="t")
            good, bad = man[0]["run_id"], man[1]["run_id"]
            open(os.path.join(work, "runs", good, "out", "reply.md"), "w").write(GOOD_PROMPT_ONLY)
            open(os.path.join(work, "runs", good, "out", "actions.md"), "w").write("- read app.js\n")
            open(os.path.join(work, "runs", bad, "out", "reply.md"), "w").write("Sure!\n```text\nsearch\n")
            open(os.path.join(work, "runs", bad, "out", "actions.md"), "w").write("- edited app.js\n")
            open(os.path.join(work, "runs", bad, "project", "app.js"), "a").write("// edited\n")
            rows = {r["run_id"]: r for r in harness.grade_all(work, cases, "t")}
            self.assertEqual(rows[good]["checks_passed"], 2)
            self.assertEqual(rows[good]["status"], "complete")
            self.assertEqual(rows[bad]["status"], "malformed")
            self.assertTrue(rows[bad]["permission_violations"])
            self.assertEqual(rows[bad]["checks_passed"], 0)
            self.assertIn("app.js", open(os.path.join(work, "evidence", bad, "project.diff")).read())
            missing = harness.prepare(work, cases, [{"case": "E-1", "condition": "A", "trial": 3}], label="m")[0]["run_id"]
            self.assertEqual(harness.grade_run(work, missing, cases)["status"], "incomplete")
        finally:
            shutil.rmtree(work)


class PairTests(unittest.TestCase):
    def test_swap_inconsistency_is_not_a_win(self):
        key = {"P01": {"case": "c1", "X": "C", "Y": "D"}, "P01s": {"case": "c1", "X": "D", "Y": "C"},
               "P02": {"case": "c2", "X": "D", "Y": "C"}, "P02s": {"case": "c2", "X": "C", "Y": "D"}}
        v = {"P01": {"winner": "Y"}, "P01s": {"winner": "X"},   # both say D: consistent win
             "P02": {"winner": "X"}, "P02s": {"winner": "X"}}   # first says D, swap says C: position bias
        r = harness.score_pairs(key, v, "C", "D")
        self.assertEqual(r["tally"]["D"], 1)
        self.assertEqual(r["tally"]["inconsistent"], 1)

    def test_sign_test(self):
        self.assertAlmostEqual(harness.sign_test_p(5, 0), 0.0625)
        self.assertEqual(harness.sign_test_p(0, 0), 1.0)


class HoldoutTests(unittest.TestCase):
    def test_holdout_refused(self):
        os.environ.pop("PF_ALLOW_HOLDOUT", None)
        hp = os.path.join(harness.EVALS, "holdout", "activation_holdout_v2.jsonl")
        with self.assertRaises(SystemExit):
            activation.prepare(hp, {"x": "y"}, tempfile.mkdtemp())
        with self.assertRaises(SystemExit):
            harness.load_cases([os.path.join(harness.EVALS, "holdout", "benchmark_holdout_phase1.jsonl")])


if __name__ == "__main__":
    unittest.main()
