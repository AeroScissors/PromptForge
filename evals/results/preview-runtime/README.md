# Preview runtime checks (jsdom, not a real browser)

Tool: `evals/tools/preview_runtime_check.js`, run with jsdom 24 under Node 22.
It loads each page with scripts enabled, waits 600 ms, records uncaught errors and
`console.error`, clicks up to 40 buttons, moves enabled range and number inputs, and fires
resize events at 360 and 1280 px. jsdom has no layout engine, canvas pixels, media playback
or clipboard, so stubs stand in for `getContext`, `matchMedia`, `execCommand` and the clipboard.
**Nothing here shows that a page looks right or animates correctly.** It shows only that the
page's scripts run and its controls can be pressed without throwing.

## Files
- `generated_previews.jsonl`: every HTML file the agents wrote to their scratch folders in the
  Phase 2 baseline round (label `base`) and the ablation round (label `abl`). `kind` is
  `template page` (title of one of the four templates), `content file`, or `other page`
  (a proposal page or a copy of the project's own file).
- `templates_without_content_baseline.jsonl` and `..._candidate.jsonl`: each template opened
  with no content file next to it.
- `final_round_previews.jsonl`: the same check on the final candidate round (label `cand`): 7 template pages, 9 content files and 6 other pages ran clean; the one failure is again a copy of the login fixture.
- `summary.json`: counts for the first file.

## Results
- 74 files: 21 template pages, 29 content files and 21 other pages ran with no errors.
- 3 failures are copies of the login fixture (`evals/fixtures/login/login.html`), which fails the
  same way itself: its submit handler reads a field jsdom does not provide, and jsdom has no
  `requestSubmit`. They are not previews.
- Templates with no content: baseline storyboard throws `ReferenceError: STORYBOARD is not
  defined` and keeps throwing on every key press; baseline diagram shows a blank page with no
  message. The candidate shows a plain message in both and disables the storyboard controls.
  Game and ui already showed a message and are unchanged.
