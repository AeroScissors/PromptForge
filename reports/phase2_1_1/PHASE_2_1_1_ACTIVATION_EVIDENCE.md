# Phase 2.1.1 activation evidence

`evals/runners/activation_evidence.py`. Verdicts are **confirmed**, **failed** or **unverified**.
Nothing here has seen a real host stream; the formats come from documentation and are marked as such.

## Rules
1. Only host-generated structured events count. Assistant or reasoning text, the user's prompt, quoted
   file names, error messages and echoed commands never establish activation, positive or negative.
2. A **loading attempt** is a reader program (`cat`, `sed`, `head`, `tail`, `nl`, `less`, `more`, `bat`, `awk`,
   `Get-Content`, `type`, and partial readers `grep`, `rg`, `od`, `xxd`, `strings`) whose argument resolves to
   the installed `SKILL.md`, or a Claude Code `Read` of it, or a Claude Code `Skill` call naming exactly
   `technical-prompt`. Shell wrappers (`bash -lc '…'`, `pwsh -Command …`) are unwrapped once; Windows paths
   are kept intact.
3. A **confirmed load** needs the host's own success record (Codex: item completed, `exit_code` 0, status
   completed; Claude Code: a matching non-error `tool_result`) **and**, for file reads, captured output that
   contains a line of the installed `SKILL.md`. A success without that output stays **unverified**.
4. **Failed**: every attempt failed (non-zero exit, status `failed` or `declined`, `is_error`).
5. **Unverified** otherwise. With no loading event at all, the record says `no_loading_event_observed` when
   the stream is complete. That is not evidence that the skill was unused: both hosts can load a skill
   without a tool call (Claude Code's `/skill` prompt expansion in `-p` mode; Codex's own skill support).
6. Other skills' accesses are listed under `other_skill_access`; reads of the skill's references or assets
   are `resource_reads` (access, not loading).

## Fields recorded
`skill_available_in_environment` (the verified install), `explicit_invocation_requested` and
`invocation_mechanism` (`$-mention`, `slash-command` or text), `loading_attempted`, `loading_attempts`
(each with command or tool call id, path, program, status, exit code, whether output was captured,
outcome, content confirmed), `confirmed_resource_access`, `confirmed_successful_loading`, `failed_activation`,
`verdict`, `stream_quality` (complete, degraded or empty) with `stream_problems`, and notes. Claude Code adds
`skill_calls_all`, `skill_calls_target`, `skill_calls_other`, the raw `skill_calls`, `host_lists_skill`
(from the init event's `skills` or `slash_commands` list when the host provides one; `null` otherwise) and the
reported model.

## Naming (Claude Code)
Exact match after trimming a leading `/` and any arguments: `technical-prompt`, `/technical-prompt`,
`technical-prompt Analyse`. Not accepted: `technical-prompt-v2`, `my-technical-prompt`, `technical_prompt`,
`acme:technical-prompt` (a plugin namespace is a different skill). The input field is read from `skill`,
then `command`, `name` or `skill_name`, because versions differ.

## Event formats
- Codex `exec --json`: event and item kinds from learn.chatgpt.com/docs/non-interactive-mode (read
  2026-12-31: `thread.started`, `turn.started`, `turn.completed`, `turn.failed`, `item.*`, `error`; items
  including command executions and agent messages). That page does not document `exit_code`,
  `aggregated_output` or the status values; the names used (`in_progress`, `completed`, `failed`,
  `declined`) match third-party parsers of the same stream (docs.rs `codex-codes`). They are treated as
  optional, and their absence makes evidence **unverified**. camelCase aliases are accepted.
- Claude Code `-p --output-format stream-json --verbose`: code.claude.com/docs/en/headless (read
  2026-12-31): `system/init` (model, tools, plugins), assistant and user messages with `tool_use` and
  `tool_result` blocks, final `result` with `total_cost_usd`, `is_error`, `subtype`. The same page says a
  prompt beginning `/skill-name` runs the skill in `-p` mode, which is why explicit invocation can be
  unobservable.

## Regression cases (all mocked)
Codex: file name in assistant text; file name in the user request; explicit denial; failed read; declined
read; successful read (`bash -lc 'sed …'` with an absolute path); success with output that is not the
installed file; unrelated skill; echoed file name; error event naming the file; ambiguous stream (started,
never completed, unparsed lines); missing metadata (no exit code, output or status; events without type or
item); explicit `$technical-prompt` with no loading event; reference read; camelCase fields; PowerShell
`Get-Content` with a Windows path. Claude Code: unrelated `pdf` skill; target success; target failure;
unknown outcome (no `tool_result`); loosely matching names; documented name variations; mixed calls; `Read`
of `SKILL.md`; assistant text mentioning the skill; `/technical-prompt` prompt with no tool event; host skill
list present or absent; raw evidence kept.

## What this means for the native rounds
Activation rates must be reported as three counts (confirmed, failed, unverified), never as one rate with
unverified counted as either side. `native_eval.py grade` writes `activation.json` with those counts per
condition, split into explicit invocations, queries that should load the skill and queries that should not.
A **false activation** is a `confirmed` verdict on a query that should not load the skill. If a host gives
`unverified` for every run in the smoke test, stage 3 cannot measure activation on that host.
