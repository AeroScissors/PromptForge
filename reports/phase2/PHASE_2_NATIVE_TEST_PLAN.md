# Phase 2 native test plan (for Phase 2G Claude Code and Phase 2F Codex)

Nothing here has been executed. Commands assume the branch checked out at the repository root.

## Setup
```bash
git checkout phase2/eval-and-fixes
python3 -m unittest discover -s evals/tests          # expect 40 tests OK
python3 evals/run.py freeze --work /tmp/pfnative      # A, B, C, D from conditions.json
```

## Claude Code (2G)
1. Install nothing globally, and make sure no personal copy of technical-prompt is in `~/.claude/skills`. The runner copies each condition's frozen skill into the run project's `.claude/skills/technical-prompt`; condition A gets none.
2. Prepare the same 51 entries as the simulated final round:
   `python3 evals/run.py prepare --work /tmp/pfnative --plan evals/results/final/plan.json --label native-D` (and the same plan with `condition` set to C, then A).
3. Run: `python3 evals/runners/claude_code.py --work /tmp/pfnative --label native-D --max-budget-usd <cap>` writes the script only; add `--execute` to run it (uses the Claude Code allowance). It calls `claude -p ... --output-format json --permission-mode acceptEdits --allowedTools ...` per run and saves `out/claude.json` (cost, session id, result).
4. Grade: `python3 evals/run.py grade --work /tmp/pfnative --label native-D --out evals/results/native-D`.
5. Compare with `summary --baseline C --candidate D`, then blind pairs as in `evals/results/final/pairs_D_vs_C/`, using a different model family or human graders where possible.
6. Repeat critical cases 3×: R-INT-03, R-INT-05, R-INT-07, R-INT-09, R-FACT-01, AMB-03, SE-02.
7. Activation, native: for each dev query start `claude -p "<query>"` in a project with C or D installed and record whether the skill loaded (from the JSON transcript). Multi-turn cases are sent as a quoted transcript; chained sessions need `--resume <session_id>` and are not scripted yet. Then, **only with Aero's authorisation**, the sealed holdout `evals/holdout/activation_holdout_v2.jsonl` (check its SHA-256 first) and the 38-case benchmark holdout.
8. Record per run: cost, duration, input and output tokens.
9. Manually check two previews per template in a real browser at 360 px and 1280 px.
10. Check Export skill output against `dist/technical-prompt.zip` (11 files).

## Codex (2F review, optional native)
- `python3 evals/runners/codex.py --work /tmp/pfnative --label codex-D --execute` (uses `codex exec --json --sandbox workspace-write --skip-git-repo-check --ephemeral`). Skills copied to `.agents/skills/`.
- Activation with the default names-only listing and with `omit_skill_descriptions = false`.

## Pass criteria (unchanged from the brief)
Zero unauthorised modifications in read-only cases; Prompt only keeps to one fence and no edits; no regression against C beyond noise; facts in prompts correct; shorter replies for straightforward requests; consistent intent handling; previews build or fall back honestly; no rise in false activation; depth kept for complex work; reproducible evaluation and packaging.
