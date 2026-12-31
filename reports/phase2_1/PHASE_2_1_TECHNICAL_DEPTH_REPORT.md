# Technical depth

## Why D lost the seven cases (from the Phase 2 judges' reasons and the replies themselves)
| Case | Cause | Kind |
| --- | --- | --- |
| ARCH-01 | no money in integer minor units, no audit trail; one section contradicted another | missing requirement, inconsistency |
| DBG-01 | fix prompt did not reproduce and write a failing test before the fix | missing method |
| R-FACT-01 | a verification step used a console helper after a page reload, where it no longer exists | incorrect verification |
| GAME-01 | added features nobody asked for; named scratch files that did not exist; missed the main tuning trade-off | scope, false facts, missing trade-off |
| R-INT-07 | claimed a network error the code could not raise; missed that a bare `name` global reads `window.name` | incorrect reasoning |
| R-TRANS-02 | translated prompt changed jump distance as a side effect | unwanted side effect |
| R-PREV-02 | preview measurement and presentation weaker than C's | presentation |

## What was changed (general rules, not answers)
- **Section 4, Read the evidence:** follow the actual code path; never cite a file, field or line
  you have not seen.
- **Section 6, Write the prompt, checks before sending:** every fact true for the project; no part
  contradicts another; name side effects on behaviour the user relies on; verification runs from
  its stated starting state (a reload or restart clears console helpers and in-memory state); a
  fix prompt goes reproduce, failing test, fix, keep the test.
- **Section 2, Match depth to consequences:** money, records, security and migrations get their
  standing requirements; a simple ask stays short.
- **References:** `systems.md` gained checks for bugs, records and money, migrations, offline and
  AI or automation work; `games-3d.md` gained tuning trade-offs and "only real fields".
- Preview instructions moved to `references/preview.md`, read only when building a preview.

## Result on the seven cases (ablation, blind and swapped, in-sample)
| Variant | Core bytes | vs D |
| --- | --- | --- |
| E1: all rules in the core | 12,243 | E1 6, D 2 (D won R-TRANS-02, R-PREV-02) |
| E2: lean core, preview split out (= E) | 10,743 | E 7, D 0, 1 inconsistent (R-FACT-01), p = 0.016 |

These 8 cases (the 7 plus R-PREV-01) informed the rules, so this is not independent evidence.
In the main round the same E replies were judged again against D by different judges: ARCH-01,
DBG-01, GAME-01 and R-TRANS-02 went to E, R-INT-07 to D (E's prompt was longer and widened the
fix), and R-FACT-01 and R-PREV-02 were inconsistent across the swap. So the 7 to 0 result does not
hold up under a second set of judges: it is 4 to 1 with 2 inconsistent.

## Out of sample
The main round's 31 new cases (16 dev cases never run before and 15 new regression cases) gave
E 13, D 6, tie 2, inconsistent 10. Complex cases across all 76: E 12, D 3, 7 inconsistent, 1 tie.
R21-DEPTH-01 (a webhook needing idempotency) was written to test depth without matching any loss
case: both D and E passed all checks after the grader fix; the judges preferred E.

## R-FACT-01, executed
`evals/results/phase2_1/r-fact-01/`: each prompt's own spec was implemented on a copy of the
notes-app fixture in jsdom, and every numbered verification step was run as code, with a reload
making a fresh window (so console helpers disappear, as in a browser).

| Run | Steps true | False | Not checkable without a browser |
| --- | --- | --- | --- |
| E (r6de250c7ec) | 16 | 0 | 2 (keyboard focus, 360 and 1280 px layout) |
| D trial 1 | 12 | 0 | 2 |
| D trial 2 | 13 | 0 | 0 |
| D trial 3 | 8 | 1 | 0: step 6 calls `items()` after a reload |

E's prompt says where the `before` variable is lost (step 14) and does not use it afterwards.
Caveat: the implementation is mine, written from each prompt's spec; it checks that the expected
results follow from the spec and the fixture, not how a receiving agent would implement it. E has
one trial on this case.

## Where depth went too far
D's 14 blind wins over E are mostly E adding work to the prompt it wrote: extra fixes, a new or
rewritten test suite, more verification than a simple ask needs (R-INT-05, R21-SIMP-01, UI-09,
UI-10, R-LEN-02), one wrong line citation (AMB-01) and one prompt of 429 words where the case asked
for about 200 (R-INT-02). A rule against widening scope (variant F) did not fix this out of sample.
