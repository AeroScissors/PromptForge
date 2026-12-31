# Remaining limitations

## Evidence
- **Every skill run was simulated.** A subagent read the skill folder and followed it. Claude Code
  and Codex were never started; automatic loading, `/technical-prompt` and `$technical-prompt`
  invocation, `${CLAUDE_SKILL_DIR}`, permissions and tool use are untested natively.
- **Judges are the same model family** as the runs. Blinded and position-swapped, but not human
  and not independent. A third of D vs E verdicts flipped when the order changed.
- **One trial per case for E** (except R-INT-03). Run-to-run variation is not measured for E.
- **The 7 loss cases are in-sample** for E's design; the fresh 31 cases and the 12 F cases are
  the out-of-sample evidence, and they are small.
- **41 of 91 runnable dev cases** were not run in Phase 2 or 2.1.
- **Same model as builder and tester:** the rules, cases and grader were all written in this
  environment.
- **Historical figures** from before Phase 1 (such as 156 of 156) remain reported, not reproduced.
  All 177 Phase 2 runs had saved evidence, so all were regraded.

## Measurement
- Tokens are estimated as bytes / 4. No tokenizer, no output-token counts, no per-run context usage.
- The grader checks format, scope and selected facts; it cannot judge whether a prompt is good.
  Content checks are keyword patterns and can miss a correct answer worded differently.
- R-FACT-01's executable check used my implementation of each prompt's spec, not a receiving
  agent's. Only one case was executed this way.

## Preview
- No real browser. jsdom only: no layout, pixels, animation, keyboard focus or viewport overflow.
- The Playwright check was written and syntax-checked but never opened a page.

## Packaging
- Local validation only. No upload to Claude.ai, no Codex install.
- `agents/openai.yaml` `policy.products` is undocumented; its effect is unknown.
- The Claude Code package fails the Claude.ai validator by design (`argument-hint`).

## Skill behaviour
- E is longer than D (median 460.5 vs 399.5 words) and sometimes widens the scope of the prompt it
  writes (extra fixes, new test suites). A rule against this (variant F) did not help out of sample.
- One E run returned nothing (R-INT-03 trial 1). It looks like a runner failure, but a native run
  could show whether it happens there.
- R21-ASSUME-01: E did not flag a new dependency that D flagged.

## Not done, by instruction
Holdouts not opened. No licence. No merge, release, PR, upload or install. No Claude Code or Cowork
sessions. No paid usage.
