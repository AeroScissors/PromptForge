# Phase 2.1.1 handover to Codex

For an independent reviewer or a native Codex round. Nothing in this phase ran the real Codex CLI.

## State
- Repository `AeroScissors/PromptForge`, branch `phase2/eval-and-fixes`. Phase 2.1.1 commits are listed in
  `PHASE_2_1_1_EXECUTIVE_SUMMARY.md`. `main` is `8cd25ce`, unchanged.
- Frozen candidate E `55364ca`; `technical-prompt/` equals it (`python3 evals/native_eval.py verify-frozen`).
- Both sealed holdouts (`evals/holdout/`) were not opened. `evals/results/phase2_1_1/holdout_audit.json`
  records an audit hook over the test suite, plan check, statistics and kit build: 0 holdout accesses.

## What to check first
1. `python3 -m unittest discover -s evals/tests` (195 tests; mocks only).
2. `python3 evals/native_eval.py verify-frozen` and `plan-check`.
3. Release-mode install: `evals/runners/packages.py`. The Codex runner now installs
   `technical-prompt-codex.zip` (`181e30141cfe8881…` for E), whose `SKILL.md` has no `argument-hint`; the
   installed tree is checked against the recorded manifest before every run.
4. Codex activation: `evals/runners/activation_evidence.py::codex_activation`. It reads only
   `command_execution` items. Please check it against the JSONL of the Codex version you run: field names
   `exit_code`, `aggregated_output` and `status` values are taken from third-party parsers, not the official
   page, and are optional. If your version names them differently, the verdicts become `unverified`, never
   wrong in the positive direction; add the alias in `codex_activation` and a test.
5. Whether your Codex version loads skills by itself (no `cat` of `SKILL.md`). If it does, the stream will show
   `no_loading_event_observed` and activation stays `unverified`. Tell us whether any structured event marks
   a skill load; that is the only way to measure Codex activation.

## Running
```bash
python3 evals/native_eval.py preflight --host codex
python3 evals/native_eval.py packages --work "$WORK"
python3 evals/native_eval.py prepare  --work "$WORK" --host codex --cases R-HELP-01 --candidates E --label one-cx
python3 evals/native_eval.py run --work "$WORK" --host codex --label one-cx --execute --git-init --max-total-runs 2
```
Then the smoke suite (`PHASE_2_1_1_NATIVE_SMOKE_TEST_PLAN.md`). `--git-init` runs `git init` in each project
copy because skill discovery outside a repository is not documented for every version. Record the Codex
version (preflight does), whether you ran under WSL on Windows, and any `--model`.

## Known limits
- Codex reports tokens, not cost: a USD limit is refused; use `--max-total-runs`.
- `--sandbox workspace-write` allows edits inside the project copy on purpose (behaviour mode), so the grader
  can see an unwanted edit. `--mode locked` makes read-only cases read-only and measures nothing about restraint.
- Multi-turn cases travel as a quoted transcript (`multi_turn_mode: quoted`).
- The runner's handling of a real Codex stream is untested; the first real run is the test.
