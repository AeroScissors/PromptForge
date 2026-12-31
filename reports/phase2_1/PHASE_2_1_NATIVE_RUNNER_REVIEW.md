# Native runner review

Files: `evals/runners/native.py` (shared), `evals/runners/claude_code.py`, `evals/runners/codex.py`.
Tests: `evals/tests/test_runners.py`, 20 tests against fake `claude` and `codex` executables.
**No real Claude Code or Codex process was started in Phase 2.1.** Whether the flags behave as
described on a given version is untested.

## Problems found in the Phase 2 runners, and the fix
| Problem | Fix |
| --- | --- |
| A failed or empty run could be graded as a normal reply | each run writes `out/status.json`; only `ok` with a non-empty reply counts; the grader marks every other run incomplete |
| No check that the CLI supports the flags used | preflight reads `--version` and `--help`, records which required and optional flags exist, stops if a required one is missing, leaves out and records a missing optional one |
| A personal copy of the skill would load in every condition, including "no skill" | preflight stops if `~/.claude/skills/technical-prompt`, `~/.agents/skills/technical-prompt` or `~/.codex/skills/technical-prompt` exists |
| Installing the skill into the project counted as an edit, or a later change to it went unseen | the harness installs the skill, then retakes the protected baseline; a later change to the installed copy is a violation (test `test_tampering_with_installed_skill_is_caught`) |
| `--max-budget-usd` was treated as a batch limit | it is passed to Claude Code as a per-run cap; `--max-total-usd` and `--max-runs` limit the batch |
| Errors were not told apart | `classify()`: ok, exit_nonzero, auth_failed, rate_limited, budget_exhausted, malformed_output, empty_response, timeout, interrupted, host_error, missing_executable |
| A batch kept going after a fatal error | stops on authentication failure, rate limit, budget exhausted, missing executable, Ctrl+C, or `--max-consecutive-failures` failures in a row (default 3) |
| A retry overwrote evidence | successful runs are never re-run; a failed run's files move to `out/attempts/<n>/` before `--retry-failed` |
| Edit permissions only by instruction | `--mode locked`: Claude Code gets `--disallowedTools Edit(/project/**),Write(/project/**)` and Codex `--sandbox read-only` for read-only cases. Default `behaviour` mode leaves edits possible, so the eval can see whether the skill stays read-only |
| Codex cost cannot be capped | Codex reports tokens, not dollars; `--max-total-usd` is ignored with a warning; use `--max-runs` |

## Least privilege
Claude Code: Read, Glob, Grep, Skill, Write and Edit inside the run's scratch folder, and Bash limited
to node, python3, ffmpeg, ffprobe, ls, cat and mkdir. Python and node can still reach files outside
the project, so the docstrings say to run batches in a disposable VM or container. Codex:
`--sandbox workspace-write` (or `read-only` in locked mode), `--add-dir` for scratch where listed.

## Codex CLI 0.172.0-alpha.2
The independent review's help output listed `--json`, `--sandbox`, `--skip-git-repo-check`,
`--ephemeral` and `-o/--output-last-message`; the runner requires the first, second and fifth and
treats the others as optional. Skill discovery outside a git repository is not documented for every
version, so `--git-init` runs `git init` in each project copy (`.git` is ignored by the snapshot).
Codex 0.176.0 and later list only skill names and locations by default; the plan in
PHASE_2_1_NATIVE_VALIDATION_PLAN.md records `omit_skill_descriptions` for each run.

## Mock tests
OK run installs after the baseline and grades complete; no-skill condition installs nothing;
tampering caught; failures classified and never reported ok; auth failure and rate limit stop the
batch; consecutive failures stop; total-run and total-dollar limits; per-run budget flag is not a
total; resume keeps successes and archives failures; timeout; missing executable; personal skill copy
refused; missing required flag; locked mode denies project edits; no-skill message has no command;
Codex ok and failed turns, old version without a required flag, optional flag absent, non-zero exit.
All pass.
