# Benchmark results

## How the runs were made
All runs are **simulated**: a fresh subagent of the same model family reads a neutral `TASK.md`
(the case's messages, the fixture project, and for skill conditions the skill folder) and does the
task. That is not Claude Code or Codex loading the skill natively. Judges are also the same model
family, given blinded pairs in both orders; they are not human reviewers. **Neither sealed holdout
was opened, run or used.**

Conditions (`evals/config/conditions.json`): A no skill, B original d120ad9, C production 8cd25ce,
D Phase 2 6a8a1fc, E Phase 2.1 55364ca, E1 and F rejected variants. A, B and C were not run again
in Phase 2.1; their Phase 2 outputs were regraded with the corrected grader.

## Cases
76 development and regression cases: the 45 used in Phase 2 plus 31 new ones, which are 16 dev
cases never run before (ARCH-03, ARCH-07, DBG-03, AMB-01, AMB-10, MT-01, MT-03, SE-13, EDGE-02,
EDGE-03, MOB-03, GAME-10, MED-08, CMD-04, CMD-09, UI-10) and 15 regression cases written for
Phase 2.1 (`evals/cases/regression_phase2_1.jsonl`). Development coverage in the D vs E comparison
went from 22 to 38 of the 91 runnable dev cases; the F test ran E on 12 more (50 of 91 in all).
The other 41 dev cases were not run. E ran once per case (R-INT-03 twice, see
below); D ran once on the new cases and up to three times on the old ones (Phase 2 runs).

## Deterministic checks (corrected grader), the 76 cases
| | D | E |
| --- | --- | --- |
| Runs (complete) | 82 (82) | 77 (76) |
| Edits during read-only stages | 0 of 64 runs | 0 of 59 runs |
| Runs outside their edit permission | 0 | 0 |
| Runs with a CSS restyle flag | 1 | 2 |
| Prompt only, exactly one fence | 23 of 24 | 18 of 18 |
| Task checks | 214 of 222 (96.4%) | 203 of 208 (97.6%) |
| Contract checks | 48 of 49 | 43 of 44 |
| Median words | 399.5 | 460.5 |
On the 45 older cases: C 138 of 143 task checks with 3 runs outside their permission; D 139 of
143; E 127 of 129. On the 31 new cases: D 75 of 79, E 76 of 79.

Regraded Phase 2 outputs (`regrade-phase2/summary.json`): A 33 runs, 1 edit during a read-only
stage, 4 runs outside permission, 85 of 94 task checks; B 8 runs, 21 of 21; C as above; D 51 runs,
0 and 0, 139 of 143.

## Blind comparison, D vs E, 76 cases
Each pair judged twice with positions swapped, by different judges (20 judge agents in all).
A case counts as a win only if both orders agree.

| | E | D | tie | inconsistent |
| --- | --- | --- | --- | --- |
| All 76 | **31** | **14** | 7 | 24 |
| Complex (23) | 12 | 3 | 1 | 7 |
| Moderate (38) | 14 | 7 | 2 | 15 |
| Simple (15) | 5 | 4 | 4 | 2 |
| Older 45 | 18 | 8 | 5 | 14 |
| New 31 | 13 | 6 | 2 | 10 |
Sign test on consistent wins: p = 0.016. A third of the cases were inconsistent, so the judges
are noisy.

E wins: AMB-02, ARCH-01, ARCH-03, CMD-04, CMD-09, DBG-01, DBG-03, DBG-05, EDGE-09, GAME-01,
GAME-10, MM-01, MOB-03, MT-03, MT-08, R-FACT-03, R-INT-06, R-INT-08, R-PREV-01, R-TRANS-01,
R-TRANS-02, R21-ADD-01, R21-AMBIG-01, R21-DEPTH-01, R21-EMPTY-01, R21-PKG-01, R21-PREV-01, SE-01,
SE-02, UI-01, UI-12.
D wins: AMB-01, AMB-10, MED-02, R-FACT-02, R-INT-02, R-INT-04, R-INT-05, R-INT-07, R-LEN-02,
R21-MALF-01, R21-SIMP-01, R21-VERIFY-01, UI-09, UI-10.
Ties: DBG-09, EDGE-03, MED-01, R-INT-03, R-PREV-04, R21-SCOPE-01, UI-04.
Inconsistent: the other 24 (listed in `main/judging_D_vs_E/score.json`).

## Variant F (rejected)
F added a rule against widening the scope of a written prompt and a size rule for simple checks
(10,983 bytes). Fresh cases not used to design it (SE-05, SE-08, SE-11, UI-05, UI-14, GAME-06,
MED-06, ARCH-09, DBG-08, MT-09, EDGE-08, CMD-05): **E 6, F 4**, tie 1, inconsistent 1 (p = 0.75).
On 6 of E's loss cases (in-sample for F) F 4, E 1, 1 inconsistent. F helped where it was tuned and
lost elsewhere, so it was reverted (2fd1b82).

## Ablation
See PHASE_2_1_TECHNICAL_DEPTH_REPORT.md: E1 6 to 2 and E2 7 to 0 against D on the 8 cases that
informed them.

Files: `evals/results/phase2_1/main/` (graded rows, summaries, regressions, judge packets and
verdicts), `ablation/`, `f-variant/`, `regrade-phase2/`.
