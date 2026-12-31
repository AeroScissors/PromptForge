# PromptForge G series | Local candidate guide

The historical repository root remains E. The standalone kit retains the same historical layout so the original package and plan checks still work. Do not package that root as G.

## Build

Run from the repository or extracted kit root. Choose fresh output directories. Python 3.12 or later with PyYAML and Git is recommended. With a Git checkout, use LF line endings and make the frozen D and E runtime objects available. No sealed data is needed.

```sh
python evals/tools/build_2f1.py ../build-one
python evals/tools/build_2f1.py ../build-two
python evals/run.py check-cases
python evals/native_eval.py plan-check
python -m unittest discover -v -s evals/tests
```

Compare conditions.json byte for byte. For each target, compare the actual archive digest with the SHA-256 in that record. The corrected standalone folder is sources/G4/technical-prompt under the build output. The five installable archives are in G4. D-meta and E-meta change only agents/openai.yaml. G uses E-meta with a revised Help row. G2 adds actual host prefixes. G3 adds a project-inspection clause to Prompt only. G4 adds disposable test data, state tracing and explicit resets. The files under evals/native/phase2f1 are build inputs and historical regression fixtures. Never install that directory.

For offline POSIX mocks use a disposable Ubuntu environment with a PATH containing Python and Git and no real model CLIs. The portable suite skips history and repository-report checks. In a repository, use verify-frozen for the historical E root. In a portable kit use kit-check. Test generated metadata using the following local inventory command with Codex available. This command sends initialize, initialized and skills/list only.

```sh
python evals/tools/inventory_2f1.py ../build-one ../inventory.json
```

The parser regression expects frozen D and E to reproduce the known api rejection on the tested CLI. Reassess that expectation if a future version accepts the value. For preview checks use BROWSER_TEST.md with the built G4 assets directory. Test only known local samples.

## Future project installation after approval

1. Choose a platform archive from the G4 folder. Verify its SHA-256. Extract to a separate staging directory.
2. For Codex, place the single technical-prompt folder under a disposable project's .agents/skills. Confirm the resulting file is .agents/skills/technical-prompt/SKILL.md. For Claude Code use .claude/skills instead. Check for conflicting copies first and preserve existing user files.
3. Refresh the host inventory. For Codex verify the interface name, both resolved icons, default prompt and exact project path. An inventory hit alone cannot prove activation.
4. Remove only the disposable installation after the review. Do not replace an existing skill without an explicit migration decision.

| Destination | Archive | Metadata |
|---|---|---|
| Codex | technical-prompt-codex.zip | OpenAI interface, implicit invocation true, no argument hint |
| Claude Code | technical-prompt-claude-code.zip | Original hint and interface file |
| Claude.ai | technical-prompt-claude-ai.zip | Portable frontmatter, no agents folder |
| Other folder-based hosts | technical-prompt-universal.zip | Portable frontmatter |
| Hosts accepting .skill | technical-prompt.skill | Same portable contents |

## Nine stages

Use the host's invocation prefix. Examples below use Codex. For Claude Code replace the dollar sign with a slash.

| Command | Expected result |
|---|---|
| `$technical-prompt Analyse this signup screen` | Evidence, design decisions, preview when useful and a handoff prompt |
| `$technical-prompt Preview a jump with more weight` | Proposed playable example |
| `$technical-prompt Implement the approved filter` | Scoped change and verification |
| `$technical-prompt Audit this API against brief.md` | Evidence, gaps and corrective prompt |
| `$technical-prompt Go deeper on retry safety` | Investigate the most consequential uncertainty |
| `$technical-prompt Step by step improve my shot description` | Cumulative revisions with checks |
| `$technical-prompt Prompt only add a search field` | One copyable fenced prompt |
| `$technical-prompt Export skill for Codex` | Platform-specific skill export |
| `$technical-prompt Help` | Five examples without taking the described actions |

Only Implement edits a project. A contained ordinary change request can select Implement when the skill is active. Explicit read-only limits take priority. Self-contained operation applies to the preview artifacts only. No deployment model is required of the user's product.

## Assessment boundaries

The comparison runner uses a separate local ledger with 20 total attempts. The reviewed G and G2 attempts share that ledger. Do not rerun a spent campaign. An interrupted reservation counts. A missing or stale receipt, bad grade, workspace drift or missing metadata blocks continuation. The optional acceptance flag records a deliberate decision to evaluate behaviour despite unverified injection. No extra credit is assigned for an input echo.

Host support outside the recorded configuration, natural selection and native G4 behaviour still require independent testing. No licence has been selected. No release has been published.
