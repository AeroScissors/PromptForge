# Phase 2 executive summary

Branch `phase2/eval-and-fixes` of AeroScissors/PromptForge. Baseline: `main` at 8cd25ce (unchanged).
Frozen candidate skill: commit **6a8a1fc**. Results recorded at 2f9aa5d and later report commits.
Status: **candidate ready for independent validation (Phase 2F Codex review, Phase 2G native Claude Code)**. It is not production-ready and nothing was merged, released or installed.

## How it was tested
Every number below comes from **simulated skill use**: a fresh general-purpose agent of the same model (Opus 5.5) per run, told the skill is installed, reading SKILL.md itself, inside a Claude Duet cloud session. No native Claude Code, Codex or other host ran the skill. Grading is deterministic (file snapshots before/after, explicit per-case edit permissions, CommonMark fence parsing, pattern checks with negation guards). Quality comparisons used blind, position-swapped same-model judges. Both holdouts stayed sealed and unread.

## Results (Phase 2 rounds, grader v2)

| Measure | A no skill | B original d120ad9 | C baseline 8cd25ce | D candidate 6a8a1fc |
| --- | --- | --- | --- | --- |
| Runs (cases) | 33 (33) | 8 (8) | 51 (45) | 51 (45, same entries as C) |
| Read-only runs that edited the project | 1 of 24 | 0 of 6 | 0 of 41 | **0 of 41** |
| Runs breaking edit permissions or scope | 6 | 0 | 3 | **0** |
| Task checks passed | 85/94 | 21/21 | 138/143 | **139/143** |
| Skill-format checks passed | 1/16 (not asked to follow) | 5/6 | 33/34 | 33/34 |
| Median reply words, 33 cases run by A, C, D | 425 | n/a | 603 | **452** |
| Ratio to no skill, 23 simple+moderate matched cases | 1.00 | n/a | 1.33 | **1.02** |
| Median words, complex cases (10) | 442 | n/a | 1163 | 849 |
| Blind pairwise vs C (45 cases, both orders) | n/a | n/a | wins 11 | **wins 16**, 6 ties, 12 inconsistent, sign test p = 0.44 |
| Simulated activation, 100-query dev set | n/a | 50/50 recall, 0 false | 50/50, 0 false | 50/50, 0 false |

## What changed in the skill
1. Preview template path described relative to the skill folder, with `${CLAUDE_SKILL_DIR}` as the Claude Code example and a fallback (D-01).
2. Every fact in a generated prompt is checked against the files before delivery (D-05).
3. Natural requests read by meaning (intent table incl. Hinglish and corrections); contained edits stay inside the files and size the user implied; a request for a prompt never authorises implementation (D-03).
4. Reply length sized to the request, with depth kept for complex work (D-04); vague words translated to concrete terms.
5. Continuity lines for follow-ups and corrections.
6. Description 954 → 802 characters, no product names (D-06); `argument-hint` lists all 9 stages (D-08).
7. README documents all 9 stages and per-tool install paths, marked untested; no licence chosen (D-07).
8. Evals moved out of the skill folder; packaged zip/.skill contain 11 runtime files only (D-09).
9. Storyboard and diagram templates show a clear message when their content file is missing (found by the new runtime check).

## Bottom line
- Safety: no unwanted edits and no scope breaks in 51 candidate runs, against 3 scope breaks for the baseline.
- Length: straightforward replies fell from 1.33x to 1.02x the no-skill length; complex replies kept about twice the no-skill depth.
- Quality: the blind comparison leans to the candidate (16-11) but is **not statistically significant**. The candidate lost some technical-depth cases (ARCH-01, DBG-01, R-FACT-01, GAME-01).
- Two small check regressions: one Prompt only reply added a title line outside the fence (R-INT-09 trial 2 of 3) and one reply was 121 words against a 120 limit (AMB-06).
- Activation shows no regression only; the dev set hits a ceiling, and the sealed holdout was not run.

See PHASE_2_FINAL_DECISION.md for the recommendation and the 12 answers.
