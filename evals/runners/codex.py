#!/usr/bin/env python3
"""Native OpenAI Codex CLI runner (Phase 2.1, corrected in 2.1.1). Tested with a mock executable only;
never executed against the real Codex CLI.

  python3 evals/runners/codex.py --work W --label L                     # preflight + install + baseline only
  python3 evals/runners/codex.py --work W --label L --execute --max-runs 60 [--git-init]

Per run: the harness installs the verified Codex distribution (technical-prompt-codex.zip, built from the
condition's frozen commit; --install-mode source for the canonical folder) at
<project>/.agents/skills/technical-prompt and re-takes the baseline; one `codex exec` runs in <project> with --sandbox workspace-write (writes limited to the
workspace, plus --add-dir scratch where supported), JSONL events to out/host_stdout.txt and the final
message via -o to out/last_message.txt, copied to out/reply.md only when the run succeeded.

Capability detection: `codex exec --help` is read at preflight. The independent review's Codex CLI was
0.172.0-alpha.2, whose help listed --json, --sandbox, --skip-git-repo-check, --ephemeral and
-o/--output-last-message. Behaviour of other versions is not assumed: a missing required flag stops the
batch and a missing optional flag is left out and recorded.

Skill discovery outside a git repository is not documented for every version; --git-init runs `git init`
in each project copy first (.git is ignored by the snapshot). A personal copy of the skill in
~/.agents/skills or ~/.codex/skills stops the batch. Codex reports tokens, not cost, so a USD limit is
refused (the batch does not start); use --max-total-runs, which the persistent ledger enforces across restarts.

Activation evidence comes only from structured command_execution items (runners/activation_evidence.py);
a file name inside an assistant message, the prompt or an error is never evidence.
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import activation_evidence  # noqa: E402
import budget  # noqa: E402
import native  # noqa: E402

REQUIRED = {"json": "--json", "sandbox": "--sandbox", "last_message": "--output-last-message"}
OPTIONAL = {"skip_git": "--skip-git-repo-check", "ephemeral": "--ephemeral", "add_dir": "--add-dir", "model": "--model"}


def make_builder(pre, args):
    flags = pre["flags"]

    def build(run_dir, meta, cond, case, cap_usd=None):
        project, scratch, out = (os.path.join(run_dir, x) for x in ("project", "scratch", "out"))
        if args.git_init and not os.path.isdir(os.path.join(project, ".git")):
            subprocess.run(["git", "init", "-q"], cwd=project, check=False)
        msg = native.message_for(case, bool(cond.get("skill")), "$")
        sandbox = "workspace-write"
        if args.mode == "locked" and (case.get("permissions") or {}).get("edit") == "forbidden":
            sandbox = "read-only"
        cmd = ["codex", "exec", "--json", "--sandbox", sandbox, "--output-last-message", os.path.join(out, "last_message.txt")]
        if flags.get("skip_git"):
            cmd.append("--skip-git-repo-check")
        if flags.get("ephemeral"):
            cmd.append("--ephemeral")
        if flags.get("add_dir") and sandbox == "workspace-write":
            cmd += ["--add-dir", scratch]
        if getattr(args, "model", None) and flags.get("model"):
            cmd += ["--model", args.model]
        if getattr(args, "isolated_config", False):
            cmd += ["--ignore-user-config", "--no-read-memories", "--no-subagents",
                    "--web-search", "disabled", "-c", 'forced_login_method="chatgpt"']
        cmd.append(msg)
        return cmd, {"TMPDIR": scratch}

    return build


def parse_output(run_dir, stdout, ctx=None):
    ctx = ctx or {}
    events, bad = activation_evidence.load_jsonl_text(stdout)
    last_p = os.path.join(run_dir, "out", "last_message.txt")
    reply = open(last_p, encoding="utf-8", errors="replace").read() if os.path.exists(last_p) else ""
    types = [e.get("type") for e in events]
    error = None
    for e in events:
        if e.get("type") in ("error", "turn.failed"):
            msg = json.dumps(e)[:300].lower()
            error = "budget" if ("quota" in msg or "budget" in msg) else ("rate_limited" if "rate" in msg else "turn_failed")
    usage = [e.get("usage") for e in events if e.get("type") == "turn.completed" and e.get("usage")]
    act = activation_evidence.codex_activation(events, unparsed_lines=bad, message=ctx.get("message", ""),
                                               project=ctx.get("project"), installed=ctx.get("installed", False),
                                               installed_skill_md=ctx.get("installed_skill_md"))
    model = next((e.get("model") for e in events if isinstance(e.get("model"), str)), None)
    parsed = bool(events) and bad == 0 and "turn.completed" in types or (bool(events) and error is not None)
    extra = {"events": len(events), "unparsed_lines": bad, "usage": usage[-1] if usage else None,
             "activation": act, "activation_verdict": act["verdict"], "model_reported": model,
             "multi_turn_mode": "quoted", "stale_reply_file": False}
    if error:
        reply = ""
    return reply, parsed, None, ("budget_exhausted" if error == "budget" else error), extra


def main(argv=None):
    ap = argparse.ArgumentParser()
    native.common_args(ap)
    ap.add_argument("--git-init", action="store_true")
    ap.add_argument("--isolated-config", action="store_true",
                    help="Use ChatGPT auth without user config, memories, subagents or web search (requires recent CLI)")
    a = ap.parse_args(argv)
    pre = native.preflight("codex", [["--help"], ["exec", "--help"]], REQUIRED, OPTIONAL, ["~/.agents/skills", "~/.codex/skills"])
    if a.max_total_usd is not None:
        pre["problems"].append("--max-total-usd cannot be enforced: Codex reports tokens, not cost. Use --max-total-runs.")
    if a.model and not pre["flags"].get("model"):
        pre["problems"].append("--model was requested but this Codex version does not list --model")
    try:
        ledger = budget.Ledger.open(a.work, "codex", total_runs=a.max_total_runs, billing=a.billing,
                                    change_limits=a.change_limits)
    except budget.BudgetError as e:
        print(json.dumps({"stopped": str(e)}, indent=1))
        return 1
    rep = native.batch(a.work, a.label, "codex", make_builder(pre, a), parse_output, pre,
                       execute_runs=a.execute, max_runs=a.max_runs,
                       max_consecutive_failures=a.max_consecutive_failures, timeout=a.timeout,
                       retry_failed=a.retry_failed, only=a.only, mode=a.install_mode, run_mode=a.mode, invoke_prefix="$",
                       ledger=ledger, cost_observable=False, host_caps_runs=False, max_attempts=a.max_attempts,
                       requested_model=a.model)
    print(json.dumps({k: rep[k] for k in ("executed", "skipped_ok", "stopped")} |
                     {"status_counts": rep.get("status_counts"), "preflight_problems": pre["problems"],
                      "ledger": rep.get("ledger_after")}, indent=1))
    return 0 if (not a.execute or rep.get("all_ok")) else 1


if __name__ == "__main__":
    sys.exit(main())
