# Phase 2.1.1 real-browser test plan

**Runtime rendering is pending.** This environment has the Playwright 1.63 package but no browser binary,
and browser downloads are blocked. `evals/tools/preview_browser_check.mjs` was syntax-checked with
`node --check` and run up to the launch step, where it exits 2 and records
`{"verdict": "pending", "real_browser": false}` (`evals/results/phase2_1_1/browser_check_attempt.json`).
No jsdom result is reported as a browser result.

## Coverage
For each page, at narrow 360x740 and desktop 1280x800, offline (context offline; every request other
than `file:`, `data:`, `blob:`, `about:` aborted and recorded):

| Requirement in the brief | How it is tested | Fails when |
| --- | --- | --- |
| UI preview | Compare toggles, width and view buttons, Reload | Reload does not restore the first frame (pixel compare) |
| Game preview | canvas pixels, change over time, keys, Pause, Restart | blank canvas, no motion, Pause does not freeze, Restart does not redraw |
| Storyboard preview | Play, shot and frame steps, contact sheet | Play does not change the frame, contact sheet does not open |
| Architecture diagram | SVG with nodes | no SVG drawn |
| Narrow and desktop viewport | both sizes for every page | per-size failures reported separately |
| Essential interactions | the kind-specific steps above, then every visible button | any error after a click |
| Reset behaviour | UI Reload (pixel compare), game Restart | as above |
| Missing-content recovery | each template opened without content | no "content missing" style message |
| JavaScript errors | `pageerror` and `console.error` throughout | any |
| Visible overflow | horizontal scroll; elements past the viewport outside scroll containers | any |
| Offline operation | the request log | any network request |

Buttons under 24x24 px are reported, not failed. Screenshots are saved per page and size with `--out`.

## Inputs
- `technical-prompt/assets/*.html` (frozen E templates) with `--templates`, for missing-content recovery.
- `evals/native/browser_samples/`: one preview of each kind built by E in the simulated Phase 2.1 runs
  (ui MT-01, game GAME-10, storyboard MED-02, diagram ARCH-03).
- Previews from native runs: `WORK/runs/<run_id>/scratch/`.

## Expected risk
`references/preview.md` says a template opened alone shows a clear "content missing" message. In Phase 2.1
jsdom saw that only for the storyboard. If the real browser confirms it for game, UI or diagram, that is a
documentation or template finding about the frozen candidate, to report, not to fix in this phase.

## Commands
`evals/native/BROWSER_TEST.md` has the full setup and run commands for Linux and Windows PowerShell
(local `npm install playwright@1.63.0`, `npx playwright install chromium`, then the script with
`--templates`, `--out` and `--summary`). Exit 0 all passed, 1 a check failed, 2 no browser.
