# Phase 2 token efficiency

**Measured:** bytes, characters, words and lines of the skill files (git objects at each commit). **Estimated:** tokens, at about 4 bytes per token for English Markdown. No tokenizer or token-counting API was used (the counting endpoint needs an API key, which was out of scope). Reply lengths are measured in words from the runs.

## Always loaded (listing)
| | B d120ad9 | C 8cd25ce | D 6a8a1fc |
| --- | --- | --- | --- |
| Description, characters | 862 | 954 | 802 (−16% vs C) |
| Estimated tokens | ~216 | ~238 | ~200 |
| Claude Code truncation limit | 1,536 chars | | well inside |
| Agent Skills spec limit | 1,024 chars | 93% used | 78% used |

## Loaded when the skill activates
| | B | C | D |
| --- | --- | --- | --- |
| SKILL.md bytes | 9,497 | 9,686 | 12,861 (+33%) |
| SKILL.md words / lines | 1,630 / 83 | 1,653 / 83 | 2,211 / 101 |
| Estimated tokens | ~2,370 | ~2,420 | ~3,215 (+~800) |
| Spec guidance (< 500 lines, < 5,000 tokens) | inside | inside | inside |

The added ~800 tokens are the intent table, the contained-change rule, length sizing, the fact check and the preview fallback. Duplicated instructions were removed in 9bd0600 to offset part of it. Subject guides (4 files, 22.6 KB) are unchanged and load only when needed. Templates (108 KB) are never read; they are joined by a shell command.

## Output (measured, simulated runs)
| | A | C | D |
| --- | --- | --- | --- |
| Median reply words, 33 matched cases | 425 | 603 | 452 (−25% vs C) |
| Median words before the final prompt, all cases run | 253 | 292 | 183 (−37% vs C) |
| Simple+moderate matched cases, ratio to A | 1.00 | 1.33 | 1.02 |
| Complex cases, median words | 442 | 1,163 | 849 |

## Net effect (estimate)
Each activation costs about 800 more input tokens for SKILL.md. Replies are about 150 words (roughly 200 tokens) shorter at the median. Input tokens are usually cheaper than output tokens and may be cached, so the net cost per activation is likely similar or lower, but **this was not measured**. Phase 2G should record real token usage from `claude -p --output-format json`.

Subagent token totals recorded during the runs (about 129k–177k per run) are dominated by the session's fixed context and are not a valid measure of the skill's cost.
