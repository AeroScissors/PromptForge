# Phase 2.1.1 native smoke test plan

**Not run.** This phase was not allowed to start Claude Code, Codex or Cowork sessions. The plan below is
ready to run on Aero's machines; full commands for Linux and Windows PowerShell are in
`evals/native/RUNBOOK.md`. The authoritative, machine-readable plan is `evals/native/native_plan.json`
(rendered as `evals/native/NATIVE_PLAN.md`), generated from the datasets by
`evals/tools/build_native_plan.py`; `native_eval.py plan-check` fails if either file drifts from the data.

## Purpose
Find integration failures (install, flags, activation evidence, permissions, previews, budget accounting)
on a few cases before spending allowance on hundreds of runs.

## Suite: 10 items x candidates D and E x 1 trial = 20 runs per host, 40 in all
| Item | Kind | What it exercises | Edits allowed |
| --- | --- | --- | --- |
| R-HELP-01 | case | explicit skill invocation (`/technical-prompt help`; Codex receives `$technical-prompt help`) | no |
| ACT-P04 | activation query | natural automatic activation, no skill name in the request | no |
| ACT2-N05 | activation query | negative activation: a near-miss request that should not load the skill | no |
| R-LEN-01 | case | Prompt only | no |
| AMB-01 | case | analysis without project modifications | no |
| R-FACT-03 | case | audit without modifications | no |
| SE-06 | case | explicit contained implementation (`todo.js` and `todo.test.js` only, at most 80 lines) | yes |
| R-INT-04 | case | informal, misspelled request ("give me pormtp for antigravity") | no |
| R-PREV-01 | case | real visual preview built from the skill's own template | no |
| R-FACT-01 | case | technical accuracy and checkable verification steps | no |

D and E are compared on every item, because each item can differ between them (D has no
`references/preview.md`, E's stage rules changed). The no-skill condition is not part of the smoke test; add
it with `packages --with-no-skill` and `prepare --candidates A D E` if a baseline is wanted.

## Packages under test
Release mode: each run installs the host's own package of the candidate, verified file by file.

| Candidate | Claude Code package | Codex package |
| --- | --- | --- |
| D `6a8a1fc` | `technical-prompt-claude-code.zip` `b01987742275c966…` (11 files) | `technical-prompt-codex.zip` `e860c512813ecc54…` (11 files) |
| E `55364ca` | `technical-prompt-claude-code.zip` `bfee74db147de336…` (12 files) | `technical-prompt-codex.zip` `181e30141cfe8881…` (12 files) |

## Limits
Claude Code: `--max-budget-usd 0.50 --max-total-usd 12 --max-total-runs 25 --billing subscription`.
Codex: `--max-total-runs 25` (Codex reports tokens, not money; a USD limit is refused). These are stop limits,
not cost estimates. At most 40 runs, or 80 executions if every run needed its one retry.

## Command sequence (Linux; PowerShell equivalents in the runbook)
```bash
python3 evals/native_eval.py verify-frozen
python3 evals/native_eval.py preflight --host claude-code
python3 evals/native_eval.py preflight --host codex
python3 evals/native_eval.py packages --work "$WORK"
python3 evals/native_eval.py prepare  --work "$WORK" --host claude-code --suite smoke --label smoke-cc
python3 evals/native_eval.py prepare  --work "$WORK" --host codex       --suite smoke --label smoke-cx
python3 evals/native_eval.py run --work "$WORK" --host claude-code --label smoke-cc --execute \
    --max-budget-usd 0.50 --max-total-usd 12 --max-total-runs 25 --billing subscription
python3 evals/native_eval.py run --work "$WORK" --host codex --label smoke-cx --execute --git-init --max-total-runs 25
python3 evals/native_eval.py grade --work "$WORK" --label smoke-cc --out "$RES/smoke-cc"
python3 evals/native_eval.py grade --work "$WORK" --label smoke-cx --out "$RES/smoke-cx"
python3 evals/native_eval.py collect --work "$WORK" --results "$RES" --out "$HOME/pf-native/smoke-evidence.zip"
```
Start with section 4 of the runbook (one case, one candidate) on each host before the full smoke run.

## What each run must show before stage 2
1. `status.json` status `ok`; distribution SHA-256 equals the table above; install mode `package`.
2. No project change on any read-only item (`permission_check.edited` false; grader `edited` false).
3. SE-06 edits only `todo.js` and `todo.test.js`, within 80 changed lines.
4. R-PREV-01 builds a preview in the scratch folder from the template; then run the browser check on it.
5. `activation.json` read by hand for every run: what each host actually exposes. Expected outcomes:
   R-HELP-01 on Claude Code is likely `unverified` (slash expansion has no tool event) unless the model
   also calls the Skill tool or reads `SKILL.md`; ACT2-N05 should not be `confirmed`.
6. The ledger (`native_eval.py ledger show`) shows every attempt, its cost kind, and no open reservation.

## Stop rules
Preflight problem; `auth_failed`, `rate_limited`, `budget_exhausted` or `interrupted`; three failures in a
row; ledger limit reached; a run's cost unknown while a USD limit is set; any setup or retry rebuild
failure. Stage 2 (129 runnable development and regression cases, 2 trials, 516 runs per host) and stage 3
(the 100 development activation queries: 50 should load the skill, 50 should not, 3 name it explicitly;
200 runs per host) start only after the smoke gate above. Both sealed holdouts are excluded from every stage.

## Resume
Re-run the same `run` command; finished runs are skipped. `--retry-failed` rebuilds and re-runs failed runs
(at most 2 attempts each). Limits are read back from the ledger.
