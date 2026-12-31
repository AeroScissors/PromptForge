"""Phase 2.1.1 regression tests: release-mode packages, activation evidence, budget ledger, retry and
cross-host isolation. Mock executables and hand-written event streams only; no real host is started.

Run: python3 -m unittest discover -s evals/tests
"""
import json
import os
import shutil
import stat
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "runners"))
sys.path.insert(0, HERE)
from pf_eval import harness  # noqa: E402
import activation_evidence as ae  # noqa: E402
import budget  # noqa: E402
import claude_code  # noqa: E402
import codex  # noqa: E402
import native  # noqa: E402
import packages  # noqa: E402
import test_runners as tr  # noqa: E402

E = "55364ca6d6ac9c5cb7a89f409ba734e32681f2f2"
D = "6a8a1fca7cee843fdc634407088d6c8422695ec2"
C = "8cd25cea4c7f4e9fa0c65d4a3307aa06017f6514"
PHASE21_SUMS = os.path.join(harness.EVALS, "results", "phase2_1", "packaging", "SHA256SUMS")
# Inside the portable Native Test Kit there is no git history: tests that export the candidates from
# their commits are skipped there (the kit's own `native_eval.py kit-check` covers the shipped packages).
import subprocess as _sp  # noqa: E402
HAS_GIT = bool(shutil.which("git")) and _sp.run(["git", "-C", os.path.dirname(harness.EVALS), "cat-file", "-e", E + "^{commit}"],
                  capture_output=True).returncode == 0
needs_git = unittest.skipUnless(HAS_GIT, "needs the repository's git history (not shipped in the kit)")

EXTRA_MODES = r'''
open(os.environ["MOCK_PLAN"] + ".args", "a").write(json.dumps(args) + "\n")
if mode == "edit_fail":
    open("app.js", "a").write("// half-finished edit\n")
    open(os.path.join(os.environ["TMPDIR"], "preview.html"), "w").write("<p>stale</p>")
    if name == "codex":
        open(args[args.index("--output-last-message") + 1], "w").write("stale reply")
    print("boom", file=sys.stderr); sys.exit(2)
if mode == "nocost":
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "Done.", "session_id": "s"}))
    sys.exit(0)
if mode == "cost_fail":
    print(json.dumps({"type": "result", "subtype": "error_during_execution", "is_error": True, "result": "", "total_cost_usd": 0.3}))
    sys.exit(1)
'''


def mock_with_extra_modes():
    marker = 'open(os.environ["MOCK_PLAN"] + ".cwd", "a").write(os.getcwd() + "\\n")\n'
    assert marker in tr.MOCK
    return tr.MOCK.replace(marker, marker + EXTRA_MODES)


class Base(tr.RunnerBase):
    def setUp(self):
        super().setUp()
        for n in ("claude", "codex"):
            p = os.path.join(self.bin, n)
            open(p, "w").write(mock_with_extra_modes())
            os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC)

    def args_log(self):
        p = self.plan + ".args"
        return [json.loads(l) for l in open(p)] if os.path.exists(p) else []

    def run_claude(self, *extra, mode="source"):
        rc = claude_code.main(["--work", self.work, "--label", "t", "--execute", "--install-mode", mode, *extra])
        return rc, harness.load_json(os.path.join(self.work, "native_claude-code_t_report.json"))

    def run_codex(self, *extra, mode="source"):
        rc = codex.main(["--work", self.work, "--label", "t", "--execute", "--install-mode", mode, *extra])
        return rc, harness.load_json(os.path.join(self.work, "native_codex_t_report.json"))


# =========================================================================== section 3: packages

@needs_git
class PackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.rec = {}
        for cand, ref in (("C", C), ("D", D), ("E", E)):
            for host in ("claude-code", "codex"):
                cls.rec[(cand, host)] = packages.build_distribution(ref, host, os.path.join(cls.tmp, cand, host), cand)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def project(self):
        p = tempfile.mkdtemp(dir=self.tmp)
        return p

    def skill_md(self, rec):
        with zipfile.ZipFile(rec["path"]) as z:
            return z.read("technical-prompt/SKILL.md").decode()

    def test_e_packages_equal_phase21_distributions(self):
        sums = dict(reversed(l.split()) for l in open(PHASE21_SUMS) if l.strip())
        self.assertEqual(self.rec[("E", "claude-code")]["sha256"], sums["technical-prompt-claude-code.zip"])
        self.assertEqual(self.rec[("E", "codex")]["sha256"], sums["technical-prompt-codex.zip"])

    def test_codex_package_has_no_argument_hint_and_claude_code_keeps_it(self):
        for cand in ("C", "D", "E"):
            self.assertNotIn("argument-hint:", self.skill_md(self.rec[(cand, "codex")]))
            self.assertIn("argument-hint:", self.skill_md(self.rec[(cand, "claude-code")]))

    def test_each_candidate_keeps_its_own_instructions(self):
        e_body = self.rec[("E", "codex")]["preservation"]["skill_body_sha256"]
        d_body = self.rec[("D", "codex")]["preservation"]["skill_body_sha256"]
        self.assertNotEqual(e_body, d_body)
        for (cand, host), r in self.rec.items():
            self.assertTrue(r["preservation"]["skill_body_equal_to_source"], (cand, host))
            self.assertEqual(r["commit"], {"C": C, "D": D, "E": E}[cand])
        self.assertNotIn("references/preview.md", self.rec[("D", "codex")]["runtime_manifest"])
        self.assertIn("references/preview.md", self.rec[("E", "codex")]["runtime_manifest"])

    def test_older_candidate_compatibility_is_logged(self):
        r = self.rec[("C", "claude-code")]
        self.assertTrue(any("compatibility: removed evals/" in t for t in r["transformations"]))
        self.assertFalse(any(f.startswith("evals/") for f in r["runtime_manifest"]))
        self.assertEqual(self.rec[("D", "claude-code")]["transformations"], [])

    def test_install_matches_manifest(self):
        p = self.project()
        rec = self.rec[("E", "codex")]
        setup = packages.install_distribution(rec, p, "codex")
        self.assertEqual(setup["distribution_sha256"], rec["sha256"])
        self.assertEqual(packages.verify_installed(rec, p, "codex"), [])
        self.assertFalse(os.path.exists(os.path.join(p, ".claude")))

    def test_wrong_distribution_for_host_is_refused(self):
        with self.assertRaises(packages.DistributionError):
            packages.install_distribution(self.rec[("E", "codex")], self.project(), "claude-code")

    def test_altered_archive_is_detected(self):
        rec = dict(self.rec[("E", "codex")])
        bad = os.path.join(self.tmp, "bad.zip")
        with zipfile.ZipFile(rec["path"]) as zin, zipfile.ZipFile(bad, "w") as zout:
            for i in zin.infolist():
                data = zin.read(i)
                if i.filename == "technical-prompt/SKILL.md":
                    data = data.replace(b"name: technical-prompt", b"name: technical-prompt\nargument-hint: x")
                zout.writestr(i, data)
        with self.assertRaises(packages.DistributionError) as cm:
            packages.install_distribution(rec, self.project(), "codex", zip_path=bad)
        self.assertIn("SHA-256", str(cm.exception))

    def test_edited_manifest_is_detected(self):
        rec = json.loads(json.dumps(self.rec[("E", "codex")]))
        rec["runtime_manifest"].pop("references/preview.md")
        with self.assertRaises(packages.DistributionError):
            packages.verify_package(rec)

    def test_metadata_change_and_missing_file_after_install_are_detected(self):
        p = self.project()
        rec = self.rec[("E", "claude-code")]
        packages.install_distribution(rec, p, "claude-code")
        root = os.path.join(p, ".claude", "skills", "technical-prompt")
        s = open(os.path.join(root, "SKILL.md")).read()
        open(os.path.join(root, "SKILL.md"), "w").write(s.replace("argument-hint:", "x-hint:"))
        os.remove(os.path.join(root, "assets", "game.html"))
        open(os.path.join(root, "extra.md"), "w").write("x")
        probs = packages.verify_installed(rec, p, "claude-code")
        self.assertIn("changed file SKILL.md", probs)
        self.assertIn("missing runtime file assets/game.html", probs)
        self.assertIn("unexpected file extra.md", probs)

    def test_missing_runtime_file_in_package_fails_validation(self):
        import build_packages as bp
        rec = self.rec[("E", "codex")]
        bad = os.path.join(self.tmp, "missing.zip")
        with zipfile.ZipFile(rec["path"]) as zin, zipfile.ZipFile(bad, "w") as zout:
            for i in zin.infolist():
                if i.filename != "technical-prompt/references/preview.md":
                    zout.writestr(i, zin.read(i))
        v = bp.validate_archive(bad, "codex", sorted(rec["runtime_manifest"]))
        self.assertIn("missing runtime file references/preview.md", v["problems"])

    def test_unsafe_archive_entry_is_refused(self):
        rec = json.loads(json.dumps(self.rec[("E", "codex")]))
        bad = os.path.join(self.tmp, "unsafe.zip")
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("technical-prompt/../../evil.txt", "x")
        rec["path"] = bad
        rec["sha256"] = packages.sha256_file(bad)
        rec["runtime_manifest"] = packages.zip_manifest(bad)
        rec["runtime_manifest_sha256"] = packages.manifest_hash(rec["runtime_manifest"])
        with self.assertRaises(packages.DistributionError):
            packages.install_distribution(rec, self.project(), "codex")


@needs_git
class PackageModeBatchTests(Base):
    def setUp(self):
        super().setUp()
        lock = harness.freeze(self.work, only=["D", "E"])
        lock["conditions"]["A"] = {"label": "no skill", "skill": None}
        harness.write_json(os.path.join(self.work, "keys", "lock.json"), lock)
        self.lock = lock
        self.dists = packages.build_all(self.work, lock, ["claude-code", "codex"], ["D", "E"])

    def test_codex_run_installs_the_codex_distribution(self):
        m = harness.prepare(self.work, self.cases, [{"case": "R-FACT-01", "condition": "E", "host": "codex"}], label="t")
        self.set_plan("ok")
        rc, rep = self.run_codex(mode="package")
        st = self.status(m[0]["run_id"])
        self.assertEqual(st["status"], "ok", rep)
        self.assertEqual(st["distribution_sha256"], self.dists["E|codex"]["sha256"])
        self.assertEqual(st["execution_mode"]["install"], "package")
        installed = open(os.path.join(self.work, "runs", m[0]["run_id"], "project", ".agents", "skills", "technical-prompt",
                                      "SKILL.md")).read()
        self.assertNotIn("argument-hint:", installed.split("\n---\n", 1)[0])
        self.assertEqual(st["activation"]["verdict"], "confirmed")
        self.assertTrue(st["fixture_hash"] and st["baseline_hash"])

    def test_candidate_d_gets_d_not_e(self):
        m = harness.prepare(self.work, self.cases, [{"case": "R-FACT-01", "condition": "D", "host": "claude-code"}], label="t")
        self.set_plan("ok")
        self.run_claude(mode="package")
        st = self.status(m[0]["run_id"])
        self.assertEqual(st["distribution_sha256"], self.dists["D|claude-code"]["sha256"])
        self.assertEqual(st["candidate_commit"], D)
        self.assertFalse(os.path.exists(os.path.join(self.work, "runs", m[0]["run_id"], "project", ".claude", "skills",
                                                     "technical-prompt", "references", "preview.md")))

    def test_distribution_from_another_commit_is_refused(self):
        dists = packages.load_all(self.work)
        dists["E|codex"]["commit"] = D
        harness.write_json(os.path.join(self.work, "keys", "distributions.json"), dists)
        harness.prepare(self.work, self.cases, [{"case": "R-FACT-01", "condition": "E", "host": "codex"}], label="t")
        self.set_plan("ok")
        rc, rep = self.run_codex(mode="package")
        self.assertIn("setup failed", rep["stopped"])
        self.assertEqual(rep["executed"], 0)

    def test_missing_distribution_is_refused(self):
        os.remove(os.path.join(self.work, "keys", "distributions.json"))
        harness.prepare(self.work, self.cases, [{"case": "R-FACT-01", "condition": "E", "host": "codex"}], label="t")
        rc, rep = self.run_codex(mode="package")
        self.assertIn("no verified codex distribution", rep["stopped"])

    def test_project_drift_before_first_execution(self):
        m = harness.prepare(self.work, self.cases, [{"case": "R-FACT-01", "condition": "E", "host": "codex"}], label="t")
        codex.main(["--work", self.work, "--label", "t"])
        project = os.path.join(self.work, "runs", m[0]["run_id"], "project")
        with open(os.path.join(project, "unexpected.txt"), "w") as out:
            out.write("changed after preparation")
        self.set_plan("ok")
        _, report = self.run_codex(mode="package")
        self.assertEqual(report["executed"], 0)
        self.assertIn("project baseline changed", report["stopped"])

    def test_tampered_install_before_start_is_caught(self):
        m = harness.prepare(self.work, self.cases, [{"case": "R-FACT-01", "condition": "E", "host": "codex"}], label="t")
        codex.main(["--work", self.work, "--label", "t"])  # prepare only: installs and baselines
        p = os.path.join(self.work, "runs", m[0]["run_id"], "project", ".agents", "skills", "technical-prompt", "SKILL.md")
        open(p, "a").write("\nextra rule\n")
        self.set_plan("ok")
        rc, rep = self.run_codex(mode="package")
        self.assertIn("installed skill changed", rep["stopped"])

    def test_no_skill_condition_installs_nothing_in_package_mode(self):
        m = harness.prepare(self.work, self.cases, [{"case": "R-FACT-01", "condition": "A", "host": "codex"}], label="t")
        self.set_plan("ok")
        rc, rep = self.run_codex(mode="package")
        st = self.status(m[0]["run_id"])
        self.assertIsNone(st["distribution_sha256"])
        self.assertFalse(os.path.exists(os.path.join(self.work, "runs", m[0]["run_id"], "project", ".agents")))


# =========================================================================== section 4: Codex activation

SKILL_TEXT = "---\nname: technical-prompt\ndescription: x\n---\n\n# Technical prompt skill body line\n"


def cx(*items, completed=True):
    ev = [{"type": "thread.started"}, {"type": "turn.started"}]
    ev += list(items)
    if completed:
        ev.append({"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 1}})
    return ev


def cmd_item(iid, command, *, phase="completed", status="completed", exit_code=0, output=None, drop=()):
    item = {"id": iid, "type": "command_execution", "command": command, "status": status, "exit_code": exit_code,
            "aggregated_output": SKILL_TEXT if output is None else output}
    for k in drop:
        item.pop(k, None)
    return {"type": "item." + phase, "item": item}


def msg_item(iid, text, kind="agent_message"):
    return {"type": "item.completed", "item": {"id": iid, "type": kind, "text": text}}


def codex_act(events, message="add search", **kw):
    return ae.codex_activation(events, message=message, project="/w/p", installed=True, installed_skill_md=SKILL_TEXT, **kw)


class CodexActivationTests(unittest.TestCase):
    def test_filename_in_assistant_text(self):
        a = codex_act(cx(msg_item("m1", "I read .agents/skills/technical-prompt/SKILL.md and followed it.")))
        self.assertEqual(a["verdict"], "unverified")
        self.assertFalse(a["loading_attempted"])
        self.assertFalse(a["confirmed_successful_loading"])

    def test_filename_in_user_request(self):
        a = codex_act(cx(msg_item("u1", "please open .agents/skills/technical-prompt/SKILL.md", "user_message")),
                      message="please open .agents/skills/technical-prompt/SKILL.md")
        self.assertFalse(a["loading_attempted"])
        self.assertNotEqual(a["verdict"], "confirmed")

    def test_explicit_denial(self):
        a = codex_act(cx(msg_item("m1", "I did not read technical-prompt/SKILL.md")))
        self.assertNotEqual(a["verdict"], "confirmed")
        self.assertFalse(a["confirmed_resource_access"])

    def test_failed_file_access(self):
        a = codex_act(cx(cmd_item("c1", "bash -lc 'cat .agents/skills/technical-prompt/SKILL.md'", status="failed",
                                  exit_code=1, output="cat: No such file or directory")))
        self.assertEqual(a["verdict"], "failed")
        self.assertTrue(a["failed_activation"])
        self.assertTrue(a["loading_attempted"])

    def test_declined_file_access(self):
        a = codex_act(cx(cmd_item("c1", "cat .agents/skills/technical-prompt/SKILL.md", status="declined", exit_code=None, output="")))
        self.assertEqual(a["verdict"], "failed")

    def test_successful_file_access(self):
        a = codex_act(cx(cmd_item("c1", ["bash", "-lc", "sed -n '1,200p' /w/p/.agents/skills/technical-prompt/SKILL.md"])))
        self.assertEqual(a["verdict"], "confirmed")
        self.assertTrue(a["confirmed_successful_loading"])
        self.assertTrue(a["confirmed_resource_access"])

    def test_success_without_the_installed_content_is_not_confirmed(self):
        a = codex_act(cx(cmd_item("c1", "cat .agents/skills/technical-prompt/SKILL.md", output="something else entirely")))
        self.assertEqual(a["verdict"], "unverified")

    def test_unrelated_skill_access(self):
        a = codex_act(cx(cmd_item("c1", "cat .agents/skills/pdf/SKILL.md", output="---\nname: pdf\n---\n")))
        self.assertNotEqual(a["verdict"], "confirmed")
        self.assertFalse(a["loading_attempted"])
        self.assertEqual(a["other_skill_access"][0]["skill"], "pdf")

    def test_echoed_command_is_not_a_read(self):
        a = codex_act(cx(cmd_item("c1", "echo .agents/skills/technical-prompt/SKILL.md",
                                  output=".agents/skills/technical-prompt/SKILL.md")))
        self.assertFalse(a["loading_attempted"])

    def test_error_event_naming_the_file_is_not_evidence(self):
        a = codex_act([{"type": "error", "message": "could not read .agents/skills/technical-prompt/SKILL.md"},
                       {"type": "turn.failed"}])
        self.assertFalse(a["loading_attempted"])
        self.assertEqual(a["verdict"], "unverified")

    def test_ambiguous_stream(self):
        ev = cx(cmd_item("c1", "cat .agents/skills/technical-prompt/SKILL.md", phase="started", status="in_progress",
                         drop=("exit_code", "aggregated_output")), completed=False)
        a = codex_act(ev, unparsed_lines=2)
        self.assertEqual(a["verdict"], "unverified")
        self.assertEqual(a["stream_quality"], "degraded")
        self.assertFalse(a["no_loading_event_observed"])

    def test_missing_event_metadata(self):
        a = codex_act(cx(cmd_item("c1", "cat .agents/skills/technical-prompt/SKILL.md", drop=("exit_code", "aggregated_output", "status"))))
        self.assertEqual(a["verdict"], "unverified")
        self.assertEqual(a["loading_attempts"][0]["outcome"], "unknown")
        b = codex_act([{"item": {"id": "x"}}, {"type": "item.completed"}])
        self.assertEqual(b["stream_quality"], "degraded")

    def test_explicit_invocation_without_loading_event(self):
        a = codex_act(cx(msg_item("m1", "Here is your prompt.")), message="$technical-prompt Prompt only: add search")
        self.assertTrue(a["explicit_invocation_requested"])
        self.assertEqual(a["verdict"], "unverified")
        self.assertTrue(a["no_loading_event_observed"])

    def test_resource_read_is_access_not_loading(self):
        a = codex_act(cx(cmd_item("c1", "cat .agents/skills/technical-prompt/references/preview.md", output="# Building")))
        self.assertTrue(a["confirmed_resource_access"])
        self.assertFalse(a["confirmed_successful_loading"])

    def test_camel_case_aliases(self):
        a = codex_act(cx({"type": "item.completed", "item": {"id": "c1", "type": "commandExecution",
                                                             "command": "cat .agents/skills/technical-prompt/SKILL.md",
                                                             "status": "completed", "exitCode": 0, "aggregatedOutput": SKILL_TEXT}}))
        self.assertEqual(a["verdict"], "confirmed")

    def test_windows_powershell_read(self):
        a = ae.codex_activation(cx(cmd_item("c1", "pwsh -Command Get-Content C:\\w\\p\\.agents\\skills\\technical-prompt\\SKILL.md")),
                                message="x", project="C:\\w\\p", installed=True, installed_skill_md=SKILL_TEXT)
        self.assertEqual(a["verdict"], "confirmed")


# =========================================================================== section 5: Claude Code activation

def cc_skill(tid, name, *, result="Launching skill", is_error=False, with_result=True, key="skill"):
    ev = [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": tid, "name": "Skill", "input": {key: name}}]}}]
    if with_result:
        ev.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": tid, "is_error": is_error,
                                                            "content": result}]}})
    return ev


def cc(*parts, init=None):
    ev = [init or {"type": "system", "subtype": "init", "model": "m"}]
    for p in parts:
        ev += p
    ev.append({"type": "result", "subtype": "success", "is_error": False, "result": "ok", "total_cost_usd": 0.1})
    return ev


def cc_act(events, message="add search"):
    return ae.claude_activation(events, message=message, project="/w/p", installed=True, installed_skill_md=SKILL_TEXT)


class ClaudeActivationTests(unittest.TestCase):
    def test_unrelated_pdf_skill_is_not_counted(self):
        a = cc_act(cc(cc_skill("t1", "pdf")))
        self.assertEqual(a["skill_calls_all"], 1)
        self.assertEqual(a["skill_calls_target"], 0)
        self.assertEqual(a["skill_calls_other"], ["pdf"])
        self.assertNotEqual(a["verdict"], "confirmed")

    def test_target_skill_success(self):
        a = cc_act(cc(cc_skill("t1", "technical-prompt")))
        self.assertEqual(a["verdict"], "confirmed")
        self.assertEqual(a["skill_calls_target"], 1)

    def test_target_skill_failed(self):
        a = cc_act(cc(cc_skill("t1", "technical-prompt", is_error=True, result="Unknown skill")))
        self.assertEqual(a["verdict"], "failed")

    def test_unknown_outcome(self):
        a = cc_act(cc(cc_skill("t1", "technical-prompt", with_result=False)))
        self.assertEqual(a["verdict"], "unverified")
        self.assertEqual(a["loading_attempts"][0]["outcome"], "unknown")

    def test_loosely_matching_names_are_other_skills(self):
        for name in ("technical-prompt-v2", "my-technical-prompt", "acme:technical-prompt", "technical_prompt"):
            with self.subTest(name=name):
                a = cc_act(cc(cc_skill("t1", name)))
                self.assertEqual(a["skill_calls_target"], 0)
                self.assertNotEqual(a["verdict"], "confirmed")

    def test_documented_variations_match(self):
        for name, key in (("/technical-prompt", "skill"), ("technical-prompt", "command"), ("technical-prompt Analyse", "skill")):
            with self.subTest(name=name, key=key):
                self.assertEqual(cc_act(cc(cc_skill("t1", name, key=key)))["skill_calls_target"], 1)

    def test_mixed_calls_are_attributed_separately(self):
        a = cc_act(cc(cc_skill("t1", "pdf"), cc_skill("t2", "technical-prompt", is_error=True), cc_skill("t3", "technical-prompt")))
        self.assertEqual((a["skill_calls_all"], a["skill_calls_target"]), (3, 2))
        self.assertEqual(a["verdict"], "confirmed")

    def test_read_of_skill_file(self):
        ev = [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "r1", "name": "Read",
                                                             "input": {"file_path": "/w/p/.claude/skills/technical-prompt/SKILL.md"}}]}},
              {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "r1",
                                                        "content": [{"type": "text", "text": "1\t---\n2\tname: technical-prompt"}]}]}}]
        self.assertEqual(cc_act(cc(ev))["verdict"], "confirmed")

    def test_assistant_text_mentioning_the_skill(self):
        ev = [{"type": "assistant", "message": {"content": [{"type": "text", "text": "I used the technical-prompt skill (SKILL.md)."}]}}]
        a = cc_act(cc(ev))
        self.assertFalse(a["loading_attempted"])
        self.assertEqual(a["verdict"], "unverified")

    def test_slash_command_without_tool_event_is_unverified(self):
        a = cc_act(cc(), message="/technical-prompt Prompt only: add search")
        self.assertTrue(a["explicit_invocation_requested"])
        self.assertEqual(a["invocation_mechanism"], "slash-command")
        self.assertEqual(a["verdict"], "unverified")
        self.assertTrue(any("expands the skill" in n for n in a["notes"]))

    def test_host_skill_list(self):
        init = {"type": "system", "subtype": "init", "model": "m", "skills": ["pdf", "technical-prompt"]}
        self.assertTrue(cc_act(cc(init=init))["host_lists_skill"])
        self.assertIsNone(cc_act(cc())["host_lists_skill"])

    def test_multi_turn_explicit_command_goes_first_for_claude_code(self):
        cases = native.native_cases()
        msg = native.message_for(cases["SE-06"], True, "/", command_first=True)
        self.assertTrue(msg.startswith("/technical-prompt"))
        self.assertIn("Me earlier:", msg)
        self.assertEqual(cc_act(cc(), message=msg)["invocation_mechanism"], "slash-command")
        self.assertTrue(native.message_for(cases["SE-06"], True, "$").startswith("Me earlier:"))
        self.assertNotIn("technical-prompt", native.message_for(cases["SE-06"], False, "/", command_first=True))

    def test_raw_evidence_is_kept(self):
        a = cc_act(cc(cc_skill("t1", "pdf")))
        self.assertEqual(a["skill_calls"][0]["tool_use_id"], "t1")


# =========================================================================== section 6: budget

class LedgerUnitTests(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.work)

    def led(self, **kw):
        return budget.Ledger.open(self.work, "claude-code", **kw)

    def test_remaining_smaller_than_per_run_cap(self):
        lg = self.led(total_usd=1.0, per_run_usd=0.5)
        e = lg.reserve("r1", 1, 0.5, True)
        lg.settle(e, status="ok", cost_usd=0.7)
        ok, cap, _ = lg.can_start(cost_observable=True, host_caps_runs=True)
        self.assertTrue(ok)
        self.assertAlmostEqual(cap, 0.3)

    def test_exhausted(self):
        lg = self.led(total_usd=0.5)
        lg.settle(lg.reserve("r1", 1, 0.5, True), status="ok", cost_usd=0.48)
        ok, _, why = lg.can_start(cost_observable=True, host_caps_runs=True)
        self.assertFalse(ok)
        self.assertIn("exhausted", why)

    def test_unknown_cost_blocks_usd_limited_runs(self):
        lg = self.led(total_usd=5)
        lg.settle(lg.reserve("r1", 1, 5, True), status="ok", cost_usd=None)
        ok, _, why = lg.can_start(cost_observable=True, host_caps_runs=True)
        self.assertFalse(ok)
        self.assertIn("cost evidence unavailable", why)
        lg.reconcile("r1", 1, 0.2, "read from the console")
        self.assertTrue(lg.can_start(cost_observable=True, host_caps_runs=True)[0])

    def test_interrupted_reservation_counts_as_spent(self):
        lg = self.led(total_usd=1.0, per_run_usd=0.4)
        lg.reserve("r1", 1, 0.4, True)  # the runner dies here
        lg2 = self.led()
        self.assertAlmostEqual(lg2.spent_usd(), 0.4)
        self.assertEqual(len(lg2.open_reservations()), 1)
        self.assertAlmostEqual(lg2.can_start(cost_observable=True, host_caps_runs=True)[1], 0.4)

    def test_restart_cannot_raise_limits_silently(self):
        self.led(total_usd=1.0)
        with self.assertRaises(budget.BudgetError):
            self.led(total_usd=5.0)
        self.assertEqual(self.led(total_usd=0.5).limits["total_usd"], 0.5)  # lowering is allowed
        self.assertEqual(self.led(total_usd=5.0, change_limits=True).limits["total_usd"], 5.0)
        self.assertEqual(len(self.led().data["limit_history"]), 2)

    def test_missing_host_support(self):
        lg = self.led(total_usd=1.0)
        self.assertIn("no per-run budget flag", lg.can_start(cost_observable=True, host_caps_runs=False)[2])
        self.assertIn("reports no monetary cost", lg.can_start(cost_observable=False, host_caps_runs=False)[2])

    def test_run_count_limit_for_cost_free_host(self):
        lg = budget.Ledger.open(self.work, "codex", total_runs=2)
        for i in range(2):
            lg.settle(lg.reserve(f"r{i}", 1, None, False), status="ok", cost_usd=None)
        ok, _, why = lg.can_start(cost_observable=False, host_caps_runs=False)
        self.assertFalse(ok)
        self.assertIn("total run limit", why)
        self.assertEqual(lg.summary()["entries_by_cost_kind"], {"not_reported_by_host": 2})

    def test_cost_kinds(self):
        lg = self.led(billing="subscription")
        e = lg.settle(lg.reserve("r", 1, None, True), status="ok", cost_usd=0.1)
        self.assertEqual(e["cost_kind"], "estimated_usd_subscription_usage")


class BudgetBatchTests(Base):
    def test_budget_exhausted_before_execution(self):
        self.prepare(2)
        lg = budget.Ledger.open(self.work, "claude-code", total_usd=0.5)
        lg.settle(lg.reserve("earlier", 1, 0.5, True), status="ok", cost_usd=0.5)
        self.set_plan("ok", "ok")
        rc, rep = self.run_claude("--max-budget-usd", "0.4")
        self.assertEqual(rep["executed"], 0)
        self.assertIn("exhausted", rep["stopped"])

    def test_per_run_cap_is_cut_to_the_remaining_budget(self):
        self.prepare(3)
        self.set_plan("ok", "ok", "ok")
        rc, rep = self.run_claude("--max-budget-usd", "0.5", "--max-total-usd", "0.7")
        caps = [a[a.index("--max-budget-usd") + 1] for a in self.args_log()]
        self.assertEqual(caps, ["0.5", "0.3"])  # mock reports 0.4 per run
        self.assertEqual(rep["executed"], 2)
        self.assertIn("exhausted", rep["stopped"])

    def test_unknown_cost_stops_safely(self):
        self.prepare(3)
        self.set_plan("nocost", "ok", "ok")
        rc, rep = self.run_claude("--max-budget-usd", "0.5", "--max-total-usd", "5")
        self.assertEqual(rep["executed"], 1)
        self.assertIn("cost evidence unavailable", rep["stopped"])
        rc, rep = self.run_claude()  # a restart keeps the limits and still refuses
        self.assertIn("cost evidence unavailable", rep["stopped"])

    def test_failed_run_that_consumed_budget_is_counted(self):
        self.prepare(2)
        self.set_plan("cost_fail", "ok")
        rc, rep = self.run_claude("--max-budget-usd", "0.5", "--max-total-usd", "1")
        lg = budget.Ledger.open(self.work, "claude-code")
        self.assertAlmostEqual(lg.spent_usd(), 0.7)

    def test_restarted_batch_continues_from_the_ledger(self):
        self.prepare(4)
        self.set_plan("ok", "ok", "ok", "ok")
        self.run_claude("--max-budget-usd", "0.4", "--max-total-usd", "1.0", "--max-runs", "1")
        rc, rep = self.run_claude("--max-runs", "5")  # no limits given: the recorded ones still apply
        self.assertEqual(rep["executed"], 2)  # caps 0.4 then 0.2 (what was left); the mock overspends to 1.2
        self.assertIn("exhausted", rep["stopped"])
        self.assertEqual(budget.Ledger.open(self.work, "claude-code").runs_started(), 3)
        rc = claude_code.main(["--work", self.work, "--label", "t", "--execute", "--install-mode", "source",
                               "--max-total-usd", "3"])
        self.assertEqual(rc, 1)  # raising the total needs --change-limits
        self.assertEqual(budget.Ledger.open(self.work, "claude-code").limits["total_usd"], 1.0)

    def test_missing_budget_flag_refuses_usd_limit(self):
        open(os.environ["MOCK_HELP_CLAUDE"], "w").write(tr.CLAUDE_HELP.replace("  --max-budget-usd <n>\n", ""))
        self.prepare(1)
        self.set_plan("ok")
        rc, rep = self.run_claude("--max-total-usd", "1")
        self.assertEqual(rep["executed"], 0)
        self.assertIn("no per-run budget flag", rep["stopped"])

    def test_codex_refuses_usd_limit(self):
        self.prepare(1, host="codex")
        self.set_plan("ok")
        rc, rep = self.run_codex("--max-total-usd", "1")
        self.assertIn("preflight", rep["stopped"])
        self.assertEqual(rep["executed"], 0)

    def test_retry_accounting(self):
        m = self.prepare(1)
        self.set_plan("nonzero", "nonzero", "ok")
        self.run_claude()
        self.run_claude("--retry-failed")
        rc, rep = self.run_claude("--retry-failed")  # third attempt refused at --max-attempts 2
        lg = budget.Ledger.open(self.work, "claude-code")
        self.assertEqual(lg.attempts_for(m[0]["run_id"]), 2)
        self.assertIn("max-attempts", json.dumps(rep["runs"]))
        self.assertEqual(self.status(m[0]["run_id"])["attempt"], 2)


# =========================================================================== section 7: retry and cross-host isolation

class IsolationTests(Base):
    def test_retry_rebuilds_project_and_preserves_failed_evidence(self):
        m = self.prepare(1)
        rid = m[0]["run_id"]
        run = os.path.join(self.work, "runs", rid)
        original = open(os.path.join(run, "project", "app.js")).read()
        self.set_plan("edit_fail", "ok")
        self.run_claude()
        self.assertIn("half-finished", open(os.path.join(run, "project", "app.js")).read())
        rc, rep = self.run_claude("--retry-failed")
        self.assertEqual(self.status(rid)["status"], "ok")
        self.assertEqual(open(os.path.join(run, "project", "app.js")).read(), original)
        self.assertFalse(os.path.exists(os.path.join(run, "scratch", "preview.html")))
        self.assertIn("half-finished", open(os.path.join(run, "attempts", "1", "project", "app.js")).read())
        self.assertTrue(os.path.exists(os.path.join(run, "attempts", "1", "scratch", "preview.html")))
        self.assertEqual(harness.load_json(os.path.join(run, "attempts", "1", "out", "status.json"))["status"], "exit_nonzero")
        st = self.status(rid)
        self.assertEqual(st["retry"]["archived_attempt"], 1)
        self.assertFalse(st["permission_check"]["edited"])
        row = harness.grade_run(self.work, rid, self.cases)
        self.assertFalse(row["edited"])

    def test_codex_retry_clears_stale_reply(self):
        m = self.prepare(1, host="codex")
        rid = m[0]["run_id"]
        self.set_plan("edit_fail", "failed")
        self.run_codex()
        self.run_codex("--retry-failed")
        self.assertFalse(os.path.exists(os.path.join(self.work, "runs", rid, "out", "reply.md")))
        self.assertFalse(os.path.exists(os.path.join(self.work, "runs", rid, "out", "last_message.txt")))

    def test_successful_result_is_never_overwritten(self):
        m = self.prepare(1)
        self.set_plan("ok", "edit_fail")
        self.run_claude()
        reply = open(os.path.join(self.work, "runs", m[0]["run_id"], "out", "reply.md")).read()
        rc, rep = self.run_claude("--retry-failed")
        self.assertEqual(rep["executed"], 0)
        self.assertEqual(open(os.path.join(self.work, "runs", m[0]["run_id"], "out", "reply.md")).read(), reply)

    def test_changed_fixture_stops_the_retry(self):
        m = self.prepare(1)
        rid = m[0]["run_id"]
        self.set_plan("nonzero")
        self.run_claude()
        meta_p = os.path.join(self.work, "keys", rid + ".json")
        meta = harness.load_json(meta_p)
        meta["fixture_hash"] = "0" * 64
        harness.write_json(meta_p, meta)
        rc, rep = self.run_claude("--retry-failed")
        self.assertIn("retry rebuild failed", rep["stopped"])

    def test_claude_preparation_is_not_run_by_codex(self):
        m = self.prepare(1, host="claude-code")
        self.set_plan("ok")
        rc, rep = self.run_codex()
        self.assertEqual(rep["executed"], 0)
        self.assertEqual(rep["runs"][0]["status"], "host_mismatch")
        self.assertFalse(os.path.exists(os.path.join(self.work, "runs", m[0]["run_id"], "project", ".agents")))

    def test_installed_for_another_host_is_refused(self):
        m = self.prepare(1, host="codex")
        claude_code.main(["--work", self.work, "--label", "t", "--install-mode", "source"])  # host mismatch: no install
        meta = harness.load_json(os.path.join(self.work, "keys", m[0]["run_id"] + ".json"))
        self.assertNotIn("setup", meta)
        meta["setup"] = {"host": "claude-code", "mode": "source"}
        harness.write_json(os.path.join(self.work, "keys", m[0]["run_id"] + ".json"), meta)
        self.set_plan("ok")
        rc, rep = self.run_codex()
        self.assertEqual(rep["runs"][0]["status"], "host_mismatch")

    def test_install_mode_cannot_change_between_attempts(self):
        self.prepare(1)
        self.set_plan("nonzero", "ok")
        self.run_claude()
        rc, rep = self.run_claude("--retry-failed", mode="package")
        self.assertIn("source mode, not package", rep["stopped"])

    def test_status_records_identity(self):
        open(os.environ["MOCK_HELP_CLAUDE"], "w").write(tr.CLAUDE_HELP + "  --model <model>\n")
        m = self.prepare(1)
        self.set_plan("ok")
        self.run_claude("--model", "some-model")
        st = self.status(m[0]["run_id"])
        for k in ("case", "attempt", "host_requested", "host_actual", "candidate_commit", "fixture_hash", "execution_mode",
                  "status", "activation", "permission_check", "usage", "seconds", "model_requested", "model_reported",
                  "cost_kind", "distribution_sha256", "runtime_manifest_sha256", "baseline_hash"):
            self.assertIn(k, st)
        self.assertEqual(st["model_requested"], "some-model")
        self.assertIn("--model", self.args_log()[0])

    def test_model_flag_missing_stops_preflight(self):
        self.prepare(1)
        rc, rep = self.run_claude("--model", "some-model")
        self.assertIn("does not list --model", rep["stopped"])


if __name__ == "__main__":
    unittest.main()


# =========================================================================== sections 9 and 10: plan and command line

import native_eval  # noqa: E402
import build_native_plan  # noqa: E402


@unittest.skipUnless(HAS_GIT or native_eval.in_kit(), "needs a clone or the portable kit")
class PlanTests(unittest.TestCase):
    def test_plan_is_current_and_matches_datasets(self):
        self.assertEqual(build_native_plan.main(["--check"]), 0)
        plan = json.load(open(build_native_plan.os.path.join(build_native_plan.OUT_DIR, "native_plan.json")))
        act = harness.load_jsonl(os.path.join(harness.EVALS, "activation", "dev.jsonl"))
        self.assertEqual(plan["datasets"]["activation_dev"]["queries"], len(act) == 100 and 100)
        self.assertEqual(len(plan["activation_positive"]) + len(plan["activation_negative"]), 100)
        cases = harness.load_cases(native._case_files())
        self.assertEqual(plan["datasets"]["cases_total"], len(cases))
        known = set(cases) | {q["id"] for q in act}
        for st in plan["stages"]:
            self.assertTrue(set(st["ids"]) <= known, st["name"])
            self.assertEqual(st["runs_per_host"], len(st["ids"]) * len(plan["candidates"]) * st["trials"])
        self.assertEqual(len(plan["smoke_suite"]), 10)
        self.assertEqual(plan["packages"]["E|codex"]["sha256"],
                         dict(reversed(l.split()) for l in open(PHASE21_SUMS) if l.strip())["technical-prompt-codex.zip"])
        self.assertFalse(any("holdout" in f for f in plan["datasets"]["cases"]))

    def test_documentation_states_the_dataset_counts(self):
        repo = os.path.dirname(harness.EVALS)
        for rel in ("reports/phase2_1_1/PHASE_2_1_1_NATIVE_SMOKE_TEST_PLAN.md", "reports/phase2_1/PHASE_2_1_NATIVE_VALIDATION_PLAN.md"):
            p = os.path.join(repo, rel)
            if not os.path.exists(p):
                self.skipTest(f"{rel} not written yet")
            text = open(p, encoding="utf-8").read()
            self.assertNotIn("The 50-query dev activation set", text, rel)
            self.assertRegex(text, r"\b100(-query| queries| development activation)", rel)


@unittest.skipUnless(HAS_GIT or native_eval.in_kit(), "needs git history or the kit's candidate sources")
class CommandLineTests(Base):
    def check_pilot(self, host):
        work = os.path.join(self.tmp, "portable")
        invoke = native_eval.main
        self.assertEqual(invoke(["packages", "--work",work]),0)
        common = ["--work",work,"--host",host,"--label","smoke"]
        self.assertEqual(invoke(["prepare"]+common),0)
        self.assertEqual(invoke(["run"] + common), 0)
        base = ["run"]+common+["--execute"]
        early = ["--max-total-runs","2"]
        later = ["--max-total-runs","20"]
        if host=="claude-code":
            early += ["--max-budget-usd","0.50","--max-total-usd","1","--billing","subscription"]
            later += ["--max-budget-usd","0.50","--max-total-usd","10","--billing","subscription"]
        with self.assertRaises(SystemExit):
            invoke(base+["--after-pilot"]+later)
        self.set_plan(*["ok"] * 20)
        report=os.path.join(work,f"native_{host}_smoke_report.json")
        self.assertEqual(invoke(base+["--pilot"]+early),0)
        r=harness.load_json(report)
        self.assertEqual(r["executed"],1)
        self.assertEqual(r["runs"][0]["case"],"R-HELP-01")
        self.assertEqual(harness.load_json(os.path.join(work,"keys",r["runs"][0]["run_id"]+".json"))["condition"],"E")
        with self.assertRaises(SystemExit):
            invoke(base+["--after-pilot","--change-limits"]+later)
        from review_gate import digest
        from pathlib import Path
        rid = r["runs"][0]["run_id"]
        out = Path(work) / "runs" / rid / "out"
        state = [harness.load_json(str(out / "status.json")), harness.grade_run(work, rid, native.native_cases()),
                 harness.load_json(os.path.join(work, "ledger", host + ".json")),
                 harness.load_json(str(out / "activation.json")), (out / "host_stderr.txt").read_text()]
        receipt = os.path.join(work, "review.json")
        harness.write_json(receipt, dict(approved=True, metadata_accepted=True, run_id=rid, evidence=digest(state)))
        self.assertEqual(invoke(base+["--after-pilot","--change-limits","--review-file",receipt]+later),0)
        r=harness.load_json(report)
        self.assertEqual((r["executed"],r["skipped_ok"]),(19,1))

    def test_claude_pilot_and_continue(self):
        self.check_pilot("claude-code")

    def test_codex_pilot_and_continue(self):
        self.check_pilot("codex")

    def test_full_smoke_flow_with_mocks(self):
        work = os.path.join(self.tmp, "w")
        self.assertEqual(native_eval.main(["packages", "--work", work]), 0)
        self.assertEqual(native_eval.main(["prepare", "--work", work, "--host", "codex", "--suite", "smoke", "--label", "s"]), 0)
        self.assertEqual(native_eval.main(["prepare", "--work", work, "--host", "codex", "--suite", "smoke", "--label", "s"]), 1)
        self.set_plan(*["ok"] * 20)
        with self.assertRaises(SystemExit):
            native_eval.main(["run", "--work", work, "--host", "codex", "--label", "s", "--execute", "--max-total-runs", "25"])
        # Exercise the low-level mock transport separately from the wrapper's approval gate.
        rc = codex.main(["--work", work, "--label", "s", "--execute", "--max-total-runs", "25"])
        rep = harness.load_json(os.path.join(work, "native_codex_s_report.json"))
        self.assertEqual(rep["executed"], 20, rep.get("stopped"))
        res = os.path.join(self.tmp, "res")
        self.assertEqual(native_eval.main(["grade", "--work", work, "--label", "s", "--out", res]), 0)
        act = harness.load_json(os.path.join(res, "activation.json"))
        self.assertEqual(set(act), {"D", "E"})
        self.assertEqual(act["E"]["should_not_load"]["runs"], 1)
        z = os.path.join(self.tmp, "ev.zip")
        self.assertEqual(native_eval.main(["collect", "--work", work, "--out", z, "--results", res]), 0)
        names = zipfile.ZipFile(z).namelist()
        self.assertTrue(any(n.endswith("status.json") for n in names))
        self.assertFalse(any("/project/" in n for n in names))
        self.assertEqual(native_eval.main(["cleanup", "--work", work, "--projects"]), 1)  # needs --yes
        self.assertEqual(native_eval.main(["cleanup", "--work", work, "--projects", "--yes"]), 0)
        self.assertTrue(os.path.exists(os.path.join(work, "keys", "lock.json")))
        self.assertEqual(native_eval.main(["cleanup", "--work", self.tmp, "--yes"]), 1)  # not a work folder

    def test_single_case(self):
        work = os.path.join(self.tmp, "w")
        native_eval.main(["packages", "--work", work, "--candidates", "E", "--hosts", "claude-code"])
        self.assertEqual(native_eval.main(["prepare", "--work", work, "--host", "claude-code", "--cases", "R-HELP-01",
                                           "--candidates", "E", "--label", "one"]), 0)
        self.set_plan("ok")
        native_eval.main(["run", "--work", work, "--host", "claude-code", "--label", "one", "--execute"])
        rep = harness.load_json(os.path.join(work, "native_claude-code_one_report.json"))
        self.assertEqual(rep["executed"], 1)

    @needs_git
    def test_verify_frozen(self):
        self.assertEqual(native_eval.main(["verify-frozen"]), 0)
