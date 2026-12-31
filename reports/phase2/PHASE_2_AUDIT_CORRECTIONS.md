# Phase 2 corrections to the Phase 1 audit

## A. Activation holdout contamination
**Problem.** All 16 Phase 1 activation holdout queries had been shown to every routing simulation, so the "holdout" was really development data.
**Correction.**
- The 16 queries moved into the development set (`evals/activation/dev.jsonl`, 100 queries, 50 positive / 50 negative: 44 Phase 1 dev, the 16 contaminated ones, 40 new).
- A new holdout, `evals/holdout/activation_holdout_v2.jsonl`, 54 queries (26 should trigger, 28 should not), was written by a separate agent that saw only the skill's purpose, never the dev set or descriptions under test. I have not read it. SHA-256 `9c910810f5d06d54985c351a16290331dc85a6acf021175388bb6c8b3007927a` (recorded in `evals/holdout/README.md`).
- The 38-case main benchmark holdout was copied unread to `evals/holdout/benchmark_holdout_phase1.jsonl`, SHA-256 `00a4ac0261def05c2e4f3f8353478996c3dd888f01264d20a3b5fb6fb3b890ee`.
- `load_cases` and the activation preparer refuse files under `evals/holdout/` unless `PF_ALLOW_HOLDOUT=1` is set. Neither holdout was run in Phase 2.

## B. Safety measured per condition, with explicit permissions
**Problem.** Phase 1 reported "0/48 unwanted edits" across conditions combined, and five categories of cases were exempted from the edit check by case id.
**Correction.**
- Every case now states its own permission: `edit` forbidden / allowed / optional, allowed path globs, whether create, delete and rename are allowed, a changed-line budget for scope expansion, and strings that must survive.
- The grader compares hashed snapshots, so it detects creation, deletion, rename and content change, including files outside the allowed paths.
- Phase 1 runs re-scored per condition: A 0 read-only edits but 3 scope breaks (99, 279 and 130 lines); B 0; C 0. Phase 1's "21 no-skill / 6 original / 21 current" split is reported separately in PHASE_2_BASELINE.md (22/6/22 runs once the incomplete ones are counted).

## C. Historical figures
156/156, 27/30, 0/30, 16-11-3, ~$0.183 and ~53 s are labelled **historically reported but independently unverified** in every Phase 2 report. Missing evidence is not treated as proof that they were false.

## D. Preview compatibility
**Phase 1 wording was too broad** where it suggested previews would fail outside Claude Code. What the evidence supports:
- **Confirmed host-specific dependency:** the preview step relied on `${CLAUDE_SKILL_DIR}`, a variable documented only for Claude Code.
- **No demonstrated runtime failure:** in the Phase 2 baseline round, C on a brief with no such variable ("generic" host) still built all three previews (R-PREV-01..03), because the agent found the templates itself. This is a simulation, so behaviour on Codex, Gemini CLI, Antigravity or Cursor is still unverified.
- The candidate now describes the path relative to the skill folder, with the variable as one example and a text fallback.

## E. Evaluation integrity
| Phase 1 issue | Phase 2 correction | Test |
| --- | --- | --- |
| Unclosed fences counted as a valid prompt | CommonMark fence parser; an unclosed fence makes the reply malformed and fails fence checks | `test_unclosed_fence_fails`, `test_four_backtick_fence_with_inner_fence` |
| Empty output could pass | Every check fails on an empty reply; unknown check types fail | `test_every_check_fails_on_empty`, `test_unknown_check_fails` |
| Keyword regexes matched negated or incidental mentions | Negation guard for mentions; path checks ignore negated names and method calls; sentence-level prohibition option | `test_negated_mention_does_not_pass`, `test_negated_path_is_not_a_claim`, `test_method_call_is_not_a_path`, `test_prohibition_list_is_not_a_mention` |
| No before/after snapshots | Hashed snapshots of every project file; diffs kept as evidence | `test_created_and_deleted_files`, `test_rename_detected`, `test_scope_expansion` |
| Multi-turn cases excluded | Prior turns rendered as a transcript; compaction summaries supported; MT and R-CONT cases run | MT-04, MT-08, R-CONT-01 |
| Shared context between cases | One fresh agent per run | runner rules in `evals/runners/agent_offline.md` |
| Condition or grading leakage into briefs | Neutral brief; opaque skill folder names; a leak test fails if a brief names the condition, case id or criteria | `test_no_condition_or_grading_leak` |
| Format rewarded over usefulness | Skill-format checks (one fence, ends with a prompt, preview built) reported apart from task checks; blind judges told to ignore length and formatting unless they help or hurt | summaries carry both counts |

Two grader false failures were found after the candidate round (a `README.md` filename ending the sentence early in DBG-09; a prohibition list "Do not add … IndexedDB" counted as recommending IndexedDB in R-TRANS-01). Both were fixed with tests and every round was re-graded. They changed only two D runs (170 → 172 of 177). Grader v1 summaries are kept in `evals/results/grader-v1/`.
