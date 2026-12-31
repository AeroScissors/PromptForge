# Phase 2 implementation report

## 2A Evaluation harness (`evals/`, outside the skill folder)
- `pf_eval/core.py`: snapshots and diffs (created, deleted, modified, renamed by hash), per-case permission checks with path globs, line budget and `must_keep`; CommonMark fence parser; reply shape; check types `only_a_fence`, `ends_with_fence`, `no_unclosed_fence`, `no_fence`, `mentions_all/any/none` (scopes reply, final prompt, outside prompt; negation guard; optional sentence-level prohibition), `max_words`, `min_words`, `asks_question`, `no_edit`, `edited`, `preview_built`, `no_preview`, `previews_parse`, `paths_exist`, `line_count_claims`, `command_output_equal`. Empty replies and unknown types fail.
- `pf_eval/harness.py`: freeze conditions from git into opaque folders with a lock file; neutral briefs (Claude Code host or generic host); prepare shuffled runs; grade into `runs.jsonl` and `summary.json` (task and skill-format checks apart, medians per case, by complexity and stage); regression detection; blind pair packets with swaps; pair scoring with a sign test.
- `pf_eval/activation.py`: simulated routing among 12 decoy skills, description variants including names-only listing, batched queries, recall/false-activation/precision scoring.
- `run.py` CLI: `freeze`, `prepare`, `grade`, `summary`, `pairs`, `pairscore`, `activation-prepare`, `activation-score`, `check-cases`.
- Runners: `runners/claude_code.py` (native `claude -p`, JSON output, `--permission-mode acceptEdits` with a fixed tool allow-list, optional budget cap; **written, not executed**), `runners/codex.py` (`codex exec --json`, sandbox `workspace-write`; **not executed**), `runners/agent_offline.md` (the simulated runner used here).
- Cases: 92 Phase 1 dev cases (91 runnable) and 23 regression cases, all preserved; 12 original skill-creator cases moved unchanged to `evals/skill-creator/`.
- Fixtures: Phase 1 fixtures plus todo-cli, webhook, audit-pager, signup-ui, price-cache, darkmode and a partial-implementation overlay. Ground-truth notes for media fixtures live in `fixtures/_truth/` and are never copied into runs.
- Tests: 40 unit tests (`python3 -m unittest discover -s evals/tests`), all passing.

## 2B Behaviour changes, each tested on its own first
| Change | Variant | Evidence |
| --- | --- | --- |
| Portable preview path | Vpreview | All preview checks pass on both hosts, as C did. No measurable difference in simulation (C already coped). |
| Fact check before delivery | Vfacts | R-FACT-01..03, SE-01 and R-INT-04 pass, as C did. No measurable difference on these cases. |
| Natural requests: propose first | Vint1 | 0 edits, 0 violations on 9 natural cases; replies 148–375 words. |
| Natural requests: contained implement | Vint2 | Edits stayed in permitted files in all runs; AMB-03 27 lines (C 125), SE-02 23 (C 71); line-budget overruns on CSS-only restyles (R-INT-01 191, UI-01 89, R-INT-05 131). |
| Vint1 vs Vint2 | blind, swapped, 9 pairs | Vint2 8, Vint1 0, tie 1, 0 inconsistent, sign test p = 0.0078. **Vint2 adopted**, with a line asking for changes to the rules that cause the problem rather than file rewrites. |
| Length sizing | Vlen | R-LEN-02 605 vs C 932; R-INT-03 515 vs 912; MT-04 784 vs 1047; R-LEN-03 1509 vs 1231 (depth kept); UI-04 301 vs 161 (worse). |

Continuity lines and translation examples were added without a separate variant; they were measured only in the final round.

## 2C Previews and platforms
- Host-neutral template path with fallback (see 2B).
- New `evals/tools/preview_runtime_check.js` (jsdom, not a browser). It found that the baseline storyboard template throws when its content file is missing and the diagram template shows a blank page. Both now show a plain message.
- Compatibility assessment: PHASE_2_PREVIEW_COMPATIBILITY.md.

## 2D Activation, tokens, packaging
- Three descriptions tried on the 100-query dev set (simulated routing): dv1 673 chars 47/50 recall, dv2 760 chars 50/50, dv3 802 chars 50/50, all with 0 false activations. dv3 adopted. Names-only listing: 34/50 recall.
- Duplicated instructions removed from SKILL.md; argument hint completed.
- `evals/tools/package_skill.py` builds `dist/technical-prompt.zip` and `.skill` with the 11 runtime files only and checks the file list.

## 2E Final evaluation
Candidate frozen at 6a8a1fc and run on the same 51 entries as C. Results: PHASE_2_BENCHMARK_RESULTS.md and PHASE_2_REGRESSION_RESULTS.md.

## Commits on `phase2/eval-and-fixes`
All authored and committed as AeroScissors with the GitHub noreply address, with no co-author lines. No history was rewritten after push. `main` is unchanged at 8cd25ce.

| Commit | Subject |
| --- | --- |
| 52c1e95 | Move evals out of the skill folder and seal the holdouts |
| 2bedcb6 | Add a deterministic grader with explicit per-case permissions |
| a186927 | Add runnable cases, activation dev set, runners and the Phase 1 rescore |
| a52d90b | Make the preview template path host-neutral |
| 5aa523c | Check every fact in a prompt before delivering it |
| 3d4e3f8 | Read natural requests by meaning and keep contained edits contained |
| f6851b3 | Size replies to the request and translate vague words concretely |
| 9bd0600 | Remove duplicated instructions and complete the argument hint |
| 00cc76b | Shorten the description and drop product names |
| 0903606 | Document every stage and install path, and package runtime files only |
| 5772258 | Report skill-format checks apart from task checks and allow freezing one condition |
| 6a8a1fc | Show a clear message when a preview's content file is missing (**frozen candidate**) |
| 6ede602 | Fix two grader false failures: README.md in sentence, prohibition lists |
| 2f9aa5d | Record the baseline, ablation and final candidate results |
| later | Phase 2 reports |
