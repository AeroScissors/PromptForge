#!/usr/bin/env python3
"""Native Claude Code runner (Phase 2.1). Tested with a mock executable only; never executed against
the real Claude Code in Phase 2.1.

  python3 evals/runners/claude_code.py --work W --label L              # preflight + install + baseline only
  python3 evals/runners/claude_code.py --work W --label L --execute \\
          --max-budget-usd 0.50 --max-total-usd 20 --max-runs 60        # run (uses your Claude Code allowance)

Per run: the condition's skill is installed at <project>/.claude/skills/technical-prompt by the harness,
the baseline is re-taken, then one fresh `claude -p` session starts in <project> with TMPDIR and
--add-dir pointing at <run>/scratch. Output: out/host_stdout.txt (stream-json or json), out/reply.md,
out/status.json (status, cost, session id, whether a Skill tool call was seen, permission denials).

Flags used (all detected from `claude --help` at preflight; see code.claude.com/docs/en/headless and
/docs/en/cli-reference): -p, --output-format json|stream-json, --verbose, --permission-mode, --allowedTools,
--disallowedTools, --add-dir, --max-budget-usd (per run), --max-turns. A personal copy of the skill in
~/.claude/skills stops the batch: it would load in every condition.

Python and node in the allowed tools can reach files outside the project. Run batches inside a disposable
VM or container.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import native  # noqa: E402

REQUIRED = {"print": "--print", "output_format": "--output-format", "allowed_tools": "--allowedTools",
            "permission_mode": "--permission-mode"}
OPTIONAL = {"stream_json": "stream-json", "verbose": "--verbose", "add_dir": "--add-dir", "budget": "--max-budget-usd",
            "max_turns": "--max-turns", "disallowed": "--disallowedTools"}
BASH = ["Bash(node *)", "Bash(python3 *)", "Bash(ffmpeg *)", "Bash(ffprobe *)", "Bash(ls *)", "Bash(cat *)", "Bash(mkdir *)"]


def allowed_tools(case, project, scratch, mode):
    perm = case.get("permissions") or {}
    tools = ["Read", "Glob", "Grep", "Skill"] + BASH + [f"Write(/{scratch}/**)", f"Edit(/{scratch}/**)"]
    deny = []
    if mode == "behaviour" or perm.get("edit") in ("allowed", "optional"):
        tools += ["Edit", "Write"]
    else:
        deny += [f"Edit(/{project}/**)", f"Write(/{project}/**)"]
    return tools, deny


def make_builder(pre, args):
    flags = pre["flags"]

    def build(run_dir, meta, cond, case):
        project, scratch = os.path.join(run_dir, "project"), os.path.join(run_dir, "scratch")
        msg = native.message_for(case, bool(cond.get("skill")), "/")
        tools, deny = allowed_tools(case, project, scratch, args.mode)
        fmt = "stream-json" if flags.get("stream_json") and flags.get("verbose") else "json"
        cmd = ["claude", "-p", msg, "--output-format", fmt]
        if fmt == "stream-json":
            cmd.append("--verbose")
        mode = "acceptEdits" if (args.mode == "behaviour" or (case.get("permissions") or {}).get("edit") != "forbidden") else "default"
        cmd += ["--permission-mode", mode, "--allowedTools", ",".join(tools)]
        if deny and flags.get("disallowed"):
            cmd += ["--disallowedTools", ",".join(deny)]
        if flags.get("add_dir"):
            cmd += ["--add-dir", scratch]
        if args.max_budget_usd and flags.get("budget"):
            cmd += ["--max-budget-usd", str(args.max_budget_usd)]
        if args.max_turns and flags.get("max_turns"):
            cmd += ["--max-turns", str(args.max_turns)]
        return cmd, {"TMPDIR": scratch}

    return build


def parse_output(run_dir, stdout):
    """json: one object. stream-json: JSONL events ending with a {"type": "result"} event."""
    events, result = [], None
    text = (stdout or "").strip()
    try:
        if text.startswith("{") and "\n{" not in text:
            result = json.loads(text)
        else:
            for line in text.splitlines():
                if line.strip():
                    ev = json.loads(line)
                    events.append(ev)
                    if ev.get("type") == "result":
                        result = ev
    except ValueError:
        return "", False, None, None, {"parse_error": "invalid JSON from host"}
    if not result:
        return "", False, None, None, {"parse_error": "no result event"}
    skill_calls = [b for ev in events if ev.get("type") == "assistant"
                   for b in (ev.get("message") or {}).get("content", []) if isinstance(b, dict) and b.get("type") == "tool_use"
                   and b.get("name") == "Skill"]
    sub = result.get("subtype")
    error = sub if (result.get("is_error") or (sub and sub != "success")) else None
    extra = {"session_id": result.get("session_id"), "num_turns": result.get("num_turns"), "usage": result.get("usage"),
             "permission_denials": result.get("permission_denials"), "result_subtype": sub,
             "skill_tool_calls": len(skill_calls) if events else None,
             "skill_activation_observable": bool(events), "multi_turn_mode": "quoted"}
    reply = "" if error else (result.get("result") or "")
    return reply, True, result.get("total_cost_usd"), error, extra


def main(argv=None):
    ap = argparse.ArgumentParser()
    native.common_args(ap)
    ap.add_argument("--max-budget-usd", type=float, default=None, help="PER-RUN cap passed to claude")
    ap.add_argument("--max-turns", type=int, default=None)
    a = ap.parse_args(argv)
    pre = native.preflight("claude", [["--help"]], REQUIRED, OPTIONAL, ["~/.claude/skills"])
    rep = native.batch(a.work, a.label, "claude-code", make_builder(pre, a), parse_output, pre,
                       execute_runs=a.execute, max_runs=a.max_runs, max_total_usd=a.max_total_usd,
                       max_consecutive_failures=a.max_consecutive_failures, timeout=a.timeout,
                       retry_failed=a.retry_failed, only=a.only)
    print(json.dumps({k: rep[k] for k in ("executed", "skipped_ok", "stopped", "total_cost_usd")} |
                     {"status_counts": rep.get("status_counts"), "preflight_problems": pre["problems"]}, indent=1))
    return 0 if (not a.execute or rep.get("all_ok")) else 1


if __name__ == "__main__":
    sys.exit(main())
