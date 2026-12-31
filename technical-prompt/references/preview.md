# Building and checking a preview

Read this only when you are about to build a preview. The subject guide (`ui-ux.md`, `media.md`, `games-3d.md`, `systems.md`) says what goes in `content.html` for its template.

## Where and what

- Build outside the user's project: in the session's scratchpad directory if there is one, otherwise in a new folder under the system temp directory.
- One self-contained file with realistic sample data, no secrets and no live side effects (no network calls, writes or payments).

## Templates

The four templates in this skill's `assets/` folder supply the storyboard player (`storyboard.html`), game loop (`game.html`), diagram renderer (`diagram.html`) and device-width frame (`ui.html`). They work offline. Write only the `content.html` described in the guide, then join template and content with one plain command, using absolute paths:

`cat "SKILL_FOLDER/assets/storyboard.html" "FOLDER/content.html" > "FOLDER/preview.html"`

SKILL_FOLDER is this skill's folder: `${CLAUDE_SKILL_DIR}` in Claude Code, elsewhere the folder SKILL.md was loaded from. Write both paths out in full; a `cd` or a shell variable makes some hosts ask for approval. The guide documents everything your content needs, so there is no reason to read a template. A template opened without content shows a clear "content missing" message instead of a blank page.

If you cannot find the templates, have no shell or cannot render, make one self-contained HTML file with the same content and a minimal player, or use the guide's text fallback, and say which and why.

## Check and show

- Check it with whatever browser tool the session has. Without one, test the part of your content most likely to be wrong (for example run its script with node, or simulate the tuning numbers) and say that the page was not opened. A script that parses is not a page that renders.
- Show it with a tool that displays files or HTML if the session has one, and always give the full path. Naming formats you could make is not a preview.
- Let the reply stand on its own: state the finding there too, for example the failure path in a few lines, so the user learns the main point without opening the file.
- Label it a proposal or simulation.
