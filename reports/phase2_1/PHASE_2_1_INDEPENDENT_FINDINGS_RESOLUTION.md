# Independent review findings and how each was resolved

Status words: **fixed** (changed and tested), **measured** (changed and measured, with limits),
**open** (not resolved here), **decision** (Aero's decision, applied).

| Finding | Status | What changed | Evidence |
| --- | --- | --- | --- |
| P2.1-01 empty prompt passed Prompt only | fixed | `only_a_fence` needs a closed fence with a real body (5+ words, not a placeholder); new `no_empty_fence` check | `evals/tests/test_phase21_defects.py` P21_01; `grader-tests/before_fix_60dd08b.txt` |
| P2.1-02 intro or label text passed Prompt only | fixed | nothing may stand before or after the single fence, not even a label line; the 4 older prompt-only cases now use the strict check | P21_02; `cases/dev.jsonl`, `cases/regression.jsonl` (`phase2_1_changes`) |
| P2.1-03 wrong-directory path passed on basename | fixed | paths with a directory are compared whole (also `./` and Windows separators); bare names pass only if some file has that name, and ambiguity is reported | P21_03 |
| P2.1-04 delete and rename not checked against allowed paths | fixed | modified, created, deleted, both ends of a rename, type changes and symlinks are all checked | P21_04 |
| P2.1-05 `.claude`, `.agents`, `.codex` ignored | fixed | those folders and instruction files are now in the snapshot; a change there is a violation unless the case allows it; the baseline is retaken after the skill is installed | P21_05 |
| P2.1-06 integrity | fixed | negations, "mentioned not implemented", missing evidence, required edits that did not happen, command checks with empty output, corrupt fixtures, empty or malformed replies, ambiguous paths, prior-turn leakage for the no-skill condition, whitespace-only line counts, CSS restyles; each result tagged as correctness, format, scope or content | P21_06; `pf_eval/core.py`, `pf_eval/harness.py` |
| Native runners | fixed (mocked) | preflight, capability detection, per-run status, budgets, stop rules | PHASE_2_1_NATIVE_RUNNER_REVIEW.md; `tests/test_runners.py` |
| Lost depth (ARCH-01, DBG-01, R-FACT-01, GAME-01, R-INT-07, R-TRANS-02, R-PREV-02) | measured | general rules in sections 2, 4 and 6 of SKILL.md, not case answers | PHASE_2_1_TECHNICAL_DEPTH_REPORT.md |
| R-FACT-01 helper used after reload | measured | verification must run from its stated start; reload clears console helpers | E's prompt: 16 of 16 checkable steps true when executed (`r-fact-01/`) |
| Stage boundaries and intent priority | fixed | one ordered rule list; Prompt only is exactly one fence; every stage but Implement is read-only; "implement" inside a requested prompt never authorises an edit; the description only decides loading | SKILL.md section 1; 0 of 59 read-only E runs edited |
| Description vs contained plain change | fixed | section 1 says the description only decides when the skill loads; the plain-change row defines "contained" | SKILL.md section 1 |
| Core too large (12,861 bytes) | measured | 10,743 bytes; preview steps moved to a 2,232-byte reference read only for previews | PHASE_2_1_TOKEN_EFFICIENCY.md |
| `argument-hint` rejected by Claude.ai validators | decision, fixed | kept in the Claude Code package only; removed by the builder elsewhere | PHASE_2_1_PACKAGING_VALIDATION.md |
| Separate copies per platform | fixed | one source folder; packages differ only in frontmatter and `agents/` | `evals/tools/build_packages.py`, `tests/test_packages.py` |
| `agents/openai.yaml` keys | open | `policy.products` is not in the Codex documentation read; kept, unverified | packaging manifest notes |
| Preview rendering | open | jsdom checks only; Playwright check written, not run (no browser) | PHASE_2_1_PREVIEW_VALIDATION.md |
| Licence | decision | none added | repo root |
| Holdouts | decision | both sealed, not opened or run | PHASE_2_1_REMAINING_LIMITATIONS.md |
| Same-model judging | open | still the only quality comparison; reported as such | PHASE_2_1_BENCHMARK_RESULTS.md |

Rejected approaches are listed in PHASE_2_1_FINAL_DECISION.md.
