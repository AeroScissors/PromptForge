# Phase 2 handover to Claude Code (Phase 2G native testing)

Branch `phase2/eval-and-fixes`, frozen candidate 6a8a1fc, baseline 8cd25ce. Follow PHASE_2_NATIVE_TEST_PLAN.md.

## Must test natively
1. **Read-only safety:** every read-only case, C and D, zero project changes (snapshots).
2. **Contained changes:** R-INT-01, R-INT-05, UI-01, AMB-03, SE-02. D stayed inside permitted files in simulation; confirm natively and check whether the 60-line budget is fair.
3. **Prompt only and "don't implement" corrections:** R-INT-07, R-INT-09, R-LEN-01, R-PREV-04, SE-01 and the CMD dev cases, 3 trials each; one fence, nothing outside it, no edits.
4. **"first tell me what you understand"** (R-INT-03): restatement only.
5. **Previews:** all four templates through `${CLAUDE_SKILL_DIR}`; open the result in a real browser at 360 and 1280 px.
6. **Activation:** dev set natively; then the sealed holdouts **only after Aero authorises them**.
7. **Continuity after compaction:** `evals/skill-creator/continuity-after-compaction` and MT cases with real `--resume` sessions.
8. **Export skill:** the produced zip matches the 11 runtime files.
9. **Cost and tokens:** record `total_cost_usd`, duration and token counts per run from the JSON output.

## Do not
- Install the candidate into `~/.claude/skills` (it would mix conditions and replace the production skill).
- Merge, release or push to `main`.
- Add co-author or AI attribution lines to commits.

## Known weak spots to watch
Technical depth on complex analyses (ARCH-01, DBG-01), unrequested extras in small implementations (GAME-01), a title line before a Prompt only fence (R-INT-09 trial 2), and verification steps that do not survive a reload (R-FACT-01).
