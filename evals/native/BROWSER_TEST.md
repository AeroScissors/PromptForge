# Real-browser preview test (Phase 2.1.1)

**Historical status in the original kit.** No browser binary exists in the environment where this kit was prepared (the
Playwright 1.63 package is installed, but `chromium.launch()` fails with "Executable doesn't exist" and
browser downloads are blocked). The script below has only been syntax-checked and run up to the launch
step, where it exits 2 and writes `{"verdict": "pending"}`. jsdom checks (`preview_runtime_check.js`) are
**not** real-browser verification and are never reported as such.

The Phase 2F checker drives the canvas with ArrowRight before comparing frames so an idle game can demonstrate motion.

For a quick manual check open Check-empty-previews.html from the extracted kit. It uses embedded copies of the four template files in sandboxed frames. Run both widths and save the JSON. This only checks empty templates.

## What it tests
`evals/tools/preview_browser_check.mjs`, for every page at a narrow (360x740) and a desktop (1280x800)
viewport, with the browser context offline and every non-local request aborted and recorded:

| Area | Check | Fails the page when |
| --- | --- | --- |
| JavaScript errors | uncaught errors and `console.error`, at load and after every click | any error |
| Offline operation | requests other than `file:`, `data:`, `blob:`, `about:` | any request attempted |
| Visible overflow | horizontal scroll; visible elements past the viewport edge outside scroll containers | any |
| Content | visible text | none |
| Small controls | buttons under 24x24 px | reported only |
| UI preview | Compare toggles; width buttons; Reload brings the frame back to its first state (pixel compare) | Reload does not restore |
| Game preview | canvas drawn and changing; keys reach it; Pause freezes it; Restart redraws | any of these false |
| Storyboard | Play changes the frame; shot and frame steps; contact sheet opens | any false |
| Architecture diagram | SVG with nodes drawn | no SVG |
| Missing content | each template opened with no content shows a "content missing" style message | no message |

The missing-content check tests the claim in `references/preview.md` that "a template opened without
content shows a clear content missing message". With jsdom in Phase 2.1 only the storyboard showed
such a message; the game, diagram and UI templates showed their normal pages (the diagram template's
code does contain a "No diagram found" message). Those three may fail this check in a real browser. That would be a finding about the frozen candidate, to report,
not to fix in this phase.

## Run it (Linux or macOS)
```bash
mkdir -p "$HOME/pf-browser" && cd "$HOME/pf-browser"
npm init -y >/dev/null && npm install playwright@1.63.0
npx playwright install chromium
cd /path/to/PromptForge          # or the unzipped kit
NODE_PATH="$HOME/pf-browser/node_modules" node evals/tools/preview_browser_check.mjs \
  --templates technical-prompt/assets --out "$HOME/pf-browser/shots" --summary "$HOME/pf-browser/summary.json" \
  evals/native/browser_samples/*.html
```

## Run it (Windows PowerShell)
```powershell
New-Item -ItemType Directory -Force "$HOME\pf-browser" | Out-Null; Set-Location "$HOME\pf-browser"
npm init -y | Out-Null; npm install playwright@1.63.0
npx playwright install chromium
Set-Location C:\path\to\PromptForge
$env:NODE_PATH = "$HOME\pf-browser\node_modules"
node evals\tools\preview_browser_check.mjs --templates technical-prompt\assets --out "$HOME\pf-browser\shots" `
  --summary "$HOME\pf-browser\summary.json" (Get-ChildItem evals\native\browser_samples\*.html).FullName
```

Previews made during native runs are in `WORK/runs/<run_id>/scratch/`; pass them the same way. Use
`--browser firefox` or `--browser webkit` after `npx playwright install firefox webkit` for more engines.

## Samples
`evals/native/browser_samples/` holds one preview of each kind that candidate E built during the
simulated Phase 2.1 runs (template plus generated content): `ui_E_MT-01.html`, `game_E_GAME-10.html`,
`storyboard_E_MED-02.html`, `diagram_E_ARCH-03.html`. They are model output, kept as test inputs.

Exit codes: 0 every page passed, 1 a check failed, 2 no browser could start (rendering still pending).
