# Phase 2.1.1 statistical corrections

Source: saved Phase 2.1 rows (`evals/results/phase2_1/main/all_rows.jsonl`), recomputed by
`evals/tools/length_stats.py` into `evals/results/phase2_1_1/length_stats.json`. **No run was repeated.**
All rows are simulated runs (an agent following a neutral brief), not native host runs. A case counts once:
its value is the mean of its completed trials.

## The correction
Phase 2.1 said E's median reply was 461 words against production C's 567. Those medians are over
different cases (E: 76 cases; C: the 45 cases it was run on), so they do not compare E with C.

On the **45 cases that C, D and E all completed**:

| | C production | D Phase 2 | E Phase 2.1 |
| --- | --- | --- | --- |
| Median of per-case means (words) | 567 | 452 | 579 |

Paired, case by case, on the same 45 cases:

| Comparison | Shorter | Longer | Same | Median paired difference | Median ratio |
| --- | --- | --- | --- | --- | --- |
| E vs C | 28 | 17 | 0 | -33 words | 0.93 |
| E vs D | 17 | 27 | 1 | +33 words | 1.05 |
| D vs C | 33 | 12 | 0 | -77 words | 0.89 |

Both findings stand together: E's median on these 45 cases is slightly **higher** than C's (579 vs 567),
yet E is **shorter than C on most of the cases** (28 of 45) and the typical case got 33 words shorter. The
median of the values and the median of the differences answer different questions. **It cannot be said that
E reduces median output length against production**; on matched cases E's typical case is somewhat shorter
than C's, and longer than D's.

By complexity, matched cases (median words C / D / E; cases where E is shorter than C):
simple 9 cases, 416 / 240 / 199, 7 of 9; moderate 26 cases, 569 / 461 / 523, 16 of 26; complex 10 cases,
1,163 / 849 / 833, 5 of 10.

## Full-dataset descriptive statistics (each over its own cases, not comparable)
| Condition | Cases | Median of per-case means | Rounds |
| --- | --- | --- | --- |
| A no skill | 33 | 425 | Phase 2 |
| B original | 8 | 646.5 | Phase 2 |
| C production | 45 | 567 | Phase 2 |
| D Phase 2 | 76 | 399.5 | Phase 2 and Phase 2.1 |
| E Phase 2.1 | 76 | 460.5 | Phase 2.1 |

E vs D over all 76 shared cases: E longer on 50, shorter on 25, same on 1; median paired difference +36.5
words, median ratio 1.10 (as Phase 2.1 reported).

## Runs, failures and retries
| | Attempts | Completed | Failed or incomplete | Successful retries |
| --- | --- | --- | --- | --- |
| C | 51 | 51 | 0 | 0 |
| D | 82 | 82 | 0 | 0 |
| E | 77 | 76 | 1 (R-INT-03 trial 1) | 1 (R-INT-03 trial 2) |

**Read-only attempts for E: 59 = 58 completed + 1 incomplete.** The incomplete attempt (R-INT-03 trial 1)
made no detected project edit, and none of the 59 edited the project. "0/59 read-only edits" in Phase 2.1
is true, but it covers 58 completed replies, not 59. C: 41 read-only attempts, all complete, none edited.
D: 64, all complete, none edited.

## Depth is separate from length
Length is reply words only. The Phase 2.1 technical-depth work (`PHASE_2_1_TECHNICAL_DEPTH_REPORT.md`) is a
separate profile: on the seven targeted weak cases blind judges preferred E 4, D 1, with 2 inconsistent,
and R-FACT-01's checkable verification steps were all true for E (16 of 16). Neither result depends on, or
explains, the length numbers above. A longer reply is not evidence of more depth.

## Limits of the judging behind the Phase 2.1 preferences
- The judges were the same model family as the agents that produced the replies. A judge can share the
  producer's preferences, for example for a certain structure or length.
- Each pair was judged twice with positions swapped. **24 of 76 pairs were inconsistent** (the verdict
  followed the position, not the reply) and count as ties; 31 E wins, 14 D wins, 7 ties, two-sided sign test
  p = 0.016 over the 45 decided pairs (as Codex reproduced). A third of the pairs being order-dependent
  means the decided pairs carry real noise.
- The C rows come from the Phase 2 round and were regraded with the Phase 2.1 grader; the E rows come from
  the Phase 2.1 round. Same simulated host, different rounds and briefs.
- None of these numbers says anything about native Claude Code or Codex behaviour.

## What the Phase 2.1 reports should be read with
`reports/phase2_1/PHASE_2_1_TOKEN_EFFICIENCY.md` and the executive summary quote "Median 400 to 461 words
(prod 567)". Read that as full-dataset descriptive statistics over different case sets. The matched
comparison is the one above.
