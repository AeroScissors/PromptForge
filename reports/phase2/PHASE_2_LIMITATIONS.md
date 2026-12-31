# Phase 2 limitations

1. **Simulated, not native.** Every run was a same-model general-purpose agent told the skill is installed. No host discovered, listed, activated or loaded the skill natively. Results may differ in Claude Code, Codex and the others.
2. **Same model everywhere.** Runs and judges were the same model (Opus 5.5). Same-model judges can favour their own style (Panickssery et al. 2024). No independent grader was used.
3. **One trial per case** except three cases with three trials. Rates are not estimated; the pairwise sign test (p = 0.44) does not show a difference.
4. **Sample.** 45 of 114 runnable development and regression cases were compared for C and D; A ran 33, B 8. The full 91 runnable dev cases were not run.
5. **Holdouts not run.** The 54-query activation holdout and the 38-case benchmark holdout are sealed and were not executed, as the brief requires without separate authorisation.
6. **Activation ceiling.** The dev set gives 50/50 for most variants, so it can show only that nothing regressed. The chosen description was picked on the same set.
7. **Grader changes after seeing results.** Two grader fixes were made after the candidate round. They were applied to every round and both versions are kept, but they changed only D's numbers (+2 checks).
8. **Ablation interactions.** Changes were tested one at a time on small sets (34 runs). Their combination was tested only in the final round. The "rather than rewriting a file" refinement, continuity lines and translation examples had no isolated test.
9. **Previews.** jsdom runs scripts and presses buttons but has no layout, canvas pixels or media. No visual check was made in a real browser.
10. **Tokens are estimates** from byte counts.
11. **Environment.** Runs happened in a cloud container; fixtures are small synthetic projects. Real repositories are larger and messier.
12. **Borderline labels.** Some activation and check labels are judgement calls (for example "make the hero section look premium" as should-not-trigger; 120- and 150-word limits on short cases).
13. **Historical figures** (156/156, 27/30, 0/30, 16-11-3, ~$0.183, ~53 s) remain historically reported but independently unverified.
14. **Session-local work folders.** The run folders (`/tmp/pfr`) existed only in this session; the evidence archive keeps the replies, diffs, previews and grades from them.
