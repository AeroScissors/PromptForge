# Phase 2 defect resolution

Status words: **Fixed (verified in simulation)**, **Fixed (static)** meaning checked by inspection or unit test only, **Partly fixed**, **Open**.

| Id | Defect (Phase 1) | Change | Evidence | Status |
| --- | --- | --- | --- | --- |
| D-01 | Preview join depends on Claude Code-only `${CLAUDE_SKILL_DIR}` | Path relative to the skill folder, variable as an example, fallback to a self-contained file or text | D built ui, game and diagram previews on the generic host (R-PREV-01..03) and on the Claude Code host; all generated previews ran in jsdom without errors | Fixed in simulation. Native runs on Codex, Gemini CLI, Antigravity and Cursor still needed |
| D-02 | No runnable harness, baseline or activation set | `evals/` harness, 115 cases, 100-query activation dev set, sealed holdouts, 40 unit tests, recorded rounds | This report set | Fixed (simulated runner). Native runners written, not executed |
| D-03 | Inconsistent routing for natural change requests | Intent table, contained-change rule, "a request for a prompt never authorises implementation" | Vint2 beat Vint1 8-0-1 blind; final round D: 0 permission breaks (C 3), R-INT-03 restated instead of building a preview, R-INT-05 stayed in settings.css (C edited settings.js) | Fixed in simulation |
| D-04 | Replies about twice the no-skill length | "Size the reply to the request" | Simple+moderate matched cases: D/A 1.02, C/A 1.33; complex kept at 849 vs A 442 | Fixed in simulation; AMB-06 went 98 → 121 words (limit 120) |
| D-05 | Unchecked facts in verification steps | Fact check before delivery | Deterministic fact cases pass for C and D alike; blind judges still found a D verification step that calls a console helper after a reload (R-FACT-01) and a wrong line number in C (R-TRANS-01) | **Partly fixed**: the rule is in place, the measurable gain is not shown |
| D-06 | Description near the limit, with product names | 954 → 802 chars, no product names | Simulated routing 50/50 recall, 0 false on dev | Fixed (no regression shown; dev set at ceiling) |
| D-07 | README incomplete; no licence | README rewritten; licence left for Aero | `test_readme_lists_every_stage` | Fixed (static). Licence: open by design, needs Aero's choice |
| D-08 | `argument-hint` incomplete | All 9 stages listed | inspection | Fixed (static) |
| D-09 | Evals ship inside the skill | Evals moved; packager ships 11 runtime files | `test_package_has_only_runtime_files`, archive listing | Fixed (static) |
| new P2-01 | Storyboard template throws, diagram template blank, when the content file is missing | Plain message, controls disabled | jsdom check of templates with no content | Fixed (DOM-level only) |
| new P2-02 | Anthropic's skill-creator validator rejects the `argument-hint` key | none (key is documented for Claude Code) | `quick_validate.py` run on B, C and D | Open: may block upload to claude.ai if that path uses the same validator (unverified) |
| new P2-03 | A Prompt only reply added a bold title line outside the fence | none | R-INT-09 trial 2 of 3 | Open (1 of 3 trials) |
| new P2-04 | Shorter replies sometimes drop useful explanation or add unrequested behaviour | none | Blind losses: DBG-01 (bare prompt, no tests-first order), GAME-01 (unrequested short hop and fall cap), ARCH-01 (money as numeric, no audit table) | Open: needs Codex review and native runs |
