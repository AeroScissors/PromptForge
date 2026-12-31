# Phase 2.1 preview checks

**No real browser was available in this environment** (no Chromium, Chrome or Firefox binary, and no
Playwright browser download). So nothing here shows that a page looks right, lays out correctly at
a given width, draws pixels on a canvas, or animates.

## What was run
`evals/tools/preview_runtime_check.js` with jsdom 26 under Node 22.24 (installed locally in a
temporary folder, not globally). It runs each page's scripts, waits, records uncaught errors and
`console.error`, presses every button, moves range and number inputs and fires resize events.
Canvas, `matchMedia`, clipboard and `execCommand` are stubs, so a canvas "working" here only
means the script called it without throwing.

- `templates_without_content.jsonl`: the four templates of candidate E (`technical-prompt/assets/`,
  unchanged since Phase 2 candidate D) opened with no content file. All four run with no errors.
  Storyboard shows its "No storyboard found" message; game, diagram and ui show their own pages.
- `generated_previews.jsonl`: all 45 HTML files the agents wrote to their scratch folders in the
  Phase 2.1 ablation and main rounds (D 9, E 30, E1 6). 40 ran with no errors. The 5 failures
  are byte-identical copies of the project's own fixtures (`evals/fixtures/login/login.html` and
  `evals/fixtures/signup-ui/signup.html`), saved as "before" snapshots, which fail the same way on
  their own (jsdom has no `requestSubmit`, and the login handler reads a field jsdom does not
  provide). None of the 5 is a preview.

## Prepared but not run
`evals/tools/preview_browser_check.mjs`: a Playwright and Chromium check (layout at 360 and
1280 px, horizontal scroll, button sizes, canvas pixels, motion after Play, errors after clicks,
screenshots). Its header gives the local install commands. It was syntax-checked with
`node --check`. The environment has a preinstalled Playwright 1.63 package but no browser:
running the script ends at launch with "Executable doesn't exist at
/opt/pw-browsers/chromium_headless_shell-1243/..." (exit 2, see `browser_check_attempt.txt`).
Downloading a browser was not done. The script has never opened a page.
