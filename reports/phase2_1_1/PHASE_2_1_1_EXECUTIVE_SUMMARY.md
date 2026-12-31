# Phase 2.1.1 executive summary

Infrastructure only: the native runners, their evidence and the plan were corrected so a native
evaluation of frozen candidate E measures the right thing. **No native model session, Cowork session or
real browser was run. No skill file changed. Both holdouts stayed sealed.**

## Done
1. **Exact packages** (section 3). Each native run now installs the host's own package, built from the
   candidate's frozen commit, validated against that candidate's own files, recorded (SHA-256 and full runtime
   manifest) and checked file by file after install and again before the host starts. The Codex runner now
   tests `technical-prompt-codex.zip` (no `argument-hint`), the Claude Code runner the Claude Code package.
   D gets D's instructions, E gets E's. E's packages are byte-identical to Phase 2.1's.
2. **Codex activation** (section 4). Text matching is gone. Only structured `command_execution` items count,
   success needs the host's exit status and captured output showing the installed file, and anything less is
   `unverified`. The Phase 2.1 false positive ("I did not read technical-prompt/SKILL.md" counted as read) was
   reproduced and is now a test.
3. **Claude Code activation** (section 5). Skill calls are attributed by exact name and matched to their
   results; a `pdf` skill call no longer counts. Explicit `/technical-prompt` prompts are recorded as not
   observable rather than guessed.
4. **Budget** (section 6). A persistent ledger survives restarts; each run's cap is cut to what remains;
   unknown cost stops USD-limited runs; hosts that cannot enforce a USD limit (Codex, or Claude Code without
   `--max-budget-usd`) are refused one. No guaranteed monetary cap is claimed.
5. **Retry and host isolation** (section 7). A retry moves the whole failed attempt aside and rebuilds the
   project from the fixture and package, checking hashes. Phase 2.1 left edited files in place for the retry.
   A run is executed only by the host it was prepared for; Phase 2.1's Codex runner did not check.
6. **Statistics** (section 8). On the 45 matched cases: C 567, D 452, E 579 words; E shorter than C on 28.
   The claim that E reduces median length against production is withdrawn. E's 59 read-only attempts are 58
   completed plus 1 incomplete, none edited. Correction notes were added to the Phase 2.1 reports.
7. **Native plan** (section 9). One generated plan (`evals/native/native_plan.json`) from the datasets; the
   activation set is 100 queries (the old plan said 50, now corrected).
8. **Smoke suite** (section 10): 10 items x D and E per host, with full Linux and PowerShell commands for every
   step (`evals/native/RUNBOOK.md`, `evals/native_eval.py`).
9. **Browser readiness** (section 11). The Playwright check covers every listed requirement; rendering is
   pending because no browser exists here.
10. **Verification** (section 12): see `PHASE_2_1_1_FINAL_DECISION.md`. 195 tests pass.

## Commits on `phase2/eval-and-fixes` (all as AeroScissors, no co-author or AI attribution)
`7fc6fca` runner corrections; `8c46f14` plan, command line, kit, statistics, audit; `ec5f2c7` command-first
prompts for Claude Code and these reports; `e1b2509` test skips for folders without git; then this
summary's final edit at the branch head. `main` unchanged at `8cd25ce`.

## Deliverables
Reports `PHASE_2_1_1_*.md` (11), and three archives: `PromptForge_Phase_2_1_1_Source.zip` (the branch's
files without the holdouts), `PromptForge_Phase_2_1_1_Evidence.zip` (verification, audit, statistics,
mock runs, old-code reproductions), `PromptForge_Phase_2_1_1_Native_Test_Kit.zip` (candidates, packages,
runners, grader, development cases, fixtures, plan, instructions; no holdouts, credentials or personal
configuration).

## Not done, by the brief
Native runs, holdout evaluation, browser rendering, installation, release, merge, pull request.
