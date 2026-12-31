# Packaging validation

Builder: `evals/tools/build_packages.py`. Tests: `evals/tests/test_packages.py` (6 tests, passing).
Evidence: `evals/results/phase2_1/packaging/` (manifest, SHA256SUMS, validator output).
**These are local checks. No package was uploaded to Claude.ai, loaded by Codex or installed.**

## One source
Every package is built from `technical-prompt/`. Only the frontmatter and the `agents/` folder
differ; the instruction text after the frontmatter is byte-identical in all five (tested).

| Package | SHA-256 | Files | Frontmatter | `agents/` |
| --- | --- | --- | --- | --- |
| technical-prompt-claude-code.zip | bfee74db147de336dc5e6db18b5e224d0bd36f6716fb28c6f1294cc6c6c4792e | 12 | name, description, argument-hint | kept |
| technical-prompt-codex.zip | 181e30141cfe8881547a6ae0953b86489d8bdada74c17d152c6a77cc3a8ac002 | 12 | name, description | kept |
| technical-prompt-claude-ai.zip | 32789b224459ac18447bc00147e784484553b24737883f1ba2f6d3882e4f064f | 11 | name, description | removed |
| technical-prompt-universal.zip | same as Claude.ai | 11 | name, description | removed |
| technical-prompt.skill | same as Claude.ai | 11 | name, description | removed |

The Claude.ai, universal and `.skill` packages have the same content, so the same hash. They are
kept as separate files because the brief names them and destinations may diverge later.

## Requirements checked, and where they come from
- Agent Skills specification (agentskills.io): `name` 1 to 64 lowercase letters, digits and
  hyphens, equal to the folder name; `description` 1 to 1,024 characters; optional `license`,
  `compatibility`, `metadata`, `allowed-tools`; SKILL.md under 500 lines.
- Claude.ai and Skills API: a zip with the skill folder at the top level; accepted frontmatter
  fields are those six. `argument-hint` is a Claude Code field (code.claude.com/docs/en/skills),
  so it is kept only in the Claude Code package, as Aero decided.
- Codex (learn.chatgpt.com/docs/build-skills, copy read 2026-12-30): `name` and `description`
  required; `agents/openai.yaml` with `interface`, `policy.allow_implicit_invocation`,
  `dependencies`.

## What the builder checks on every archive
Zip integrity; exactly one top-level folder `technical-prompt/`; nothing outside it; required
runtime files (SKILL.md, the five references, four templates); no unexpected, hidden or
development files (evals, tests, `.git`, caches); no secret-like strings; no holdout or benchmark
references; frontmatter fields allowed for that destination; name and description rules; every
file named in a `.md` exists; `agents/openai.yaml` keys compared with the Codex documentation and
its icon present; SKILL.md under 500 lines; fixed timestamps (1980-01-01) and permissions (0644 for files, 0755 for folders);
sorted entries.

## Results
- All five: 0 problems. Note on Claude Code and Codex: `agents/openai.yaml` has `policy.products`,
  which the Codex documentation does not list; kept, unverified.
- Reproducible: built twice in separate folders from the working tree, and once more from a clean
  `git archive` export of 55364cad: identical SHA-256 for all five.
- skill-creator `quick_validate.py` (the validator available in this environment): Codex,
  Claude.ai, universal and `.skill` "Skill is valid!"; Claude Code rejected with "Unexpected
  key(s) in SKILL.md frontmatter: argument-hint". That is expected: that package is for Claude
  Code only and must not be uploaded to Claude.ai.
- The validator test feeds the builder a bad archive (no root folder, an evaluation file,
  `argument-hint`) and checks each is reported.

## Export skill stage
SKILL.md's Export skill row says to keep only the metadata a named destination accepts and to drop
`argument-hint` outside Claude Code. Not tested natively.

## Not shown
That Claude.ai accepts the upload, that Codex reads `agents/openai.yaml` as intended, or that
`policy.products` has any effect.
