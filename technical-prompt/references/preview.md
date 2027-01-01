# Building and checking a preview

Read this only when you are about to build a preview. The subject guide (`ui-ux.md`, `media.md`, `games-3d.md`, `systems.md`) says what goes in `content.html` for its template.

## Where and what

- Build outside the user's project: in the session's scratchpad directory if there is one, otherwise in a new folder under the system temp directory.
- One self-contained file with realistic sample data, no secrets and no live side effects (no network calls, writes or payments).
- Saving in the browser is a side effect too. Pages opened from disk share one `localStorage`, so a preview that saves under the app's own key overwrites the user's real data. `ui.html` gives each design a private copy; anywhere else, keep state in variables.

## Templates

The four templates in this skill's `assets/` folder supply the storyboard player (`storyboard.html`), game loop (`game.html`), diagram renderer (`diagram.html`) and device-width frame (`ui.html`). They work offline. Write only the `content.html` described in the guide, with the file-writing tool rather than a shell command so that quotes, `$` and other alphabets survive. Then join template and content with one plain command, using absolute paths:

`cat "SKILL_FOLDER/assets/storyboard.html" "FOLDER/content.html" > "FOLDER/preview.html"`

Run that line with the Bash tool whenever you have one, on Windows too. Only when PowerShell is the one shell you have, where it fails or damages other alphabets, use:

`[IO.File]::WriteAllText("FOLDER/preview.html", [IO.File]::ReadAllText("SKILL_FOLDER/assets/storyboard.html") + [IO.File]::ReadAllText("FOLDER/content.html"))`

SKILL_FOLDER is the folder that holds SKILL.md; section 5 there names its `assets` path. Write both paths out in full; a `cd` or a shell variable makes some hosts ask for approval. The guide documents everything your content needs, so there is no reason to read a template. A template opened without content shows a clear "content missing" message instead of a blank page.

If you cannot find the templates, have no shell or cannot render, make one self-contained HTML file with the same content and a minimal player, or use the guide's text fallback, and say which and why.

## Check and show

- Check it with whatever browser tool the session has. Without one, test the part of your content most likely to be wrong (for example run its script with node, or simulate the tuning numbers) and say that the page was not opened. A script that parses is not a page that renders.
- Show it with a tool that displays files or HTML if the session has one, and always give the full path. Naming formats you could make is not a preview.
- Let the reply stand on its own: state the finding there too, for example the failure path in a few lines, so the user learns the main point without opening the file.
- Label it a proposal or simulation.
