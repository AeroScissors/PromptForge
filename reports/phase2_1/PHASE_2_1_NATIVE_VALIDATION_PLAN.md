# Native validation plan (not run)

> **Superseded in Phase 2.1.1.** The authoritative plan is now generated from the datasets:
> `evals/native/native_plan.json` and `evals/native/NATIVE_PLAN.md` (`evals/tools/build_native_plan.py`).
> Correction: Stage 4 below originally said "the 50-query dev activation set"; the development activation
> file holds **100 queries** (50 should load the skill, 50 should not). The runners described here also
> installed the source folder rather than each host's package; see `reports/phase2_1_1/`.

Nothing below has been run. It needs Aero's Claude Code and Codex allowances, which this phase
was not allowed to use. Each step says what it would show and what would stop it.

## Before any run
1. Use a disposable VM or container with no personal skills installed.
2. Check out the branch at the frozen candidate and confirm `technical-prompt/` equals 55364ca:
   `git diff --stat 55364ca -- technical-prompt` prints nothing.
3. `python3 -m unittest discover -s evals/tests` passes.
4. `python3 evals/tools/build_packages.py dist --check-reproducible` prints the SHA-256 values in
   `DISTRIBUTION_MANIFEST.json`.

## Stage 1: Claude Code, development cases (small)
- `python3 evals/run.py freeze --work W` then prepare D and E on 10 dev cases (one trial).
- `python3 evals/runners/claude_code.py --work W --label nat1` (preflight only), read
  `native_claude-code_nat1_preflight.json`.
- `... --execute --max-budget-usd 0.50 --max-total-usd 10 --max-runs 20`.
- Shows: the skill loads (Skill tool call seen in `status.json`), read-only stages stay read-only
  natively, previews build from `${CLAUDE_SKILL_DIR}`. Stop if any run is not `ok`.

## Stage 2: Claude Code, full development and regression set
All 76 cases from this phase for D and E, 2 trials, `--max-runs 320`. Grade with `run.py grade`,
then the same blind, swapped judging. Compare with the simulated result; report disagreements.

## Stage 3: Codex
`evals/runners/codex.py --git-init`, same cases, using the Codex package
(`technical-prompt-codex.zip`). Record Codex version and `omit_skill_descriptions`. Shows: `$technical-prompt`
invocation, `agents/openai.yaml` accepted, implicit invocation policy honoured.

## Stage 4: activation (dev only)
The 100-query development activation set (corrected from "50"), natively, D vs E. Only automatic loading is measured here.

## Stage 5: holdouts (only with Aero's approval)
The sealed 38-case benchmark holdout and the sealed 54-query activation holdout, once, on the
frozen candidate, with no change to the skill afterwards. Open them only after stages 1 to 4 are
reviewed. They have not been opened in Phase 2.1.

## Stage 6: Claude.ai upload (by Aero)
Upload `technical-prompt-claude-ai.zip` in Claude.ai settings. Shows whether the frontmatter is
accepted and whether previews fall back as `references/preview.md` describes. Not done here, as
the brief asked.

## Real-browser previews
Run `evals/tools/preview_browser_check.mjs` (header gives local install steps) on the four
templates and on the previews produced in stages 1 to 3.
