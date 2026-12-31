# Preview validation

**No real browser was available**: no Chromium, Chrome or Firefox binary. The environment has a
Playwright 1.63 package without its browser, and downloading one was not done. So nothing here
shows that a preview looks right, lays out correctly, draws on a canvas or animates. A canvas
"working" below means only that a script called a stub without throwing.

Evidence: `evals/results/phase2_1/preview/`.

## What changed in the skill
Preview steps moved from SKILL.md to `references/preview.md` (2,232 bytes), read only when a
preview is built. The templates themselves are unchanged since D. `${CLAUDE_SKILL_DIR}` is named
as the Claude Code value of the skill folder; elsewhere the model uses the folder SKILL.md was
loaded from. With no shell, templates or rendering it falls back to one self-contained file or the
guide's text fallback and says which. Untested natively outside the simulated runs.

## jsdom runtime check (`evals/tools/preview_runtime_check.js`, jsdom 26, Node 22.24)
Runs each page's scripts, waits, records uncaught errors and `console.error`, presses every button,
moves range and number inputs, fires resize events. Canvas, `matchMedia`, clipboard and
`execCommand` are stubs.

| Set | Files | No errors | Errors |
| --- | --- | --- | --- |
| Four templates with no content file | 4 | 4 | 0 |
| HTML the agents wrote to scratch folders in Phase 2.1 (D 9, E 30, E1 6) | 45 | 40 | 5 |

Templates without content: storyboard shows "No storyboard found: the content file is missing or
has no shots"; game, diagram and ui show their own page; no errors after pressing every control.

The 5 errors are byte-identical copies of the project's own fixtures (`login/login.html` 3 times,
`signup-ui/signup.html` twice), saved by agents as "before" snapshots. The fixtures fail the
same way on their own: jsdom has no `requestSubmit`, and the login handler reads a field jsdom does
not provide. None of the 5 is a preview. Of the 45 files, 15 were template pages built with the
`cat` join (E 11, D 2, E1 2) and 16 were content files.

## Prepared, not run
`evals/tools/preview_browser_check.mjs` (Playwright, Chromium): at 360 and 1280 px it records page
errors, horizontal scroll, visible text, buttons under 24 px, whether the largest canvas has more
than one colour, whether the picture changes after Play, errors after pressing every button, and a
full-page screenshot. Install steps in its header (local folder, no global install). It passes
`node --check`; started here it stops at launch: "Executable doesn't exist at
/opt/pw-browsers/chromium_headless_shell-1243/..." (exit 2, `browser_check_attempt.txt`).
