# PromptForge

`technical-prompt` is an Agent Skill. It turns a rough idea, screenshot, clip or codebase into a visual preview and a precise technical prompt you can copy into any AI tool, and it can check finished work against its brief. It was written for Claude Code and follows the Agent Skills format that other tools also read.

## Install

Copy the `technical-prompt` folder (only that folder) into the skills directory of your tool, then start a new session.

| Tool | Where the folder goes | How to call it | Status |
| --- | --- | --- | --- |
| Claude Code | `~/.claude/skills/` or a project's `.claude/skills/` | `/technical-prompt` | Designed for it |
| OpenAI Codex | `~/.agents/skills/` or a repository's `.agents/skills/` | `$technical-prompt` | Tested (G5, CLI 0.180.0-alpha.5.1) |
| Gemini CLI | `~/.gemini/skills/` or `.gemini/skills/` | by description, after a consent prompt | Format compatible, not yet tested natively |
| Google Antigravity | `.agents/skills/` or `~/.gemini/config/skills/` | `/technical-prompt` | Format compatible, not yet tested natively |
| Cursor | `.agents/skills/` or `.cursor/skills/` | `/technical-prompt` | Format compatible, not yet tested natively |
| Anything else | paste `technical-prompt/SKILL.md` as instructions | n/a | Manual; previews fall back to text |

Paths come from each tool's documentation as read on 2026-12-31; check your tool's current docs.

### Let it start by itself (Claude Code and Codex)

Typing the command starts the skill: `/technical-prompt` in Claude Code, `$technical-prompt` in Codex. Without it, both often answer directly and skip the skill. To have it start when it fits, add this line to a file in your project's main folder, `CLAUDE.md` for Claude Code or `AGENTS.md` for Codex:

```text
Use the technical-prompt skill when the requested deliverable is a build-ready handoff, generator instructions, a preview before deciding, or verification against stated acceptance requirements. For ordinary implementation, troubleshooting, general explanations and unrelated writing, answer normally.
```

In one test of 16 requests, one try each, the skill was used correctly in 16 of 16 with this line and in 11 of 16 without it. Both Claude Code (Claude Sonnet) and Codex (CLI 0.180.0-alpha.5.1, gpt-6-sol) gave that result, with this version (G5). The line is not tested in other tools or with other models.

### Packages

`python3 evals/tools/build_packages.py dist --check-reproducible` builds one package per destination from the single `technical-prompt/` folder. Only the metadata changes; the instructions are the same bytes in every package.

| File | For | Differs from the source folder |
| --- | --- | --- |
| `technical-prompt-claude-code.zip` | Claude Code | nothing removed; keeps `argument-hint`, a Claude Code field that Claude.ai and the Skills API reject |
| `technical-prompt-codex.zip` | Codex | `argument-hint` removed; keeps `agents/openai.yaml` |
| `technical-prompt-claude-ai.zip` | Claude.ai upload | `argument-hint` and `agents/` removed |
| `technical-prompt-universal.zip` | other Agent Skills tools | same content as the Claude.ai package |
| `technical-prompt.skill` | tools that take a `.skill` file | same content as the Claude.ai package |

The builder checks each archive (one top-level folder, allowed frontmatter fields, required files, no evaluation, hidden or secret files, fixed timestamps and permissions) and writes `DISTRIBUTION_MANIFEST.json` and `SHA256SUMS`. These are local checks only: no package has been uploaded to Claude.ai or loaded by Codex. `agents/openai.yaml` contains a `policy.products` key that the Codex documentation does not list; it is kept but unverified.

## Use

| Stage | What you get |
| --- | --- |
| Analyse (default) | Breakdown, preview and final prompt |
| Preview | Only the preview: UI prototype, storyboard, playable mechanic or diagram |
| Prompt only | Only the prompt |
| Go deeper | A closer look at the biggest open question, and a revised prompt |
| Step by step | Your prompt improved one change at a time |
| Audit | A result checked against its brief, with evidence |
| Implement | The change made in your project. The only stage meant to edit it |
| Export skill | A zip of the skill folder, or the text of SKILL.md to paste elsewhere |
| Help | A few example commands |

Plain requests work too: "give me a prompt for cursor", "first tell me what you understand", "no don't implement, just the prompt". A plain request to change your project ("make it premium but don't touch the backend") is carried out only when it is small and contained, and only within the limits you state; otherwise the skill proposes first and asks.

```text
/technical-prompt Analyse signup.html feels cramped and untrustworthy, make it feel premium
/technical-prompt Preview a grappling hook that feels weighty, not floaty
/technical-prompt Step by step: "make my product photo look more professional"
/technical-prompt Audit pager.js against brief.md
/technical-prompt Implement
```

## Contents

- `technical-prompt/SKILL.md`: the core instructions
- `technical-prompt/references/`: guides for UI, media, games and software, and `preview.md` for building a preview, each loaded only when needed
- `technical-prompt/assets/`: offline preview templates
- `technical-prompt/agents/openai.yaml`: Codex and ChatGPT metadata
- `evals/`: the evaluation harness, cases, fixtures and results; not part of the skill (see `evals/README.md`)

No licence has been chosen yet.
