# Phase 2 changed files (8cd25ce → candidate 6a8a1fc, plus evaluation commits)

## Runtime skill files (what users install)
| File | Change | Bytes C → D |
| --- | --- | --- |
| technical-prompt/SKILL.md | Description, argument hint, intent table, contained-change rule, length sizing, continuity, translation examples, host-neutral preview path and fallback, fact check | 9,686 → 12,861 |
| technical-prompt/assets/storyboard.html | Message and disabled controls when the content file is missing | 18,207 → 18,570 |
| technical-prompt/assets/diagram.html | Message when no diagram block is found | 61,944 → 62,239 |
| technical-prompt/assets/game.html, ui.html, icon.svg | unchanged | |
| technical-prompt/agents/openai.yaml | unchanged (still lists chatgpt and atlas; untested) | |
| technical-prompt/references/*.md (4 guides) | unchanged | |
| technical-prompt/evals/ (12 cases) | moved to evals/skill-creator/ unchanged | removed from the install |

## Repository files
| Path | Change |
| --- | --- |
| README.md | All 9 stages, natural requests, per-tool install table marked untested, contents, "No licence has been chosen yet." |
| .gitignore | new: `__pycache__/`, `*.pyc`, `dist/` |
| evals/ | new harness, cases, fixtures, activation sets, sealed holdouts, runners, tools, tests, results |
| reports/phase2/ | the 16 Phase 2 reports |

`git diff --stat 8cd25ce 2f9aa5d`: 254 files changed, 8,334 insertions, 15 deletions (most insertions are fixtures, cases and recorded results). The full patch series is in the evidence archive (`patches/`).
