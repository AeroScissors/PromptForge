# Phase 2.1 final decision

> **Phase 2.1.1 correction.** The medians in this report are full-dataset descriptive statistics, each over its own cases (C 45, D 76, E 76), so they do not compare E with C. On the 45 cases all three completed: C 567, D 452, E 579 words; E is shorter than C on 28 of 45 (median paired difference -33 words). E's 59 read-only attempts are 58 completed and 1 incomplete (R-INT-03 trial 1, no project edit). See `reports/phase2_1_1/PHASE_2_1_1_STATISTICAL_CORRECTIONS.md`.

**Decision: freeze candidate E (skill folder at commit 55364ca6d6ac9c5cb7a89f409ba734e32681f2f2) for final independent validation.
It is not production-ready.** It should next be tested natively in Claude Code and Codex, and only
then against the two sealed holdouts, with Aero's approval.

## 1. Which independent Codex findings were confirmed?
All six grader defects, P2.1-01 to P2.1-06, were reproduced: 47 new tests gave 26 failures and
5 errors on the Phase 2 grader (60dd08b). The runner concerns were confirmed by reading the code
(no per-run status, per-run budget read as a total, no capability check, personal skill copies
not detected). The R-FACT-01 defect was confirmed by executing the step: D's trial 3 calls a
console helper after a reload. The `argument-hint` rejection was confirmed with the skill-creator
validator.

## 2. Which were corrected?
All six grader defects (all 119 tests pass); the runner issues (mock-tested only); the R-FACT-01
verification rule; the stage-priority and Prompt only rules; the description vs contained-change
ambiguity; per-platform packaging from one source. Not corrected: preview rendering cannot be
verified here, and `agents/openai.yaml`'s undocumented key is kept, not resolved.

## 3. Did the corrected grader change previous conclusions?
No. Regrading all 177 Phase 2 runs changed verdicts only for CSS restyles (now flags) and for
strict Prompt only, where C and A lost passes and D kept all of them. D's lead over C on safety
stands. One more false failure found later changed one D verdict in this phase's main round.

## 4. Is Phase 2.1 genuinely better than Phase 2?
On the available evidence, modestly yes, with caveats. Blind, swapped judging over 76 cases:
E 31, D 14, tie 7, inconsistent 24 (p = 0.016); on the 31 new cases E 13, D 6. Deterministic
checks are about level (E 97.6% of task checks, D 96.4%), both with zero read-only edits and zero
scope breaks. The judges are the same model family, a third of verdicts flipped with order, and
there is one E trial per case, so this is suggestive, not proof.

## 5. Has technical depth recovered?
Partly. Complex cases went E 12, D 3. The seven Phase 2 losses went E 7 to 0 in the ablation but
4 to 1 (2 inconsistent) when judged again; R-INT-07 still went to D. E's R-FACT-01 verification
is correct when executed (16 of 16 checkable steps). These cases shaped E, so they are in-sample.

## 6. Has unnecessary verbosity remained controlled?
Not fully. Median reply length rose from 399.5 (D) to 460.5 words (E), still below C's 567.
Simple cases moved little (187 to 199), but E was longer than D by more than 10% on 37 of 76
cases, and D won several cases where E padded simple asks or widened a prompt's scope. Variant
F, written to fix this, lost to E out of sample (E 6, F 4) and was reverted.

## 7. Has overall instruction overhead decreased?
Against D, yes: core SKILL.md 12,861 to 10,743 bytes (about 3,215 to 2,686 estimated tokens,
-16.5%), with 2,232 bytes of preview steps loaded only for previews. Against production C (9,686
bytes) it is still 10.9% larger. The description is 802 characters (C 954). Total model usage per
task was not measured, and E's longer replies offset part of the saving.

## 8. Are the generated packages structurally compatible with their intended platforms?
Structurally, by local checks: all five packages pass the builder's validation, build
reproducibly (identical SHA-256 from two clean copies and from git), and the Codex, Claude.ai,
universal and `.skill` packages pass skill-creator's validator. The Claude Code package fails it
only because of `argument-hint`, as intended. No package was uploaded or installed, so platform
acceptance is not shown.

## 9. What remains unverified?
Native behaviour in Claude Code and Codex; automatic activation; real-browser previews; Claude.ai
upload; `policy.products`; output tokens; run-to-run variation for E; quality as judged by people;
the 41 dev cases not run; both holdouts.

## 10. What must native Claude Code and Codex test?
Skill loading (explicit and automatic, including Codex 0.176+ without descriptions); read-only
stages with edit tools available; strict Prompt only; preview building from the skill folder;
`argument-hint` in Claude Code; `agents/openai.yaml` in Codex; the native runners' preflight,
status and stop rules against real failures; then D vs E on the 76 cases and, with approval, the
holdouts. Details in PHASE_2_1_NATIVE_VALIDATION_PLAN.md.

## 11. Is the candidate ready to be frozen for final independent validation?
Yes, as a candidate for validation, not as a release. It is frozen at 55364ca; nothing in
`technical-prompt/` changed after that commit.

## Trade-offs
- More depth and more checks in prompts, at the cost of longer replies on some simple asks.
- A smaller core by moving preview steps out, at the cost of one more file read when previewing.
- A stricter grader lowers some old scores; two narrow leniencies (CSS restyle flags, "for
  example" paths) each have a test and are listed so they can be challenged.

## Rejected approaches
- **E1**, all new rules in the core (12,243 bytes): judged worse than the lean E2.
- **F**, a rule against widening scope plus a simple-check size rule: better in-sample, worse on
  fresh cases; reverted.
- **Relaxed line limit** (three times the case limit): hid real scope breaks by C; reverted.
- **Separate SKILL.md copies per platform**: not built; the builder transforms one source.
- **Downloading a browser** for preview checks: not done; the Playwright script is ready instead.
