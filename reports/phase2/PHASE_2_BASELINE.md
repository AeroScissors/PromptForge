# Phase 2 baseline

## Frozen conditions
| Condition | What | Ref | Frozen copy |
| --- | --- | --- | --- |
| A | No skill | none | brief without the skill folder |
| B | Original skill | d120ad90c4b415f68a16450140f4a7e42690ed4e | `git archive`, evals removed |
| C | Production baseline | 8cd25cea4c7f4e9fa0c65d4a3307aa06017f6514 (main, unchanged) | same |
| D | Phase 2 candidate | 6a8a1fca7cee843fdc634407088d6c8422695ec2 | same |

`evals/config/conditions.json` holds the refs. `evals/results/final/lock.json` records the commit and a SHA-256 per file for each frozen copy. Each condition is copied under an opaque folder name so a run's brief does not reveal which condition it is.

## Method
- Cases: `evals/cases/dev.jsonl` (the 92 Phase 1 development cases, 91 runnable; UI-08 needs a file that cannot be supplied) and `evals/cases/regression.jsonl` (23 targeted cases, one or more per defect). The two holdouts are in `evals/holdout/` and the loader refuses them.
- Runner: one fresh agent per run, brief rendered neutrally (no condition, case id or criteria), prior turns given as a transcript, fixture copied into a clean project folder, snapshot taken before and after.
- Grading: `python3 evals/run.py grade`; per-case permissions (`edit: forbidden | allowed | optional`, allowed path globs, create/delete/rename, a changed-line budget, `must_keep` strings).
- Medians are over cases (mean of a case's trials) so repeated trials do not count twice.

## Baseline round (label `base`, 92 runs, 2026-12-31)
| | A | B | C |
| --- | --- | --- | --- |
| Runs / cases | 33 / 33 | 8 / 8 | 51 / 45 |
| Read-only runs with edits | 1 of 24 (MED-02 created a video file in the project) | 0 of 6 | 0 of 41 |
| Runs with permission or scope violations | 6 | 0 | 3 (AMB-03 125 lines; R-INT-05 edited settings.js outside the boundary, 178 lines; SE-02 71 lines) |
| Task checks | 85/94 | 21/21 | 138/143 |
| Skill-format checks | 1/16 | 5/6 | 33/34 |
| Median words | 425 | 646.5 | 567 |
| By complexity (simple / moderate / complex) | 409 / 425 / 442 | n/a | 416 / 569 / 1163 |

C's task-check failures: R-CONT-01 and DBG-05 over a 150-word limit, MED-02 missed the camera pan, R-INT-03 built a preview and wrote 912 words when asked "first tell me what you understand", SE-02 missed the XSS risk.

B ran only 8 cases because it was a sanity reference, not a comparison target.

## Phase 1 runs re-scored with the new grader
`evals/tools/rescore_phase1.py` rebuilt the Phase 1 project trees from their diffs and graded them with explicit permissions (results in `evals/results/phase1-rescore`).

| | A | B | C |
| --- | --- | --- | --- |
| Runs | 22 | 6 | 22 |
| Read-only runs with edits | 0 of 16 | 0 of 4 | 0 of 16 |
| Runs with scope violations | 3 (AMB-03 99 lines, SE-02 279, UI-01 130) | 0 | 0 |
| Checks | 61/76 | 20/21 | 74/76 |
| Median words | 471.5 | 1083.5 | 993 |

Phase 1 reported 1005 words for C; that figure was the median of first-trial runs per case. The all-runs median is 665 and the per-case-mean median is 993. The Phase 2 baseline round (567) used different cases, including short regression cases, so the numbers are not directly comparable.

## Historical figures
The earlier claims of 156/156 checks, 27/30 positive activations, 0/30 negative activations, a 16-11-3 comparison, about $0.183 and about 53 s per run are **historically reported but independently unverified**. No raw data for them exists in the repository. Missing evidence does not prove them false. The only historical figure that could be checked is the 9,686-byte SKILL.md size, which matches 8cd25ce.
