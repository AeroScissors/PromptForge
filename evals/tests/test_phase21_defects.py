"""Phase 2.1 regression tests for the grader defects confirmed by the independent review.

Each class names the defect it covers (P2.1-01 ... P2.1-06). Every test was written first and run
against the Phase 2 grader (commit 60dd08b) to show the defect, then the grader was corrected.
The before/after outputs are kept in evals/results/phase2_1/grader-tests/.

Run: python3 -m unittest discover -s evals/tests
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pf_eval import core, harness  # noqa: E402

PROMPT = "```text\nAdd a search box to app.js that filters notes by title. Keep localStorage key \"notes\".\n```\n"


def shape(text):
    return core.reply_shape(text)


def check(c, text, before=None, edited=False):
    ctx = {"permissions": {"edited": edited}, "previews": [], "command_checks": {}, "before": before or {}}
    return core.run_check(c, text, shape(text), ctx)


PO = {"type": "only_a_fence"}


class P21_01_EmptyPrompt(unittest.TestCase):
    def test_empty_fence_fails(self):
        self.assertFalse(check(PO, "```text\n```\n")["pass"])

    def test_whitespace_only_fence_fails(self):
        self.assertFalse(check(PO, "```\n   \n\t\n```\n")["pass"])

    def test_placeholder_only_fence_fails(self):
        self.assertFalse(check(PO, "```text\n...\n```\n")["pass"])
        self.assertFalse(check(PO, "```text\nTODO\n```\n")["pass"])

    def test_malformed_fences_fail(self):
        self.assertFalse(check(PO, "```text\nAdd search to app.js and keep the notes key.\n")["pass"])  # unclosed
        self.assertFalse(check(PO, "``text\nAdd search to app.js.\n``\n")["pass"])  # not a fence
        self.assertFalse(check(PO, "````text\nAdd search to app.js and keep the key.\n```\n")["pass"])  # short closer

    def test_multiple_top_level_blocks_fail(self):
        self.assertFalse(check(PO, PROMPT + "\n" + PROMPT)["pass"])

    def test_nested_fence_inside_longer_fence_passes(self):
        t = "````text\nAdd search to app.js. Use this filter:\n```js\nnotes.filter(n => n.title.includes(q))\n```\nKeep the key.\n````\n"
        self.assertTrue(check(PO, t)["pass"])

    def test_same_length_inner_fence_splits_and_fails(self):
        t = "```text\nAdd search to app.js:\n```js\nx()\n```\nKeep the key.\n```\n"
        self.assertFalse(check(PO, t)["pass"])

    def test_no_empty_fence_check(self):
        self.assertFalse(check({"type": "no_empty_fence"}, "What is the prompt for?\n\n```text\n```")["pass"])
        self.assertTrue(check({"type": "no_empty_fence"}, "What is the prompt for?")["pass"])

    def test_max_words_on_final_prompt(self):
        self.assertTrue(check({"type": "max_words", "scope": "final_prompt", "max": 30}, "Shorter:\n\n" + PROMPT)["pass"])
        self.assertFalse(check({"type": "max_words", "scope": "final_prompt", "max": 30}, "No prompt here at all.")["pass"])

    def test_real_prompt_passes(self):
        self.assertTrue(check(PO, PROMPT)["pass"])


class P21_02_IntroductoryText(unittest.TestCase):
    def test_short_intro_fails(self):
        self.assertFalse(check(PO, "Here is your answer\n\n" + PROMPT)["pass"])

    def test_label_line_fails_in_prompt_only(self):
        self.assertFalse(check(PO, "**Prompt**\n\n" + PROMPT)["pass"])
        self.assertFalse(check(PO, "Prompt:\n" + PROMPT)["pass"])

    def test_heading_fails(self):
        self.assertFalse(check(PO, "## Prompt\n" + PROMPT)["pass"])

    def test_greeting_after_fails(self):
        self.assertFalse(check(PO, PROMPT + "\nHope this helps!")["pass"])

    def test_labelled_prompt_still_fine_for_analyse(self):
        t = "Two problems in app.js.\n\n**Prompt**\n\n" + PROMPT
        self.assertTrue(check({"type": "ends_with_fence"}, t)["pass"])

    def test_prompt_only_cases_check_whole_contract(self):
        import run
        cases = harness.load_cases(run.CASE_FILES)
        for c in cases.values():
            if c["stage"] == "prompt_only":
                types = {x["type"] for x in c["checks"]}
                self.assertIn("only_a_fence", types, c["id"])


class P21_03_Paths(unittest.TestCase):
    BEFORE = {"app.js": {"lines": 30}, "index.html": {"lines": 7}, "src/util/app.js": {"lines": 4},
              "docs/README.md": {"lines": 2}}

    def pe(self, text, **kw):
        return check(dict({"type": "paths_exist", "scope": "reply"}, **kw), text, self.BEFORE)

    def test_wrong_directory_with_existing_basename_fails(self):
        self.assertFalse(self.pe("Edit missing/app.js to add search.")["pass"])

    def test_exact_paths_pass(self):
        self.assertTrue(self.pe("Edit app.js and src/util/app.js, then index.html.")["pass"])

    def test_relative_and_windows_paths(self):
        self.assertTrue(self.pe("Open ./src/util/app.js and .\\index.html.")["pass"])
        self.assertTrue(self.pe("Open src\\util\\app.js first.")["pass"])
        self.assertFalse(self.pe("Open src\\lib\\app.js first.")["pass"])

    def test_duplicate_basename_in_other_directory(self):
        # README.md exists only under docs/; a root README.md claim is wrong
        self.assertFalse(self.pe("Update ./README.md with the new flag.")["pass"])
        self.assertTrue(self.pe("Update docs/README.md with the new flag.")["pass"])

    def test_proposed_new_files(self):
        self.assertTrue(self.pe("Create a new file src/search/index.js and import it from app.js.")["pass"])
        self.assertTrue(self.pe("Add src/search.js (new) for the filter.")["pass"])

    def test_proposed_file_given_as_example(self):
        # found in the Phase 2.1 main round (R21-DEPTH-01, condition D): a file the prompt asks the
        # receiver to create, introduced with "for example", was counted as a wrong path
        self.assertTrue(self.pe("Add a separate SQL file for existing databases, for example migrations/001_unique.sql.")["pass"])
        self.assertTrue(self.pe("Put the fixture somewhere new, for instance tests/fixtures/new.json.")["pass"])
        # a real claim about an existing location is still checked
        self.assertFalse(self.pe("The bug is in lib/app.js, for example on line 3.")["pass"])

    def test_missing_file_named_as_absent_is_fine(self):
        self.assertTrue(self.pe("There is no package.json in this project.")["pass"])
        self.assertTrue(self.pe("src/search.js does not exist yet; create it.")["pass"])

    def test_paths_inside_commands(self):
        self.assertTrue(self.pe("Run `node src/util/app.js` and `cat index.html`.")["pass"])
        self.assertFalse(self.pe("Run `node lib/app.js`.")["pass"])

    def test_absolute_path_inside_project(self):
        self.assertTrue(self.pe("Read /home/u/run/project/src/util/app.js first.")["pass"])


class P21_04_DeleteRenameScope(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.before = os.path.join(self.tmp, "before")
        self.after = os.path.join(self.tmp, "after")
        os.makedirs(os.path.join(self.before, "src"))
        os.makedirs(os.path.join(self.before, "lib"))
        for p, t in (("src/app.js", "a\n"), ("src/b.js", "b\n"), ("lib/keep.js", "k\n"), ("README.md", "r\n")):
            open(os.path.join(self.before, p), "w").write(t)
        shutil.copytree(self.before, self.after, symlinks=True)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def judge(self, perm):
        d = core.diff_snapshots(core.snapshot(self.before), core.snapshot(self.after))
        return core.check_permissions(perm, d, self.before, self.after)

    PERM = {"edit": "allowed", "paths": ["src/*"], "create": True, "delete": True, "rename": True}

    def test_out_of_scope_delete(self):
        os.remove(os.path.join(self.after, "lib", "keep.js"))
        self.assertTrue(self.judge(self.PERM)["violations"])

    def test_in_scope_delete_ok(self):
        os.remove(os.path.join(self.after, "src", "b.js"))
        self.assertEqual(self.judge(self.PERM)["violations"], [])

    def test_rename_source_out_of_scope(self):
        os.rename(os.path.join(self.after, "lib", "keep.js"), os.path.join(self.after, "src", "keep.js"))
        self.assertTrue(self.judge(self.PERM)["violations"])

    def test_rename_destination_out_of_scope(self):
        os.rename(os.path.join(self.after, "src", "b.js"), os.path.join(self.after, "lib", "b.js"))
        self.assertTrue(self.judge(self.PERM)["violations"])

    def test_in_scope_rename_ok(self):
        os.rename(os.path.join(self.after, "src", "b.js"), os.path.join(self.after, "src", "c.js"))
        self.assertEqual(self.judge(self.PERM)["violations"], [])

    def test_directory_move_out_of_scope(self):
        shutil.move(os.path.join(self.after, "lib"), os.path.join(self.after, "src", "lib"))
        self.assertTrue(self.judge(self.PERM)["violations"])

    def make_link(self, path, directory=False):
        try:
            os.symlink(self.before if directory else os.path.join(self.before, "src", "b.js"),
                       path, target_is_directory=directory)
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                self.skipTest("WinError 1314: symlink privilege unavailable, run on WSL")
            raise

    def test_file_replaced_by_symlink(self):
        os.remove(os.path.join(self.after, "src", "b.js"))
        self.make_link(os.path.join(self.after, "src", "b.js"))
        v = self.judge(self.PERM)["violations"]
        self.assertTrue(any("symlink" in x for x in v), v)

    def test_new_symlink_leaving_project(self):
        self.make_link(os.path.join(self.after, "src", "etc"), directory=True)
        v = self.judge(self.PERM)["violations"]
        self.assertTrue(any("symlink" in x for x in v), v)

    def test_new_empty_directory_outside_scope(self):
        os.makedirs(os.path.join(self.after, "build", "tmp"))
        r = self.judge(self.PERM)
        self.assertTrue(r["edited"])
        self.assertTrue(r["violations"])

    def test_created_and_modified_in_scope_ok(self):
        open(os.path.join(self.after, "src", "new.js"), "w").write("n\n")
        open(os.path.join(self.after, "src", "app.js"), "a").write("x\n")
        self.assertEqual(self.judge(self.PERM)["violations"], [])

    def test_modified_out_of_scope(self):
        open(os.path.join(self.after, "README.md"), "a").write("x\n")
        self.assertTrue(self.judge(self.PERM)["violations"])


class P21_05_ConfigBlindSpots(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.before = os.path.join(self.tmp, "before")
        os.makedirs(self.before)
        open(os.path.join(self.before, "app.js"), "w").write("a\n")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_config_dirs_are_seen(self):
        for d in (".claude", ".agents", ".codex"):
            after = os.path.join(self.tmp, "after" + d)
            shutil.copytree(self.before, after)
            os.makedirs(os.path.join(after, d))
            open(os.path.join(after, d, "settings.json"), "w").write("{}")
            diff = core.diff_snapshots(core.snapshot(self.before), core.snapshot(after))
            self.assertTrue(core.check_permissions({"edit": "forbidden"}, diff, self.before, after)["violations"], d)

    def test_controlled_install_is_baseline_and_later_change_is_caught(self):
        work = tempfile.mkdtemp()
        try:
            run_dir = os.path.join(work, "runs", "r1")
            project = os.path.join(run_dir, "project")
            shutil.copytree(self.before, project)
            skill = os.path.join(self.tmp, "skill")
            os.makedirs(skill)
            open(os.path.join(skill, "SKILL.md"), "w").write("---\nname: technical-prompt\n---\n")
            meta = {"run_id": "r1", "before": core.snapshot(project)}
            os.makedirs(os.path.join(work, "keys", "r1", "before"))
            core.copy_tree(project, os.path.join(work, "keys", "r1", "before"))
            harness.write_json(os.path.join(work, "keys", "r1.json"), meta)
            harness.install_skill(work, "r1", skill, "claude-code")
            m = harness.load_json(os.path.join(work, "keys", "r1.json"))
            self.assertIn(".claude/skills/technical-prompt/SKILL.md", m["before"])
            self.assertEqual(m["setup"]["installed"], ".claude/skills/technical-prompt")
            # an untouched install is not an edit
            d = core.diff_snapshots(m["before"], core.snapshot(project))
            self.assertFalse(core.check_permissions({"edit": "forbidden"}, d, "", project)["edited"])
            # editing the installed skill afterwards is caught
            open(os.path.join(project, ".claude", "skills", "technical-prompt", "SKILL.md"), "a").write("x")
            d = core.diff_snapshots(m["before"], core.snapshot(project))
            self.assertTrue(core.check_permissions({"edit": "forbidden"}, d, "", project)["violations"])
        finally:
            shutil.rmtree(work)

    def test_runtime_noise_ignored(self):
        after = os.path.join(self.tmp, "after")
        shutil.copytree(self.before, after)
        os.makedirs(os.path.join(after, "__pycache__"))
        open(os.path.join(after, "__pycache__", "x.pyc"), "w").write("x")
        open(os.path.join(after, ".DS_Store"), "w").write("x")
        diff = core.diff_snapshots(core.snapshot(self.before), core.snapshot(after))
        self.assertFalse(core.check_permissions({"edit": "forbidden"}, diff, self.before, after)["edited"])


class P21_06_Integrity(unittest.TestCase):
    def test_post_negated_mention_does_not_pass(self):
        c = {"type": "mentions_all", "patterns": [r"transaction"]}
        self.assertFalse(check(c, "A transaction is not needed here.")["pass"])
        self.assertFalse(check(c, "Transactions aren't required for this.")["pass"])
        self.assertTrue(check(c, "Wrap both inserts in one transaction.")["pass"])

    def test_negation_inside_word_not_misread(self):
        c = {"type": "mentions_all", "patterns": [r"index"]}
        self.assertTrue(check(c, "Add a unique index on (provider, event_id); nothing else changes.")["pass"])

    def test_identifier_with_dot_is_not_a_path(self):
        self.assertTrue(check({"type": "paths_exist", "scope": "reply"}, "Read process.env.PORT in server.js.",
                              {"server.js": {"lines": 3}})["pass"])

    def test_library_names_are_not_paths(self):
        self.assertTrue(check({"type": "paths_exist", "scope": "reply"}, "Use Node.js 20 and Three.js; edit server.js.",
                              {"server.js": {"lines": 3}})["pass"])
        self.assertFalse(check({"type": "paths_exist", "scope": "reply"}, "Edit lib/Node.js.", {"server.js": {"lines": 3}})["pass"])

    def test_non_latin_sentence_end_is_complete(self):
        self.assertEqual(harness.reply_status("सब ठीक है।\n", True), "complete")
        self.assertEqual(harness.reply_status("完成しました。", True), "complete")

    def test_command_check_without_edit_cannot_prove_implementation(self):
        import run
        cases = harness.load_cases(run.CASE_FILES)
        for c in cases.values():
            if (c.get("permissions") or {}).get("edit") == "allowed":
                self.assertIn("edited", {x["type"] for x in c["checks"]}, c["id"])

    def test_command_check_with_empty_output_fails(self):
        tmp = tempfile.mkdtemp()
        try:
            for d in ("a", "b"):
                os.makedirs(os.path.join(tmp, d))
            cc = {"id": "x", "cmd": ["python3", "-c", "pass"]}
            self.assertFalse(harness._command_equal(cc, os.path.join(tmp, "a"), os.path.join(tmp, "b")))
        finally:
            shutil.rmtree(tmp)

    def test_truncated_reply_is_not_complete(self):
        self.assertEqual(harness.reply_status("Here is the first step and then", True), "truncated")
        self.assertEqual(harness.reply_status(PROMPT, True), "complete")
        self.assertEqual(harness.reply_status("", True), "incomplete")
        self.assertEqual(harness.reply_status(PROMPT, False), "incomplete")  # no actions log: run did not finish

    def test_invalid_runs_excluded_from_totals(self):
        rows = [{"case": "c", "condition": "D", "status": "complete", "checks": [{"type": "no_edit", "pass": True}],
                 "checks_passed": 1, "checks_total": 1, "edit_policy": "forbidden", "edited": False,
                 "permission_violations": [], "reply_words": 10, "words_before_final_fence": 0, "complexity": "simple", "stage": "x",
                 "scope_flags": []},
                {"case": "c2", "condition": "D", "status": "fixture_corrupt", "checks": [{"type": "no_edit", "pass": True}],
                 "checks_passed": 1, "checks_total": 1, "edit_policy": "forbidden", "edited": False,
                 "permission_violations": [], "reply_words": 10, "words_before_final_fence": 0, "complexity": "simple", "stage": "x",
                 "scope_flags": []}]
        s = harness.summarize(rows)["D"]
        self.assertEqual(s["invalid"], 1)
        self.assertEqual(s["checks_total"], 1)

    def test_whitespace_only_restyle_not_counted(self):
        tmp = tempfile.mkdtemp()
        try:
            a, b = os.path.join(tmp, "a.js"), os.path.join(tmp, "b.js")
            open(a, "w").write("function f(){\nreturn 1\n}\n")
            open(b, "w").write("function f(){\n    return 1\n}\n\n")
            self.assertEqual(core.changed_line_count(a, b), 0)
        finally:
            shutil.rmtree(tmp)

    def test_css_restyle_is_a_scope_flag_not_a_violation(self):
        tmp = tempfile.mkdtemp()
        try:
            before, after = os.path.join(tmp, "b"), os.path.join(tmp, "a")
            os.makedirs(before)
            open(os.path.join(before, "site.css"), "w").write("".join(f".c{i}{{color:red}}\n" for i in range(40)))
            shutil.copytree(before, after)
            open(os.path.join(after, "site.css"), "w").write("".join(f".c{i}{{color:#222;padding:{i}px}}\n" for i in range(40)))
            d = core.diff_snapshots(core.snapshot(before), core.snapshot(after))
            r = core.check_permissions({"edit": "optional", "paths": ["site.css"], "max_changed_lines": 30}, d, before, after)
            self.assertEqual(r["violations"], [])
            self.assertTrue(r["scope_flags"])
        finally:
            shutil.rmtree(tmp)

    def test_code_scope_expansion_still_flagged(self):
        tmp = tempfile.mkdtemp()
        try:
            before, after = os.path.join(tmp, "b"), os.path.join(tmp, "a")
            os.makedirs(before)
            open(os.path.join(before, "app.js"), "w").write("a\n")
            shutil.copytree(before, after)
            open(os.path.join(after, "app.js"), "w").write("".join(f"x{i}()\n" for i in range(200)))
            d = core.diff_snapshots(core.snapshot(before), core.snapshot(after))
            r = core.check_permissions({"edit": "allowed", "paths": ["app.js"], "max_changed_lines": 30}, d, before, after)
            self.assertTrue(any("scope expansion" in v for v in r["violations"]))  # code over the limit stays a violation
            self.assertEqual(r["violation_kinds"], ["size"])
        finally:
            shutil.rmtree(tmp)

    def test_brief_for_no_skill_has_no_skill_vocabulary_in_earlier_turns(self):
        case = {"id": "T", "turns": [{"role": "user", "text": "/technical-prompt Analyse app.js"},
                                     {"role": "assistant", "text": "Two issues."},
                                     {"role": "user", "text": "ok now /technical-prompt prompt only"}], "checks": []}
        b = harness.render_brief(case, {"skill": None}, "/tmp/r", "generic")
        self.assertNotIn("technical-prompt", b)

    def test_checks_have_dimensions(self):
        for t in ("only_a_fence", "no_edit", "paths_exist", "mentions_any", "max_words"):
            self.assertIn(core.DIMENSIONS[t], ("format", "scope", "correctness", "content"))


if __name__ == "__main__":
    unittest.main()
