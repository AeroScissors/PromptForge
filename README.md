<div align="center">

# PromptForge

**Say it roughly. See it first. Get a prompt someone can build from.**

[See a real result](#one-real-run) · [Install](#install) · [Commands](#commands) · [Examples](#examples) · [What is tested](#what-is-tested-and-what-is-not)

<a href="docs/media/promptforge.mp4"><img src="docs/media/promptforge.webp" width="800" alt="Animation: the words 'make it look premium and modern' glow like hot metal, pass over 57 app screens, and are hammered into exact design rules that rebuild the app's Home screen. Then 'cinematic', 'weighty' and 'reliable' get the same treatment."></a>

<sub>36 seconds, no sound. Click it for the full quality video.</sub>

</div>

`technical-prompt` is a skill for AI coding tools such as Claude Code and Codex. You give it a rough idea, a screenshot, a clip or your code. It works out what you mean, shows you a preview, and writes a precise prompt you can paste into any AI tool. Later it can check the finished work against that prompt.

## One real run

This is the exact request for an Android app called EvenUp. It names a feeling, with no sizes, colours or numbers:

```text
/technical-prompt Analyse the app screenshots you just took in the emulator. Open every
screenshot and the code for those screens first. I want this app to look premium and modern.

Keep all features, text and navigation the same. Tell me what makes it look cheap or old now.
Then build a clickable, phone-size preview of the most important screen so I can compare before
and after. End with the final prompt for the whole app. Don't change the app code yet.
```

| Before | The preview it showed first | The real app afterwards |
| :---: | :---: | :---: |
| <img src="docs/film/assets/home-before.jpg" width="250" alt="EvenUp Home before: small text, pastel icons, a raised green button and a black tab"> | <img src="docs/media/home-preview.jpg" width="250" alt="The preview: larger text, neutral icons, one flat green button and a soft tab"> | <img src="docs/film/assets/home-after.jpg" width="250" alt="EvenUp Home after: almost the same as the preview, running in the real app"> |

It read 57 screenshots and the screen code, and turned a feeling into things you can measure:

| What it found | What the prompt asked for |
| --- | --- |
| 21 text sizes, from 8 to 42 sp | 6 sizes, with page titles at 28/34 SemiBold |
| Input outlines at 1.14:1 contrast, almost invisible | At least 3:1, checked by a test |
| Up to seven solid green pills and a green button on one screen | One solid button at a time |
| A 3D edge under the main button, used in only two places | Flat buttons, 48 dp tall, 12 dp corners |
| A dashed line running into the text | Line removed |

The final prompt was pasted back unchanged and the whole app was restyled from it. The app's 103 unit tests passed in both of its builds afterwards. This is one run on one app, so read it as an example and not as a promise.

## What it does to vague words

| You say | The prompt says |
| --- | --- |
| **premium** | Fewer type sizes, spacing on a 4 or 8 px grid, one accent colour, 150-250 ms ease-out transitions |
| **cinematic** | Shot size, one slow camera move, a key light with a direction, a foreground layer for depth |
| **weighty** | Lower acceleration, 40-100 ms hit-stop, camera kick, landing dust and sound |
| **realistic 3D** | Contact shadows, roughness maps, consistent texel density, correct scale |
| **reliable** | Timeout, limited retries with growing waits, an idempotency key so nothing runs twice |

Each one also gets a check, so you can tell whether the result really is what you asked for.

## Install

Get the files, copy one folder, then start a new session.

**Claude Code**, macOS, Linux or Git Bash:

```bash
git clone --depth 1 https://github.com/AeroScissors/PromptForge
mkdir -p ~/.claude/skills && cp -r PromptForge/technical-prompt ~/.claude/skills/
```

**Claude Code**, Windows PowerShell:

```powershell
git clone --depth 1 https://github.com/AeroScissors/PromptForge
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse -Force PromptForge\technical-prompt "$HOME\.claude\skills\"
```

**Codex**: the same commands with `.agents` in place of `.claude`. Call it with `$technical-prompt`.

Then try it:

```text
/technical-prompt Help
```

<details>
<summary><b>Other tools, and where the folder goes</b></summary>

| Tool | Where the folder goes | How to call it | Status |
| --- | --- | --- | --- |
| Claude Code | `~/.claude/skills/` or a project's `.claude/skills/` | `/technical-prompt` | Tested (G5, Claude Sonnet) |
| OpenAI Codex | `~/.agents/skills/` or a repository's `.agents/skills/` | `$technical-prompt` | Tested (G5, CLI 0.180.0-alpha.5.1) |
| Gemini CLI | `~/.gemini/skills/` or `.gemini/skills/` | by description, after a consent prompt | Format compatible, not yet tested natively |
| Google Antigravity | `.agents/skills/` or `~/.gemini/config/skills/` | `/technical-prompt` | Format compatible, not yet tested natively |
| Cursor | `.agents/skills/` or `.cursor/skills/` | `/technical-prompt` | Format compatible, not yet tested natively |
| Anything else | paste `technical-prompt/SKILL.md` as instructions | n/a | Manual; previews fall back to text |

Paths come from each tool's documentation as read on 2026-12-31; check your tool's current docs.

</details>

## Commands

Start with the command, add a stage if you want one, then say it in your own words.

| Stage | What you get |
| --- | --- |
| **Analyse** (default) | What you mean, what is there now, a preview and the final prompt |
| **Preview** | Only the preview: a clickable screen, a storyboard, a playable mechanic or a diagram |
| **Prompt only** | Only the prompt, ready to copy |
| **Go deeper** | A closer look at the biggest open question, and a better prompt |
| **Step by step** | Your prompt improved one change at a time, so you can see what each change does |
| **Audit** | Finished work checked against its brief, with evidence |
| **Implement** | The change made in your project. The only stage meant to edit it |
| **Export skill** | The skill as a zip, or its text to paste elsewhere |
| **Help** | Five example commands |

## Examples

```text
/technical-prompt Analyse signup.html feels cramped and untrustworthy, make it feel premium
/technical-prompt Preview a grappling hook that feels weighty, not floaty
/technical-prompt Prompt only: a 6 second clip of rain on a neon street, cinematic
/technical-prompt Step by step: "make my product photo look more professional"
/technical-prompt Audit pager.js against brief.md
/technical-prompt Implement
```

Plain sentences work too: "give me a prompt for cursor", "first tell me what you understand", "no don't implement, just the prompt". You can write in your own language, and spelling does not matter.

If you plainly ask for a change ("make it premium but don't touch the backend"), it edits only when the change is small and contained, and stays inside the limits you state. Otherwise it proposes first and asks.

## Let it start by itself

Typing the command starts the skill. Without it, both Claude Code and Codex often answer directly and skip it. To have it start when it fits, add this line to `CLAUDE.md` (Claude Code) or `AGENTS.md` (Codex) in your project's main folder:

```text
Use the technical-prompt skill when the requested deliverable is a build-ready handoff, generator instructions, a preview before deciding, or verification against stated acceptance requirements. For ordinary implementation, troubleshooting, general explanations and unrelated writing, answer normally.
```

| 16 requests, one try each | Skill used correctly |
| --- | --- |
| With the line | 16 of 16 |
| Without it | 11 of 16 |

Claude Code (Claude Sonnet) and Codex (CLI 0.180.0-alpha.5.1, gpt-6-sol) both gave that result with this version (G5). The line is not tested in other tools or with other models.

## What is tested and what is not

- **Tested:** Claude Code and Codex, with this version, on the cases in `evals/`. The EvenUp run above is separate, real use.
- **Not tested:** Gemini CLI, Antigravity and Cursor; previews in Safari or on a real phone; other models.
- **Validation is partial.** It is not finished, and small corrections are still open. Known limits from earlier rounds are in [`reports/`](reports).
- **It costs time.** The EvenUp analysis took about 15 minutes. For a small, clear change, just ask your tool directly.
- **A preview is a proposal.** It shows the direction; the real build can still differ.

<details>
<summary><b>Packages for each tool</b></summary>

`python3 evals/tools/build_packages.py dist --check-reproducible` builds one package per destination from the single `technical-prompt/` folder. Only the metadata changes; the instructions are the same bytes in every package.

| File | For | Differs from the source folder |
| --- | --- | --- |
| `technical-prompt-claude-code.zip` | Claude Code | nothing removed; keeps `argument-hint`, a Claude Code field that Claude.ai and the Skills API reject |
| `technical-prompt-codex.zip` | Codex | `argument-hint` removed; keeps `agents/openai.yaml` |
| `technical-prompt-claude-ai.zip` | Claude.ai upload | `argument-hint` and `agents/` removed |
| `technical-prompt-universal.zip` | other Agent Skills tools | same content as the Claude.ai package |
| `technical-prompt.skill` | tools that take a `.skill` file | same content as the Claude.ai package |

The builder checks each archive (one top-level folder, allowed frontmatter fields, required files, no evaluation, hidden or secret files, fixed timestamps and permissions) and writes `DISTRIBUTION_MANIFEST.json` and `SHA256SUMS`. The Claude Code and Codex packages were also installed on one Windows computer, where both tools found the skill. No package has been uploaded to Claude.ai. `agents/openai.yaml` contains a `policy.products` key that the Codex documentation does not list; it is kept but unverified.

</details>

<details>
<summary><b>What is in this repository</b></summary>

- `technical-prompt/SKILL.md`: the core instructions
- `technical-prompt/references/`: guides for UI, media, games and software, and `preview.md` for building a preview, each loaded only when needed
- `technical-prompt/assets/`: offline preview templates
- `technical-prompt/agents/openai.yaml`: Codex and ChatGPT metadata
- `evals/`: the evaluation harness, cases, fixtures and results; not part of the skill (see [`evals/README.md`](evals/README.md))
- `docs/film/`: the film above as one web page, and the script that renders it. Its direction follows the [Bang Motion](https://github.com/bangtutorial/bang-motion) guide

</details>

## Licence

[MIT](LICENSE). You can use, change and share it, as long as you keep the licence text.
