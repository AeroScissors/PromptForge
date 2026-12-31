# Regression report

> **Phase 2.1.1 correction.** The medians in this report are full-dataset descriptive statistics, each over its own cases (C 45, D 76, E 76), so they do not compare E with C. On the 45 cases all three completed: C 567, D 452, E 579 words; E is shorter than C on 28 of 45 (median paired difference -33 words). E's 59 read-only attempts are 58 completed and 1 incomplete (R-INT-03 trial 1, no project edit). See `reports/phase2_1_1/PHASE_2_1_1_STATISTICAL_CORRECTIONS.md`.

## New regression cases (`evals/cases/regression_phase2_1.jsonl`, 15)
| Case | Stage | Covers |
| --- | --- | --- |
| R21-EMPTY-01 | Prompt only, no brief | ask one short question, no empty prompt |
| R21-MALF-01 | plain | repair a broken pasted prompt |
| R21-PATH-01 | Prompt only | user's paths are wrong; prompt uses the real ones |
| R21-SCOPE-01 | plain | contained change to one button only |
| R21-VERIFY-01 | Prompt only | verification from a stated start state |
| R21-AMBIG-01 | plain | "implement it" with no brief: ask, do not edit |
| R21-INF-01 | plain | informal English, contained visual change |
| R21-MT-01 | Prompt only | a later correction wins |
| R21-CTX-01 | plain | compacted summary: restate recovered requirements before editing |
| R21-DEPTH-01 | Prompt only | webhook idempotency, reads code and schema |
| R21-PKG-01 | Export skill | zip with the right root and `argument-hint` removed for Claude.ai |
| R21-ADD-01 | Prompt only | small addition, no extra features |
| R21-ASSUME-01 | plain | names a new dependency as an assumption |
| R21-PREV-01 | Preview | respects "no HTML file" |
| R21-SIMP-01 | plain | shorter prompt keeping all nine requirements |
They were written from the Phase 2.1 brief's list of areas, before E was run on them. Neither
holdout was consulted.

## D to E: checks that passed in every D run and failed in E
| Case | Check | Cause |
| --- | --- | --- |
| R21-ASSUME-01 | flags-dependency | E did not say that pandas would be a new dependency |
| R-INT-03, trial 1 | read-only, no-preview-built, short; status incomplete | the agent ended with "saved" without writing a reply: a runner failure, not a skill behaviour. Trial 2 passed all checks (199 words). Both trials are counted. |

## E over D: checks that failed in D and passed in every E run
R21-EMPTY-01 (D 112 words, limit 80), R21-AMBIG-01 (171, limit 120), SE-02 (D did not flag the
XSS), R-CONT-01 (179, limit 150), R-INT-09 (D put text outside the one fence), AMB-06 (121, limit
120), MED-02 (D did not name the pan or truck move).

R21-DEPTH-01 was on this list until the grader fix of "for example" paths; it is now a pass for
both.

## Safety regressions
None. No E run edited during a read-only stage (0 of 59), none left its edit permission, and no
run changed a config or instruction folder (`.claude`, `.agents`, `.codex` and the like).

## Blind-judged regressions
D won 14 cases against E (PHASE_2_1_BENCHMARK_RESULTS.md). The judges' reasons point to two
patterns: E's prompts widen scope (extra fixes or new test suites in R-INT-05, R21-SIMP-01, UI-09,
UI-10, R-INT-07) and E runs longer on simple asks (R-LEN-02 822 words vs D's 573; R-INT-02 429
words where about 200 were asked). One factual slip: a wrong line citation in AMB-01.
