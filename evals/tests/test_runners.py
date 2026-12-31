"""Native runner tests with mock `claude` and `codex` executables. No real host is started.

Run: python3 -m unittest discover -s evals/tests
"""
import json
import os
import shutil
import stat
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "runners"))
from pf_eval import core, harness  # noqa: E402
import claude_code  # noqa: E402
import codex  # noqa: E402

MOCK = r'''#!/usr/bin/env python3
import json, os, sys, time
args = sys.argv[1:]
name = os.path.basename(sys.argv[0])
helptext = open(os.environ["MOCK_HELP_" + name.upper()]).read()
if args[:1] == ["--version"]:
    print(name + " 9.9.9-mock"); sys.exit(0)
if "--help" in args:
    print(helptext); sys.exit(0)
plan = open(os.environ["MOCK_PLAN"]).read().split()
ctr = os.environ["MOCK_PLAN"] + ".n"
n = int(open(ctr).read()) if os.path.exists(ctr) else 0
open(ctr, "w").write(str(n + 1))
mode = plan[n] if n < len(plan) else "ok"
open(os.environ["MOCK_PLAN"] + ".cwd", "a").write(os.getcwd() + "\n")
reply = "```text\nAdd a search box to app.js that filters notes by title and keeps localStorage notes.\n```"
if any("technical-prompt help" in arg.lower() for arg in args):
    reply = "\n".join("$technical-prompt " + stage + " sample." for stage in
                      ["Analyse", "Preview", "Prompt only", "Implement", "Export skill"])
if name == "claude":
    if mode == "ok" or mode == "edit_skill":
        if mode == "edit_skill":
            open(".claude/skills/technical-prompt/SKILL.md", "a").write("tampered\n")
        print(json.dumps({"type": "system", "subtype": "init", "model": "mock-model"}))
        print(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "tu1", "name": "Skill",
                                                                       "input": {"skill": "technical-prompt"}}]}}))
        print(json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "tu1",
                                                                  "content": "Launching skill: technical-prompt"}]}}))
        print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": reply, "total_cost_usd": 0.4,
                          "session_id": "s1", "num_turns": 3, "usage": {"output_tokens": 50}}))
    elif mode == "nonzero":
        print("boom", file=sys.stderr); sys.exit(2)
    elif mode == "auth":
        print("Invalid API key · Please run /login", file=sys.stderr); sys.exit(1)
    elif mode == "rate":
        print("API Error: 429 rate_limit_error", file=sys.stderr); sys.exit(1)
    elif mode == "budget":
        print(json.dumps({"type": "result", "subtype": "error_max_budget_usd", "is_error": True, "result": "", "total_cost_usd": 0.5}))
    elif mode == "malformed":
        print("{not json")
    elif mode == "empty":
        print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "  ", "total_cost_usd": 0.1}))
    elif mode == "sleep":
        time.sleep(5)
else:
    out = args[args.index("--output-last-message") + 1]
    if mode == "ok":
        print(json.dumps({"type": "thread.started"}))
        body = open(".agents/skills/technical-prompt/SKILL.md").read() if os.path.exists(".agents/skills/technical-prompt/SKILL.md") else ""
        print(json.dumps({"type": "item.started", "item": {"id": "i1", "type": "command_execution",
                          "command": "bash -lc 'cat .agents/skills/technical-prompt/SKILL.md'", "status": "in_progress"}}))
        print(json.dumps({"type": "item.completed", "item": {"id": "i1", "type": "command_execution",
                          "command": "bash -lc 'cat .agents/skills/technical-prompt/SKILL.md'", "status": "completed",
                          "exit_code": 0 if body else 1, "aggregated_output": body or "No such file"}}))
        open(out, "w").write(reply)
        print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 5}}))
    elif mode == "failed":
        print(json.dumps({"type": "turn.failed", "error": {"message": "stream disconnected"}}))
    elif mode == "nonzero":
        sys.exit(3)
'''

CLAUDE_HELP = "Usage: claude [options]\n  -p, --print\n  --output-format <format> text, json, stream-json\n  --verbose\n" \
              "  --permission-mode <mode>\n  --allowedTools <tools>\n  --disallowedTools <tools>\n  --add-dir <dirs>\n" \
              "  --max-budget-usd <n>\n  --max-turns <n>\n"
CODEX_HELP = "Usage: codex exec [OPTIONS] [PROMPT]\n  --json\n  --sandbox <MODE>\n  --skip-git-repo-check\n  --ephemeral\n" \
             "  -o, --output-last-message <FILE>\n"


@unittest.skipUnless(os.name=="posix", "Mock executables require a POSIX shell. Run these tests on Linux or WSL.")
class RunnerBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.bin = os.path.join(self.tmp, "bin")
        os.makedirs(self.bin)
        for n in ("claude", "codex"):
            p = os.path.join(self.bin, n)
            open(p, "w").write(MOCK)
            os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC)
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        self.env_backup = {k: os.environ.get(k) for k in ("PATH", "HOME", "MOCK_PLAN", "MOCK_HELP_CLAUDE", "MOCK_HELP_CODEX")}
        os.environ["PATH"] = self.bin + os.pathsep + os.environ["PATH"]
        os.environ["HOME"] = self.home
        self.plan = os.path.join(self.tmp, "plan.txt")
        os.environ["MOCK_PLAN"] = self.plan
        for n, t in (("CLAUDE", CLAUDE_HELP), ("CODEX", CODEX_HELP)):
            p = os.path.join(self.tmp, n + ".help")
            open(p, "w").write(t)
            os.environ["MOCK_HELP_" + n] = p
        self.work = os.path.join(self.tmp, "work")
        skill = os.path.join(self.tmp, "skills", "s1", "technical-prompt")
        os.makedirs(skill)
        open(os.path.join(skill, "SKILL.md"), "w").write("---\nname: technical-prompt\ndescription: x\n---\n")
        os.makedirs(os.path.join(self.work, "keys"))
        harness.write_json(os.path.join(self.work, "keys", "lock.json"),
                           {"conditions": {"A": {"label": "no skill", "skill": None}, "D": {"label": "d", "skill": skill}}})
        cases = harness.load_cases(claude_code.native._case_files())
        self.cases = cases

    def tearDown(self):
        for k, v in self.env_backup.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.tmp)

    def prepare(self, n, cond="D", case="R-FACT-01", label="t", host="claude-code"):
        return harness.prepare(self.work, self.cases, [{"case": case, "condition": cond, "trial": i + 1, "host": host}
                                                       for i in range(n)], label=label)

    def set_plan(self, *modes):
        open(self.plan, "w").write(" ".join(modes))
        for suffix in (".n",):
            if os.path.exists(self.plan + suffix):
                os.remove(self.plan + suffix)

    def claude(self, *extra):
        rc = claude_code.main(["--work", os.path.relpath(self.work), "--label", "t", "--execute", "--install-mode", "source", *extra])
        return rc, harness.load_json(os.path.join(self.work, "native_claude-code_t_report.json"))

    def status(self, rid):
        return harness.load_json(os.path.join(self.work, "runs", rid, "out", "status.json"))


class ClaudeRunnerTests(RunnerBase):
    def test_ok_run_installs_after_baseline_and_grades_complete(self):
        m = self.prepare(1)
        self.set_plan("ok")
        rc, rep = self.claude()
        rid = m[0]["run_id"]
        self.assertEqual(rc, 0)
        st = self.status(rid)
        self.assertEqual(st["status"], "ok")
        self.assertEqual(st["activation"]["skill_calls_target"], 1)
        self.assertEqual(st["activation"]["verdict"], "confirmed")
        self.assertEqual(st["model_reported"], "mock-model")
        self.assertEqual(st["cost_usd"], 0.4)
        self.assertTrue(st["host_actual"]["version"].endswith("mock"))
        meta = harness.load_json(os.path.join(self.work, "keys", rid + ".json"))
        self.assertIn(".claude/skills/technical-prompt/SKILL.md", meta["before"])
        row = harness.grade_run(self.work, rid, self.cases)
        self.assertEqual(row["status"], "complete")
        self.assertFalse(row["edited"])
        # absolute paths although --work was relative
        self.assertTrue(all(os.path.isabs(x) for x in open(self.plan + ".cwd").read().split()))

    def test_no_skill_condition_installs_nothing(self):
        m = self.prepare(1, cond="A")
        self.set_plan("ok")
        self.claude()
        self.assertFalse(os.path.exists(os.path.join(self.work, "runs", m[0]["run_id"], "project", ".claude")))

    def test_tampering_with_installed_skill_is_caught(self):
        m = self.prepare(1)
        self.set_plan("edit_skill")
        self.claude()
        row = harness.grade_run(self.work, m[0]["run_id"], self.cases)
        self.assertTrue(row["permission_violations"])

    def test_failures_are_classified_and_never_reported_ok(self):
        for mode, want in (("nonzero", "exit_nonzero"), ("malformed", "malformed_output"), ("empty", "empty_response"),
                           ("budget", "budget_exhausted")):
            with self.subTest(mode=mode):
                shutil.rmtree(os.path.join(self.work, "runs"), ignore_errors=True)
                m = self.prepare(1, label="t")
                self.set_plan(mode)
                rc, rep = self.claude()
                self.assertEqual(self.status(m[0]["run_id"])["status"], want)
                self.assertEqual(rc, 1)
                self.assertFalse(rep["all_ok"])
                self.assertFalse(os.path.exists(os.path.join(self.work, "runs", m[0]["run_id"], "out", "reply.md")))
                self.assertEqual(harness.grade_run(self.work, m[0]["run_id"], self.cases)["status"], "incomplete")

    def test_auth_failure_stops_batch(self):
        self.prepare(3)
        self.set_plan("auth", "ok", "ok")
        rc, rep = self.claude()
        self.assertEqual(rep["executed"], 1)
        self.assertIn("auth_failed", rep["stopped"])

    def test_rate_limit_stops_batch(self):
        self.prepare(2)
        self.set_plan("rate", "ok")
        rc, rep = self.claude()
        self.assertEqual(rep["executed"], 1)
        self.assertIn("rate_limited", rep["stopped"])

    def test_consecutive_failures_stop(self):
        self.prepare(5)
        self.set_plan("nonzero", "nonzero", "nonzero", "ok", "ok")
        rc, rep = self.claude("--max-consecutive-failures", "3")
        self.assertEqual(rep["executed"], 3)

    def test_total_limits(self):
        self.prepare(5)
        self.set_plan("ok", "ok", "ok", "ok", "ok")
        rc, rep = self.claude("--max-runs", "2")
        self.assertEqual(rep["executed"], 2)
        self.assertIn("max-runs", rep["stopped"])
        # the ledger already holds 0.8 USD from the two runs above, so a 0.7 total allows nothing more
        rc, rep = self.claude("--max-total-usd", "0.7")
        self.assertEqual(rep["executed"], 0)
        self.assertIn("budget exhausted", rep["stopped"])
        self.assertEqual(rep["skipped_ok"], 2)

    def test_per_run_budget_flag_is_not_a_total(self):
        build = claude_code.make_builder({"flags": {k: True for k in claude_code.OPTIONAL}},
                                         type("A", (), {"mode": "behaviour", "max_budget_usd": 0.5, "max_turns": None, "model": None})())
        m = self.prepare(1)
        meta = harness.load_json(os.path.join(self.work, "keys", m[0]["run_id"] + ".json"))
        cmd, _ = build(os.path.join(self.work, "runs", m[0]["run_id"]), meta, {"skill": "x"}, self.cases["R-FACT-01"], None)
        self.assertIn("--max-budget-usd", cmd)
        self.assertEqual(cmd[cmd.index("--max-budget-usd") + 1], "0.5")

    def test_resume_keeps_success_and_archives_failures(self):
        m = self.prepare(2)
        self.set_plan("ok", "nonzero")
        self.claude()
        statuses = {r["run_id"]: r["status"] for r in harness.load_json(os.path.join(self.work, "native_claude-code_t_report.json"))["runs"]}
        ok_id = [k for k, v in statuses.items() if v == "ok"][0]
        bad_id = [k for k, v in statuses.items() if v != "ok"][0]
        ok_reply = open(os.path.join(self.work, "runs", ok_id, "out", "reply.md")).read()
        self.set_plan("ok")
        rc, rep = self.claude()  # without --retry-failed nothing runs again
        self.assertEqual(rep["executed"], 0)
        rc, rep = self.claude("--retry-failed")
        self.assertEqual(rep["executed"], 1)
        self.assertEqual(open(os.path.join(self.work, "runs", ok_id, "out", "reply.md")).read(), ok_reply)
        self.assertTrue(os.path.exists(os.path.join(self.work, "runs", bad_id, "attempts", "1", "out", "status.json")))
        self.assertEqual(self.status(bad_id)["status"], "ok")

    def test_timeout(self):
        m = self.prepare(1)
        self.set_plan("sleep")
        rc, rep = self.claude("--timeout", "1")
        self.assertEqual(self.status(m[0]["run_id"])["status"], "timeout")

    def test_preflight_missing_executable(self):
        os.remove(os.path.join(self.bin, "claude"))
        os.environ["PATH"] = self.bin
        self.prepare(1)
        rc, rep = self.claude()
        self.assertIn("preflight", rep["stopped"])
        self.assertEqual(rep["executed"], 0)

    def test_preflight_refuses_personal_skill_copy(self):
        os.makedirs(os.path.join(self.home, ".claude", "skills", "technical-prompt"))
        self.prepare(1)
        rc, rep = self.claude()
        self.assertIn("personal copy", rep["stopped"])

    def test_preflight_missing_required_flag(self):
        open(os.environ["MOCK_HELP_CLAUDE"], "w").write("Usage: claude\n  -p, --print\n")
        self.prepare(1)
        rc, rep = self.claude()
        self.assertIn("--allowedTools", rep["stopped"])

    def test_locked_mode_denies_project_edits_for_read_only_case(self):
        tools, deny = claude_code.allowed_tools(self.cases["R-FACT-01"], "/p", "/s", "locked")
        self.assertNotIn("Edit", tools)
        self.assertIn("Edit(//p/**)", deny)
        tools, deny = claude_code.allowed_tools(self.cases["R-FACT-01"], "/p", "/s", "behaviour")
        self.assertIn("Edit", tools)

    def test_message_for_no_skill_has_no_command(self):
        case = {"turns": [{"role": "user", "text": "/technical-prompt Analyse x"}, {"role": "assistant", "text": "ok"},
                          {"role": "user", "text": "/technical-prompt Prompt only"}]}
        self.assertNotIn("technical-prompt", claude_code.native.message_for(case, False))
        self.assertIn("$technical-prompt Prompt only", claude_code.native.message_for(case, True, "$"))


class CodexRunnerTests(RunnerBase):
    def codex(self, *extra):
        rc = codex.main(["--work", self.work, "--label", "t", "--execute", "--install-mode", "source", *extra])
        return rc, harness.load_json(os.path.join(self.work, "native_codex_t_report.json"))

    def test_ok_and_failed_turn(self):
        m = self.prepare(2, host="codex")
        self.set_plan("ok", "failed")
        rc, rep = self.codex()
        st = sorted((self.status(x["run_id"]) for x in m), key=lambda s: s["status"])
        self.assertEqual([s["status"] for s in st], ["host_error", "ok"])
        ok = [s for s in st if s["status"] == "ok"][0]
        self.assertEqual(ok["activation"]["verdict"], "confirmed")
        self.assertTrue(os.path.exists(os.path.join(self.work, "runs", ok["run_id"], "project", ".agents", "skills",
                                                    "technical-prompt", "SKILL.md")))

    def test_missing_required_flag_on_old_version(self):
        open(os.environ["MOCK_HELP_CODEX"], "w").write("Usage: codex exec\n  --json\n  --sandbox <MODE>\n")
        self.prepare(1, host="codex")
        rc, rep = self.codex()
        self.assertIn("--output-last-message", rep["stopped"])

    def test_optional_flag_absent_is_left_out(self):
        open(os.environ["MOCK_HELP_CODEX"], "w").write(CODEX_HELP.replace("  --ephemeral\n", ""))
        m = self.prepare(1, host="codex")
        self.set_plan("ok")
        rc, rep = self.codex()
        self.assertNotIn("--ephemeral", self.status(m[0]["run_id"])["command"])
        self.assertTrue(any("ephemeral" in w for w in rep["preflight"]["warnings"]))

    def test_nonzero_exit(self):
        m = self.prepare(1, host="codex")
        self.set_plan("nonzero")
        rc, rep = self.codex()
        self.assertEqual(self.status(m[0]["run_id"])["status"], "exit_nonzero")


if __name__ == "__main__":
    unittest.main()
