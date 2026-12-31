# Phase 2 preview and platform compatibility

Evidence levels used below: **Simulated** (same-model agent in a Claude Duet cloud session), **DOM-checked** (jsdom, no layout or rendering), **Documented** (the platform's own docs, read 2026-12-31; list in Phase 1 report 12, sources 1–10), **Unverified** (no run and no doc). Nothing was run natively on any host.

## What changed
| Item | Baseline C | Candidate D |
| --- | --- | --- |
| Template location | `${CLAUDE_SKILL_DIR}/assets/<template>.html` | "this skill's `assets/` folder", shown as `SKILL_FOLDER`, with `${CLAUDE_SKILL_DIR}` named as what Claude Code expands it to |
| No shell, no templates, no rendering | text fallback | a self-contained HTML file with a minimal player, or the text fallback, and say which and why |
| Content file missing | storyboard throws on load and on every key press; diagram is blank | both show a plain message; storyboard controls disabled |

## Correction to Phase 1
The `${CLAUDE_SKILL_DIR}` dependency is a **confirmed host-specific dependency** (the variable is documented only by Claude Code). Phase 1 did **not demonstrate a runtime failure** elsewhere, and in Phase 2's simulation C still built all three previews when the brief had no such variable. Earlier wording that implied previews break outside Claude Code was too broad.

## Preview evidence
| Test | C | D | Level |
| --- | --- | --- | --- |
| Builds ui, game, diagram previews on a brief without `${CLAUDE_SKILL_DIR}` (R-PREV-01..03) | 3/3 | 3/3 | Simulated |
| Prompt only builds no preview (R-PREV-04) | pass | pass | Simulated |
| Generated preview pages run without script errors and their buttons can be pressed | 21 template pages, 0 errors (base and ablation rounds) | 7 template pages and 9 content files, 0 errors (final round) | DOM-checked |
| Templates opened without content | 2 of 4 fail (storyboard error, diagram blank) | 4 of 4 show a message | DOM-checked |
| Visual correctness, animation, canvas pixels, layout at widths | not tested | not tested | Unverified |

Syntax validation (`node --check`) and DOM checks are **not** treated as successful runtime testing in a browser.

## Platforms
| Platform | Install location (documented) | Activation | Preview step with D | Status |
| --- | --- | --- | --- | --- |
| Claude Code | `~/.claude/skills/` or project `.claude/skills/` | `/technical-prompt` or by description | Variable documented; also works from the folder description | Documented + simulated. Native run pending (2G) |
| Claude Duet | account skills reach cloud sessions (per Claude Code docs) | by description | as Claude Code in a cloud session | Unverified |
| Claude Desktop / claude.ai | upload the folder as a skill | by description | sandbox file access varies; fallback applies | Unverified. Risk: Anthropic's skill-creator `quick_validate.py` rejects the `argument-hint` key (B, C and D alike) |
| OpenAI Codex | `.agents/skills/` or `~/.agents/skills/` | `$technical-prompt`; by description only when descriptions are listed (names-only by default from CLI 0.176.0) | needs a real path; D describes one | Documented. Native run pending (2F/2G) |
| ChatGPT | desktop standalone skills; plugins elsewhere | `@technical-prompt` | many surfaces have no shell, so the fallback applies | Unverified; `openai.yaml` still lists `chatgpt` and `atlas` untested |
| Google Antigravity | `.agents/skills/`, `~/.gemini/config/skills/`, `~/.agents/skills/` | by description | no variable; folder path works | Documented. 46 KB per-read ceiling: diagram.html is 62 KB but the skill says never to read templates |
| Gemini CLI | `.gemini/skills/`, `.agents/skills/`, `~/.gemini/skills/` | `activate_skill` after a consent prompt | skill folder is added to allowed paths | Documented; unverified |
| Cursor | `.agents/skills/`, `.cursor/skills/`; also reads `.claude/skills/`, `.codex/skills/` | by description | no variable | Documented; unverified |
| Other agents | paste SKILL.md | none | fallback | Manual use |

## Decision
One shared SKILL.md, no per-platform forks: no evidence shows a need for them. Recommended cross-tool location where one copy is wanted: `.agents/skills/technical-prompt/`.

## Tests still needed per platform
Preview from each template; Prompt only with no edits; activation on dev and sealed holdout; Export skill archive contents. Details: PHASE_2_NATIVE_TEST_PLAN.md.
