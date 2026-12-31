# Phase 2.1 executive summary

Repository AeroScissors/PromptForge, branch `phase2/eval-and-fixes`. `main` is unchanged at
8cd25cea4c7f4e9fa0c65d4a3307aa06017f6514. Nothing was merged, released, uploaded or installed.

**Candidate E is frozen at skill commit 55364ca6d6ac9c5cb7a89f409ba734e32681f2f2 (the `technical-prompt/` folder has not changed
since).** Later commits on the branch change only the evaluation harness, tests, packaging,
results and reports. The branch head at hand-over is 24190ac or later; the exact commit is in the Source archive's `MANIFEST.txt`.

## What was done
1. **Grader corrected.** The six defects in the independent review (P2.1-01 to 06) were each
   reproduced by a test first: 26 failures and 5 errors on the old grader (60dd08b). All 119 tests
   now pass. One more false failure found during the main round ("for example
   migrations/001.sql" counted as a wrong path) was fixed the same way.
2. **Old outputs regraded.** All 177 Phase 2 runs were regraded from their saved diffs. Verdicts
   changed only for CSS restyles (now a flag, not a violation) and for the stricter Prompt only
   rule (C failed it twice, A failed it). No D vs C conclusion changed.
3. **Native runners hardened, mocked only.** Preflight, capability detection, per-run status,
   budget and run limits, failure classification and stop conditions, tested against fake
   executables. No native run was made.
4. **Candidate E built.** Explicit decision order, strict Prompt only, read-only stages, deeper
   checks in the prompt-writing step (facts, side effects, verification from the stated start),
   preview instructions moved to `references/preview.md`. Core SKILL.md 10,743 bytes (D 12,861,
   production C 9,686).
5. **Measured.** Simulated skill runs (subagents told to follow the skill; not Claude Code or
   Codex): 77 E runs and 82 D runs on 76 cases, including 16 dev cases never run before and 15
   new regression cases. Holdouts stayed sealed.
6. **Packages.** One builder makes Claude Code, Codex, Claude.ai, universal and `.skill` packages
   from the one folder. All pass the builder's checks, and two clean builds give the same SHA-256.

## Results

> **Phase 2.1.1 correction.** The medians in this report are full-dataset descriptive statistics, each over its own cases (C 45, D 76, E 76), so they do not compare E with C. On the 45 cases all three completed: C 567, D 452, E 579 words; E is shorter than C on 28 of 45 (median paired difference -33 words). E's 59 read-only attempts are 58 completed and 1 incomplete (R-INT-03 trial 1, no project edit). See `reports/phase2_1_1/PHASE_2_1_1_STATISTICAL_CORRECTIONS.md`.
| | C (production) | D (Phase 2) | E (Phase 2.1) |
| --- | --- | --- | --- |
| Cases / runs | 45 / 51 | 76 / 82 | 76 / 77 |
| Edits during read-only stages | 0 / 41 | 0 / 64 | 0 / 59 |
| Runs breaking edit scope | 3 | 0 | 0 |
| Prompt only: exactly one fence | 14 / 16 | 23 / 24 | 18 / 18 |
| Task checks passed | 138 / 143 | 214 / 222 | 203 / 208 |
| Median reply words | 567 | 399.5 | 460.5 |

Blind, position-swapped comparison of D and E on all 76 cases (same model family as judge, not
human review): **E 31, D 14, tie 7, inconsistent 24** (sign test p = 0.016). E won 12 of 15
consistent complex cases. On the 7 Phase 2 loss cases E beat D 7 to 0 (one inconsistent) in the ablation, and 4 to 1 (two
inconsistent) when the main round's judges saw them again; those cases shaped E, so both are in-sample.

## What did not improve
- E is **longer than D** (median 460.5 vs 399.5 words), most on prompt-only and verification
  tasks. D's 14 wins are mostly E widening the scope of the prompt it wrote, or running long on
  simple asks.
- One E run returned nothing (a runner failure); its retry passed. Both are counted.
- Variant F, aimed at E's scope and length losses, lost to E out of sample (E 6, F 4) and was
  reverted.

## Not shown
No native Claude Code or Codex run, no upload to Claude.ai, no real-browser preview, no human
review, holdouts unopened. **The skill is not production-ready.** See
PHASE_2_1_FINAL_DECISION.md and PHASE_2_1_REMAINING_LIMITATIONS.md.
