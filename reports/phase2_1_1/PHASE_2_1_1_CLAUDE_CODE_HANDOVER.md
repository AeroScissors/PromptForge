# Phase 2.1.1 handover to Claude Code

For the native Claude Code round. Nothing in this phase ran the real Claude Code CLI.

## State
Same branch and references as the Codex handover. The Claude Code runner installs
`technical-prompt-claude-code.zip` (E: `bfee74db147de336…`, 12 files, keeps `argument-hint`) at
`<project>/.claude/skills/technical-prompt` and checks every installed file against the recorded manifest.

## What changed for Claude Code
- **Activation** (`claude_activation`): a `Skill` tool call counts only when its input names exactly
  `technical-prompt` (from `skill`, `command`, `name` or `skill_name`; leading `/` and arguments allowed) and is
  matched to its `tool_result`: non-error is success, `is_error` is failure, missing is unknown. Calls to other
  skills (for example `pdf`, or a plugin's `acme:technical-prompt`) are listed separately and never counted.
  A `Read` or a `cat` of the installed `SKILL.md` counts when its result shows the installed file.
- **Explicit `/technical-prompt` prompts**: in `-p` mode the skill is expanded into the prompt with no tool
  event (code.claude.com/docs/en/headless), so these runs are `unverified` unless the model also reads the file.
  If the `system/init` event of your version lists skills or slash commands, `host_lists_skill` records whether
  the skill was available.
- **Multi-turn explicit cases**: the `/technical-prompt …` turn is sent first and the quoted earlier turns
  follow it, because the CLI expands a skill only at the start of the prompt.
- **Budget**: each run gets `--max-budget-usd` = min(per-run limit, remaining total) from the persistent
  ledger; a USD total is refused if `--max-budget-usd` is not in `claude --help`. A run with no reported cost
  stops USD-limited runs until reconciled. `total_cost_usd` is a client-side estimate; pass
  `--billing subscription` if the account is a plan, so the ledger labels it as plan usage.

## Isolation notes
- Do not use `--bare`: it skips skill discovery, so the skill would not load.
- Without `--bare`, `claude -p` also loads hooks, settings and skills from the user's `~/.claude` and runs a
  project's hooks without a trust prompt. Use a disposable user or container; preflight refuses a personal
  copy of the skill but cannot see every personal setting.
- The allowed tools include `Bash(node *)` and `Bash(python3 *)`, which can reach outside the project.

## Running
```bash
python3 evals/native_eval.py preflight --host claude-code
python3 evals/native_eval.py packages --work "$WORK"
python3 evals/native_eval.py prepare  --work "$WORK" --host claude-code --cases R-HELP-01 --candidates E --label one-cc
python3 evals/native_eval.py run --work "$WORK" --host claude-code --label one-cc --execute \
    --max-budget-usd 0.50 --max-total-usd 1 --max-total-runs 2 --billing subscription
```
Then the smoke suite. Windows PowerShell commands: `evals/native/RUNBOOK.md`.

## Please report back
Claude Code version; the `system/init` fields your version emits (does it list skills?); the exact `Skill`
tool input field name; whether explicit runs showed any loading event; any run whose `status.json` is not
`ok`; and the ledger summary.
