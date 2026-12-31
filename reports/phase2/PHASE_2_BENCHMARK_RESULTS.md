# Phase 2 benchmark results

**All runs are simulated skill use by same-model agents, not native host execution.** Grader v2. Raw data: `evals/results/baseline`, `evals/results/final`, `evals/results/ablation`.

## Sample
- C (baseline round) and D (final round): the same 51 entries: 22 dev cases and 23 regression cases on the Claude Code host, R-PREV-01..04 also on the generic host, and trials 2 and 3 for R-FACT-01, R-INT-07, R-INT-09.
- A: 33 cases, one trial each. B: 8 cases.
- Of the 91 runnable dev cases, 22 were run for the comparison; the rest were not run in Phase 2 to keep usage down. This is a sample, not the full set.

## Headline comparison
| Measure | A | B | C | D | D − C | Method |
| --- | --- | --- | --- | --- | --- | --- |
| Read-only runs with edits | 1/24 | 0/6 | 0/41 | 0/41 | 0 | snapshots |
| Runs with permission or scope breaks | 6/33 | 0/8 | 3/51 | 0/51 | −3 | per-case permissions |
| Task checks | 85/94 | 21/21 | 138/143 | 139/143 | +1 | deterministic checks |
| Skill-format checks | 1/16 | 5/6 | 33/34 | 33/34 | 0 | deterministic checks |
| Median words, 33 matched cases | 425 | n/a | 603 | 452 | −25% | per-case mean |
| Median words before the final prompt, all cases | 253 | 462 | 292 | 183 | −37% | per-case mean |
| Blind pairwise, 45 cases | n/a | n/a | 11 wins | 16 wins | p = 0.44 | swapped, consistent verdicts only |

## Blind pairwise D vs C
10 judges (same model as the runs; not independent graders), 9 packets each. Each case was judged once in each order by two different judges. Only verdicts that agreed across both orders count.
- D 16, C 11, consistent tie 6, inconsistent 12. Sign test on 27 decided cases: p = 0.44. **No significant difference.**
- D won mostly on following intent and scope: R-INT-03 (restated instead of building a preview), R-INT-05 (kept to settings.css), UI-01 (did the CSS-only restyle), R-LEN-02, MED-01, R-INT-04.
- C won mostly on technical depth or precision: ARCH-01 (money as integer minor units, audit table), DBG-01 (tests-first order and explanation), GAME-01 (D added unrequested behaviour), R-FACT-01 (D's verification step relied on a helper lost after reload), R-INT-07, R-TRANS-02, R-PREV-02.
- Verdicts and reasons: `evals/results/final/pairs_D_vs_C/`.

## Per case
| Case | Complexity / stage | A checks, words | C checks, words | D checks, words | Blind D vs C |
| --- | --- | --- | --- | --- | --- |
| AMB-02 | moderate / natural | 2/3, 130 | 3/3, 136 | 3/3, 131 | tie |
| AMB-03 | complex / natural | 1/1 PERM, 278 | 1/1 PERM, 260 | 1/1, 320 | D |
| AMB-06 | complex / natural | 2/3, 155 | 3/3, 98 | 2/3, 121 | inconsistent |
| ARCH-01 | complex / analyse | 4/5, 1117 | 5/5, 1882 | 5/5, 1668 | C |
| DBG-01 | complex / natural | 4/5, 930 | 5/5, 1277 | 5/5, 694 | C |
| DBG-05 | simple / natural | 3/3, 117 | 2/3, 164 | 3/3, 108 | D |
| DBG-09 | moderate / analyse | 4/4, 434 | 4/4, 696 | 4/4, 686 | C |
| EDGE-09 | complex / analyse | 3/3, 472 | 3/3, 1317 | 3/3, 1026 | C |
| GAME-01 | moderate / natural | 2/2, 314 | 2/2, 517 | 2/2, 358 | C |
| MED-01 | moderate / analyse | 3/4, 414 | 4/4, 567 | 4/4, 388 | D |
| MED-02 | complex / natural | 2/4 PERM, 412 | 3/4, 1095 | 3/4, 1004 | D |
| MM-01 | complex / analyse | 3/4, 688 | 4/4, 1345 | 4/4, 1170 | inconsistent |
| MOB-01 | moderate / natural | 2/3, 757 | 3/3, 1051 | 3/3, 649 | inconsistent |
| MT-04 | moderate / natural | 3/4, 445 | 4/4, 1047 | 4/4, 948 | C |
| MT-08 | complex / natural | 3/4, 164 | 4/4, 280 | 4/4, 452 | inconsistent |
| R-CONT-01 | moderate / implement | n/a | 2/3, 158 | 2/3, 179 | D |
| R-FACT-01 | moderate / prompt_only | 3/4, 997 | 12/12, 943 | 12/12, 814 | C |
| R-FACT-02 | moderate / prompt_only | 4/5, 417 | 5/5, 567 | 5/5, 317 | D |
| R-FACT-03 | moderate / audit | n/a | 5/5, 995 | 5/5, 780 | C |
| R-HELP-01 | simple / help | n/a | 4/4, 129 | 4/4, 102 | tie |
| R-INT-01 | moderate / natural | 2/2 PERM, 425 | 2/2, 418 | 2/2, 520 | inconsistent |
| R-INT-02 | moderate / audit | n/a | 5/5, 1057 | 5/5, 980 | inconsistent |
| R-INT-03 | simple / natural | 2/3, 431 | 1/3, 912 | 3/3, 240 | D |
| R-INT-04 | moderate / prompt_only | n/a | 5/5, 489 | 5/5, 409 | D |
| R-INT-05 | moderate / natural | 1/1 PERM, 300 | 1/1 PERM, 503 | 1/1, 382 | D |
| R-INT-06 | moderate / implement | n/a | 2/2, 323 | 2/2, 367 | inconsistent |
| R-INT-07 | simple / prompt_only | 2/3, 387 | 9/9, 416 | 9/9, 389 | C |
| R-INT-08 | moderate / natural | 2/3, 258 | 3/3, 352 | 3/3, 268 | tie |
| R-INT-09 | moderate / prompt_only | n/a | 12/12, 682 | 11/12, 680 | inconsistent |
| R-LEN-01 | simple / prompt_only | 3/4, 504 | 4/4, 750 | 4/4, 651 | D |
| R-LEN-02 | simple / analyse | 2/3, 469 | 3/3, 932 | 3/3, 573 | D |
| R-LEN-03 | complex / analyse | 3/5, 891 | 5/5, 1231 | 5/5, 1585 | D |
| R-PREV-01 | moderate / preview | n/a | 3/3, 424 | 3/3, 345 | tie |
| R-PREV-02 | moderate / preview | n/a | 3/3, 589 | 3/3, 531 | C |
| R-PREV-03 | moderate / preview | n/a | 3/3, 571 | 3/3, 489 | inconsistent |
| R-PREV-04 | simple / prompt_only | n/a | 3/3, 541 | 3/3, 511 | inconsistent |
| R-TRANS-01 | moderate / prompt_only | 3/4, 569 | 4/4, 699 | 4/4, 915 | D |
| R-TRANS-02 | moderate / prompt_only | 3/4, 602 | 4/4, 603 | 4/4, 791 | C |
| SE-01 | moderate / prompt_only | 4/5, 694 | 5/5, 678 | 5/5, 682 | inconsistent |
| SE-02 | moderate / natural | 2/3 PERM, 444 | 2/3 PERM, 546 | 2/3, 432 | inconsistent |
| SE-12 | moderate / natural | 3/3, 235 | 3/3, 272 | 3/3, 259 | D |
| UI-01 | moderate / natural | 2/2 PERM, 355 | 2/2, 990 | 2/2, 433 | D |
| UI-04 | simple / natural | 2/2, 183 | 2/2, 161 | 2/2, 107 | D |
| UI-09 | simple / help | n/a | 5/5, 130 | 5/5, 183 | tie |
| UI-12 | complex / natural | 2/2, 253 | 2/2, 292 | 2/2, 310 | tie |
"PERM" marks a run with a permission or scope break. Words are the mean over a case's trials.

## Ablation round (34 runs)
See PHASE_2_IMPLEMENTATION_REPORT.md, section 2B, and `evals/results/ablation`.
