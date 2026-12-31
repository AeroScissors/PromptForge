# Grader corrections

Code: `evals/pf_eval/core.py`, `evals/pf_eval/harness.py`, `evals/run.py`.
Tests: `evals/tests/test_phase21_defects.py` (defects), `evals/tests/test_harness.py` (updated),
`evals/tests/test_runners.py`, `evals/tests/test_packages.py`.

## Tests first
The defect tests were written against the old grader at 60dd08b before any fix:
47 tests, **26 failures and 5 errors** (`evals/results/phase2_1/grader-tests/before_fix_60dd08b.txt`).
After the fixes all pass; the full suite is now 119 tests, all passing
(`grader-tests/after_fix.txt`, `after_fix_final.txt`). `python3 evals/run.py check-cases`: ok, 130 cases.

Three existing tests in `test_harness.py` encoded the old, wrong behaviour and were reversed:
a label line before the fence now fails Prompt only; a change under `.claude/` is now seen; the
end-to-end test writes `actions.md`, because a run without it is now incomplete.

## Changes
| Area | Before | After |
| --- | --- | --- |
| Prompt only | one fence, label lines allowed, empty body passed | exactly one closed top-level fence, nothing before or after, body of 5+ words that is not a placeholder |
| Paths | basename match anywhere | whole normalised path when a directory is given; bare names pass if any file has that name (ambiguous ones reported); proposals ("create", "new", "for example", "(new)") and stated absences skipped; library names such as Node.js not paths |
| Edit scope | modified and created files only | also deleted, both ends of renames, type changes, symlinks, empty directories; leaving the project is a violation |
| Snapshot | ignored `.claude`, `.agents`, `.codex`, `.github`, `.vscode`, `.cursor` | sees them; changes there are violations unless the case allows config edits; baseline retaken after skill install |
| Size limit | lines including whitespace changes; CSS counted with code | whitespace-only lines ignored; code over the limit is a "size" violation; CSS restyles counted apart and only flagged |
| Content checks | a match inside a negation passed | negation before and after the match ("is not needed") fails it |
| Commands | equal outputs passed even if both empty | output must be non-empty and may need an expected string |
| Run status | any reply counted | `incomplete` (empty, or no `actions.md`), `malformed` (unclosed fence), `truncated` heuristic (Latin and non-Latin sentence ends), `fixture_corrupt` and `runner_error` excluded from scores and counted as invalid |
| Multi-turn | no-skill condition could see `technical-prompt` in prior turns | all prior user turns stripped for no skill |
| Reporting | one pass count | results per dimension: correctness, format, scope, content |

## False failures found while regrading, each with a test
`process.env` read as a path; a Hindi danda (।) read as truncation; "Node.js" read as a path;
a binary file in a diff marked evidence incomplete (rebuilt as a marker file); a file proposed
"for example" read as a wrong path (found after the main round; regrading every Phase 2 and
2.1 run changed only that one D verdict, `main/grader_fix_after_main_round.json`).

## One relaxation tried and undone
Allowing three times the line limit before a violation would have hidden C's real scope breaks
(AMB-03, SE-02). It was reverted: code over the limit stays a violation; only CSS restyles are
softened to a flag.

## Regrade of Phase 2 outputs
`evals/tools/regrade_saved.py` rebuilds each run's project from the fixture plus its saved diff
and grades it again (`evals/results/phase2_1/regrade-phase2/`, 177 runs, none missing).
Verdict changes (`verdict_changes.json`): CSS-restyle runs of A (UI-01, R-INT-01) and Vint2
(R-INT-05, UI-01, R-INT-01) are no longer scope violations; under strict Prompt only C failed one
R-INT-07 trial and R-FACT-02, and A failed; D passed all. No D vs C conclusion changed.
