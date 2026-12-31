# Phase 2.1.1 runner corrections

All behaviour below was tested with mock `claude` and `codex` executables and hand-written event
streams. **No real Claude Code or Codex session was started.**

## Release mode: the runners test the packages users get (brief section 3)
`evals/runners/packages.py`, used by both runners by default (`--install-mode package`):

1. **Resolve** the condition's frozen commit (`git rev-parse --verify <ref>^{commit}`); in the portable kit,
   the shipped source folder plus its recorded commit and manifest hash.
2. **Build** the host's package with the approved deterministic builder (`evals/tools/build_packages.py`):
   Claude Code gets `technical-prompt-claude-code.zip`, Codex gets `technical-prompt-codex.zip`.
3. **Validate** it against the candidate's **own** runtime files. `validate_archive` now takes the required
   file list; before, it checked every candidate against E's layout, which would fail D (D has no
   `references/preview.md`).
4. **Record** SHA-256, size, the runtime manifest (path, SHA-256, bytes per file) and its hash, the
   transformations, and an instruction-preservation check: the `SKILL.md` body and every other kept file are
   byte-equal to the source at that commit; every removed file or frontmatter field is in the log.
5. **Extract** into the run's isolated project (`.claude/skills/technical-prompt` or
   `.agents/skills/technical-prompt`), refusing absolute paths, `..`, backslashes, symbolic links and anything
   outside `technical-prompt/`.
6. **Confirm** the installed tree equals the manifest (nothing missing, extra or changed). This is checked
   again immediately before the host starts, so a changed install stops the batch.
7. **Baseline** is re-taken after the install; its hash and the fixture hash are stored with the run.
8. **Every run records** the candidate commit, distribution file and SHA-256, and runtime manifest hash.

| Candidate | Host | Package SHA-256 (first 16) | Files | Transformations |
| --- | --- | --- | --- | --- |
| E 55364ca | claude-code | `bfee74db147de336` | 12 | none |
| E 55364ca | codex | `181e30141cfe8881` | 12 | removed frontmatter field argument-hint |
| D 6a8a1fc | claude-code | `b01987742275c966` | 11 | none |
| D 6a8a1fc | codex | `e860c512813ecc54` | 11 | removed frontmatter field argument-hint |
| C 8cd25ce (reference only) | claude-code | `c94eea1d952beed7` | 11 | compatibility: removed `evals/` |
| C 8cd25ce (reference only) | codex | `668d522c428932fc` | 11 | argument-hint; compatibility: removed `evals/` |

E's two packages are byte-identical to the Phase 2.1 distributions (`evals/results/phase2_1/packaging/SHA256SUMS`).
Each candidate keeps its own instructions: D's and E's `SKILL.md` bodies differ and each equals its own
commit. The only compatibility transformation is for production C, whose skill folder still holds its
development cases (`evals/`); they are removed and logged. Older candidates otherwise need none.

**Source mode** (`--install-mode source`) still exists for diagnosis. It is recorded as
`execution_mode.install = "source"` in every run and cannot be mixed with package mode in one run's attempts.

Regression tests: wrong host's package refused; altered archive (frontmatter edited, SHA-256 mismatch);
edited manifest; installed `SKILL.md` metadata changed, runtime file removed and extra file added after
install; package missing a runtime file fails validation; unsafe archive entry; package built from
another commit than the lock pins; missing distribution; tampering between preparation and start;
D runs get D's package; no-skill condition installs nothing.

## Activation evidence (sections 4 and 5)
See `PHASE_2_1_1_ACTIVATION_EVIDENCE.md`. Each run writes `out/activation.json` and copies the verdict
into `status.json`; the raw host stream stays in `out/host_stdout.txt`.

## Budget and usage (section 6)
See `PHASE_2_1_1_BUDGET_CONTROLS.md`.

## Retry isolation and cross-host isolation (section 7)
- A retry moves the failed attempt's `project/`, `scratch/` and `out/` to `runs/<id>/attempts/<n>/`
  (evidence preserved whole), rebuilds `project/` from the case's immutable fixture, checks the fixture
  hash against the one recorded at preparation, reinstalls the same verified package and checks that the
  rebuilt baseline hash equals the original. Any difference stops the batch.
- A Codex stale reply file (`last_message.txt`) cannot survive into a retry, because `out/` moves away whole.
- A run with status `ok` is never re-run or overwritten.
- Phase 2.1 left the failed attempt's edited project and scratch files in place for the retry (finding F8).
- A run is executed only by the runner of the host it was prepared for (`meta.host`) and installed for
  (`setup.host`); otherwise it is reported `host_mismatch` and nothing is installed (finding F9).
- `--max-attempts` (default 2) limits attempts per run, counted from the ledger.

Every attempt's `status.json` records: case ID, trial, attempt number, requested host, actual host
(resolved executable path, version, platform), condition and candidate commit, distribution file and
SHA-256, runtime manifest hash, installed path, fixture name and hash, baseline hash, requested and
reported model, execution mode (package or source; behaviour or locked), status, return code, activation
evidence, a permission check of the project diff (edited, files, violations), host-reported permission
denials, usage, cost, cost kind, per-run cap, start, finish and seconds, and retry details.

## Smaller corrections
- The host executable is the path resolved at preflight (`shutil.which`), so Windows `.cmd` shims work.
- `--model` is optional, detected from `--help`, and refused at preflight when not supported.
- Host output is read as UTF-8 with replacement, so a stray byte cannot crash a batch.
- `native_eval.py` wraps every step (preflight, packages, prepare, run, grade, collect, cleanup, ledger,
  verify-frozen, kit-check, plan-check). `prepare` refuses to reuse a label.
