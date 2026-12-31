# PromptForge

`technical-prompt` is a skill for Claude Code. It turns a rough idea, screenshot, clip or codebase into a visual preview and a precise technical prompt you can copy into any AI tool.

## Install

Copy the `technical-prompt` folder into `~/.claude/skills/`, then start a new session and type `/technical-prompt`.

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

```text
/technical-prompt Analyse signup.html feels cramped and untrustworthy, make it feel premium
/technical-prompt Preview a grappling hook that feels weighty, not floaty
/technical-prompt Step by step: "make my product photo look more professional"
/technical-prompt Audit pager.js against brief.md
/technical-prompt Implement
```

## Contents

- `technical-prompt/SKILL.md`: the core instructions
- `technical-prompt/references/`: guides for UI, media, games and software, loaded only when needed
- `technical-prompt/assets/`: preview templates
- `technical-prompt/evals/`: test cases, not needed for use
