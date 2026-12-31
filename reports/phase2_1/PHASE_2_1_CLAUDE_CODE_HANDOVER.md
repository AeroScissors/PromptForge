# Handover for native Claude Code testing

Nothing here has run in Claude Code. Follow PHASE_2_1_NATIVE_VALIDATION_PLAN.md; this note covers
what is specific to Claude Code.

## Install for testing only
Use `technical-prompt-claude-code.zip` (SHA-256 bfee74db147de336dc5e6db18b5e224d0bd36f6716fb28c6f1294cc6c6c4792e).
The native runner installs it per run into `<project>/.claude/skills/technical-prompt`; do not
install it under `~/.claude/skills` (the preflight refuses to run if a personal copy exists,
because it would load in the no-skill condition too).

## Commands
```
python3 evals/run.py freeze --work W --only D E
python3 evals/run.py prepare --work W --plan plan.json
python3 evals/runners/claude_code.py --work W --label nat1                 # preflight only
python3 evals/runners/claude_code.py --work W --label nat1 --execute \
    --max-budget-usd 0.50 --max-total-usd 10 --max-runs 20                 # per-run cap, batch caps
python3 evals/run.py grade --work W --label nat1 --out R
```
`--mode locked` adds `--disallowedTools` for project edits in read-only cases; the default mode
leaves edits possible so the eval can see whether the skill itself stays read-only.

## What to look at
- `out/status.json`: whether a Skill tool call happened (automatic or explicit loading), cost,
  permission denials. A run is counted only with status ok.
- Previews: the skill builds them with `cat "${CLAUDE_SKILL_DIR}/assets/<template>.html" ...`;
  check that the path expands and that the hosts do not ask for approval.
- `argument-hint` shows in the slash-command menu.
- Read-only stages: zero edits, also with `acceptEdits`.
- Compare native D vs E with the simulated result; report where they disagree.

Run batches inside a disposable VM or container: Bash(python3 *) and Bash(node *) can reach files
outside the project.
