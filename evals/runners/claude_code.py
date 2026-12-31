#!/usr/bin/env python3
"""Native Claude Code runner (Phase 2.1, corrected in 2.1.1). Tested with a mock executable only; never
executed against the real Claude Code.

  python3 evals/runners/claude_code.py --work W --label L              # preflight + install + baseline only
  python3 evals/runners/claude_code.py --work W --label L --execute \\
          --max-budget-usd 0.50 --max-total-usd 20 --max-total-runs 60  # run (uses your Claude Code allowance)

Per run: the verified Claude Code distribution (technical-prompt-claude-code.zip, built from the condition's
frozen commit; --install-mode source for the canonical folder) is installed at
<project>/.claude/skills/technical-prompt by the harness,
the baseline is re-taken, then one fresh `claude -p` session starts in <project> with TMPDIR and
--add-dir pointing at <run>/scratch. Output: out/host_stdout.txt (stream-json or json), out/reply.md,
out/status.json and out/activation.json (status, cost, session id, activation evidence attributed to the
named skill, permission denials). --max-budget-usd is the per-run limit; each run gets
min(per-run limit, remaining total) from the persistent ledger, and a USD total is refused when this
claude version lists no --max-budget-usd. Reported costs are client-side estimates.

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
import activation_evidence  # noqa: E402
import budget  # noqa: E402
import native  # noqa: E402

REQUIRED = {"print": "--print", "output_format": "--output-format", "allowed_tools": "--allowedTools",
            "permission_mode": "--permission-mode"}
OPTIONAL = {"stream_json": "stream-json", "verbose": "--verbose", "add_dir": "--add-dir", "budget": "--max-budget-usd",
            "max_turns": "--max-turns", "disallowed": "--disallowedTools", "model": "--model"}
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

    def build(run_dir, meta, cond, case, cap_usd=None):
        project, scratch = os.path.join(run_dir, "project"), os.path.join(run_dir, "scratch")
        msg = native.message_for(case, bool(cond.get("skill")), "/", command_first=True)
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
        cap = cap_usd if cap_usd is not None else args.max_budget_usd
        if cap and flags.get("budget"):
            cmd += ["--max-budget-usd", f"{cap:.4f}".rstrip("0").rstrip(".")]
        if getattr(args, "model", None) and flags.get("model"):
            cmd += ["--model", args.model]
        if args.max_turns and flags.get("max_turns"):
            cmd += ["--max-turns", str(args.max_turns)]
        return cmd, {"TMPDIR": scratch}

    return build


def parse_output(run_dir, stdout, ctx=None):
    """json: one object. stream-json: JSONL events ending with a {"type": "result"} event."""
    ctx = ctx or {}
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
    act = activation_evidence.claude_activation(events, message=ctx.get("message", ""), project=ctx.get("project"),
                                                installed=ctx.get("installed", False),
                                                installed_skill_md=ctx.get("installed_skill_md")) if events else None
    sub = result.get("subtype")
    error = sub if (result.get("is_error") or (sub and sub != "success")) else None
    model_usage = result.get("modelUsage") or result.get("model_usage")
    extra = {"session_id": result.get("session_id"), "num_turns": result.get("num_turns"), "usage": result.get("usage"),
             "permission_denials": result.get("permission_denials"), "result_subtype": sub,
             "activation": act, "activation_verdict": act["verdict"] if act else "unverified",
             "skill_activation_observable": bool(events),
             "model_reported": (act or {}).get("model") or (sorted(model_usage)[0] if isinstance(model_usage, dict) and model_usage else None),
             "multi_turn_mode": "quoted"}
    reply = "" if error else (result.get("result") or "")
    cost = result.get("total_cost_usd")
    return reply, True, cost if isinstance(cost, (int, float)) else None, error, extra


def main(argv=None):
    ap = argparse.ArgumentParser()
    native.common_args(ap)
    ap.add_argument("--max-budget-usd", type=float, default=None, help="PER-RUN cap passed to claude")
    ap.add_argument("--max-turns", type=int, default=None)
    a = ap.parse_args(argv)
    pre = native.preflight("claude", [["--help"]], REQUIRED, OPTIONAL, ["~/.claude/skills"])
    if a.model and not pre["flags"].get("model"):
        pre["problems"].append("--model was requested but this claude version does not list --model")
    try:
        ledger = budget.Ledger.open(a.work, "claude-code", total_usd=a.max_total_usd, per_run_usd=a.max_budget_usd,
                                    total_runs=a.max_total_runs, billing=a.billing, change_limits=a.change_limits)
    except budget.BudgetError as e:
        print(json.dumps({"stopped": str(e)}, indent=1))
        return 1
    rep = native.batch(a.work, a.label, "claude-code", make_builder(pre, a), parse_output, pre,
                       execute_runs=a.execute, max_runs=a.max_runs,
                       max_consecutive_failures=a.max_consecutive_failures, timeout=a.timeout,
                       retry_failed=a.retry_failed, only=a.only, mode=a.install_mode, run_mode=a.mode, invoke_prefix="/", command_first=True,
                       ledger=ledger, cost_observable=True, host_caps_runs=bool(pre["flags"].get("budget")),
                       max_attempts=a.max_attempts, requested_model=a.model)
    print(json.dumps({k: rep[k] for k in ("executed", "skipped_ok", "stopped")} |
                     {"status_counts": rep.get("status_counts"), "preflight_problems": pre["problems"],
                      "ledger": rep.get("ledger_after")}, indent=1))
    return 0 if (not a.execute or rep.get("all_ok")) else 1


if __name__ == "__main__":
    sys.exit(main())
