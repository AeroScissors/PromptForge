# PromptForge 2.1.1 • Reviewed portable test kit

**Start with [the runbook](evals/native/RUNBOOK.md).** Complete sections 0–3 for one host. Only section 4 starts the pilot. Stop after the pilot and review the saved evidence before deciding whether to run section 5. No paid overage is required by this kit.

**Preview check** — Open [Check-empty-previews.html](Check-empty-previews.html) locally after extracting the folder. Select both widths, expand the previews and save results. No AI calls are made.

The local review copy keeps both candidates and all four distributed host packages unchanged. The revised plan check uses the included candidate sources and verifies their identities. Each pilot is part of its host’s 20-case run list. Continuing requires a separate decision. Review each host and browser independently. See [historical review notes](REVIEW.md).

Everything needed to prepare and run the native Claude Code and Codex evaluation of the frozen
Technical Prompt Skill candidates, without the repository's history. Model execution was tested with mock executables only.

| Path | What it is |
| --- | --- |
| `candidates/D/technical-prompt/` | Phase 2 candidate, exported from commit `6a8a1fca7cee843fdc634407088d6c8422695ec2` |
| `candidates/E/technical-prompt/` | Frozen Phase 2.1 candidate, exported from commit `55364ca6d6ac9c5cb7a89f409ba734e32681f2f2` |
| `technical-prompt/` | The same files as `candidates/E` (the package builder's own tests read this folder) |
| `candidates/CANDIDATES.json` | Commits and source manifest hashes; `packages` refuses a source that does not match |
| `dist/<candidate>/<host>/` | The verified packages each host installs, `distributions.json`, `SHA256SUMS` |
| `evals/native/native_plan.json`, `NATIVE_PLAN.md` | The authoritative plan: cases, trials, counts, stop rules |
| `evals/native_eval.py` | One command line for every step (see below) |
| `evals/runners/` | Claude Code and Codex runners, package install, activation evidence, budget ledger |
| `evals/pf_eval/`, `evals/run.py` | Grader and harness |
| `evals/cases/`, `evals/activation/dev.jsonl`, `evals/fixtures/` | Development and regression cases, 100 development activation queries, fixtures |
| `evals/tools/preview_browser_check.mjs`, `evals/native/browser_samples/` | Real-browser preview checks and four sample previews |
| `evals/native/RUNBOOK.md` | Full commands for Linux and Windows PowerShell |
| `KIT_MANIFEST.json` | SHA-256 of every file in the kit |

Not included: either sealed holdout, credentials, personal configuration, earlier evaluation evidence
(except the Phase 2.1 package hashes and the length-statistics rows).

## External requirements
- Python 3.10+ (standard library only; PyYAML optional), Node 18+ for the browser check.
- Claude Code CLI (`claude`) signed in, for the Claude Code runs; OpenAI Codex CLI (`codex`) signed in, for
  the Codex runs. Versions are recorded at preflight; flags are detected from `--help`.
- For previews: Playwright installed in a local folder plus a browser (`npx playwright install chromium`).
- A disposable VM, container or user account: the hosts run tools inside each project copy, and Claude
  Code without `--bare` also loads hooks, settings and skills from the user's `~/.claude`.

## First checks (no model is started)
```
python3 evals/native_eval.py kit-check
python3 -m unittest discover -s evals/tests
python3 evals/native_eval.py preflight --host claude-code
python3 evals/native_eval.py preflight --host codex
```
Then follow sections 2–3 in `evals/native/RUNBOOK.md`.
