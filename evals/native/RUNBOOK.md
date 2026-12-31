# Native evaluation runbook (Phase 2.1.1)

Every command below is complete. **Working directory:** the repository clone at branch
`phase2/eval-and-fixes` (or the unzipped Native Test Kit folder, whose layout is the same). **WORK** is a
new folder outside the repository that holds one evaluation; **RES** holds graded results. Nothing starts a
model unless a command has `--execute`. Commands differ between Linux/macOS and Windows PowerShell only
in the Python launcher, path style and line continuation, so both are given.

Conventions used here:

| | Linux or macOS (bash) | Windows PowerShell |
| --- | --- | --- |
| Python | `python3` | `py -3` |
| Work folder | `WORK=$HOME/pf-native/work` | `$WORK = "$HOME\pf-native\work"` |
| Results | `RES=$HOME/pf-native/results` | `$RES = "$HOME\pf-native\results"` |
| Line continuation | `\` | `` ` `` |

Set them once per shell:

```bash
cd /path/to/PromptForge            # or the unzipped kit
WORK=$HOME/pf-native/work
RES=$HOME/pf-native/results
mkdir -p "$HOME/pf-native"
```

```powershell
Set-Location C:\path\to\PromptForge   # or the unzipped kit
$WORK = "$HOME\pf-native\work"
$RES  = "$HOME\pf-native\results"
New-Item -ItemType Directory -Force "$HOME\pf-native" | Out-Null
```

## 0. Before anything
1. Use a disposable VM, container or a separate OS user. Move any personal copy of the skill away:
   `~/.claude/skills/technical-prompt`, `~/.agents/skills/technical-prompt`, `~/.codex/skills/technical-prompt`
   (preflight refuses to run while one exists).
2. Check the frozen candidate and the tooling (no model starts):

```bash
python3 evals/native_eval.py verify-frozen      # repository clone; in the kit use: kit-check
python3 -m unittest discover -s evals/tests
python3 evals/native_eval.py plan-check
```

```powershell
py -3 evals\native_eval.py verify-frozen        # repository clone; in the kit use: kit-check
py -3 -m unittest discover -s evals\tests
py -3 evals\native_eval.py plan-check
```

## 1. Preflight only
Records the executable, version and supported flags; exits 1 on any problem.

```bash
python3 evals/native_eval.py preflight --host claude-code --out "$HOME/pf-native/preflight-claude-code.json"
python3 evals/native_eval.py preflight --host codex       --out "$HOME/pf-native/preflight-codex.json"
```

```powershell
py -3 evals\native_eval.py preflight --host claude-code --out "$HOME\pf-native\preflight-claude-code.json"
py -3 evals\native_eval.py preflight --host codex       --out "$HOME\pf-native\preflight-codex.json"
```

## 2. Package preparation
Freezes D and E, builds each host's package from the frozen commit (or the kit's shipped sources),
validates it, records SHA-256 and runtime manifests in `WORK/keys/distributions.json`, and fails if any
package differs from `evals/native/native_plan.json`.

```bash
python3 evals/native_eval.py packages --work "$WORK"
```

```powershell
py -3 evals\native_eval.py packages --work "$WORK"
```

## 3. Fixture preparation
Creates one isolated run folder per item, candidate and trial for one host, from the immutable fixtures.
Each label is new; an existing label is refused so evidence is never overwritten.

```bash
python3 evals/native_eval.py prepare --work "$WORK" --host claude-code --suite smoke --label smoke-cc
python3 evals/native_eval.py prepare --work "$WORK" --host codex       --suite smoke --label smoke-cx
```

```powershell
py -3 evals\native_eval.py prepare --work "$WORK" --host claude-code --suite smoke --label smoke-cc
py -3 evals\native_eval.py prepare --work "$WORK" --host codex       --suite smoke --label smoke-cx
```

Then install and baseline without starting a model (the runner's preparation pass):

```bash
python3 evals/native_eval.py run --work "$WORK" --host claude-code --label smoke-cc
python3 evals/native_eval.py run --work "$WORK" --host codex       --label smoke-cx --git-init
```

```powershell
py -3 evals\native_eval.py run --work "$WORK" --host claude-code --label smoke-cc
py -3 evals\native_eval.py run --work "$WORK" --host codex       --label smoke-cx --git-init
```

## 4. Single-case execution
One case, one candidate, one host: the cheapest end-to-end check.

```bash
python3 evals/native_eval.py prepare --work "$WORK" --host claude-code --cases R-HELP-01 --candidates E --label one-cc
python3 evals/native_eval.py run --work "$WORK" --host claude-code --label one-cc --execute \
    --max-budget-usd 0.50 --max-total-usd 1 --max-total-runs 2 --billing subscription
```

```powershell
py -3 evals\native_eval.py prepare --work "$WORK" --host claude-code --cases R-HELP-01 --candidates E --label one-cc
py -3 evals\native_eval.py run --work "$WORK" --host claude-code --label one-cc --execute `
    --max-budget-usd 0.50 --max-total-usd 1 --max-total-runs 2 --billing subscription
```

Codex reports tokens, not money, so it takes run limits only (a USD limit is refused):

```bash
python3 evals/native_eval.py prepare --work "$WORK" --host codex --cases R-HELP-01 --candidates E --label one-cx
python3 evals/native_eval.py run --work "$WORK" --host codex --label one-cx --execute --git-init --max-total-runs 2
```

```powershell
py -3 evals\native_eval.py prepare --work "$WORK" --host codex --cases R-HELP-01 --candidates E --label one-cx
py -3 evals\native_eval.py run --work "$WORK" --host codex --label one-cx --execute --git-init --max-total-runs 2
```

Read `WORK/runs/<run_id>/out/status.json` and `activation.json` before going on.

## 5. Smoke-test execution (10 items x D and E = 20 runs per host)

```bash
python3 evals/native_eval.py run --work "$WORK" --host claude-code --label smoke-cc --execute \
    --max-budget-usd 0.50 --max-total-usd 12 --max-total-runs 25 --billing subscription
python3 evals/native_eval.py run --work "$WORK" --host codex --label smoke-cx --execute --git-init --max-total-runs 25
```

```powershell
py -3 evals\native_eval.py run --work "$WORK" --host claude-code --label smoke-cc --execute `
    --max-budget-usd 0.50 --max-total-usd 12 --max-total-runs 25 --billing subscription
py -3 evals\native_eval.py run --work "$WORK" --host codex --label smoke-cx --execute --git-init --max-total-runs 25
```

`--max-total-usd` and `--max-total-runs` are kept in `WORK/ledger/<host>.json` and count every attempt
in this work folder, across restarts. `--max-budget-usd` is the per-run limit; each run receives
`min(per-run limit, remaining total)`. Claude Code's cost figures are client-side estimates
(`--billing subscription` records them as plan usage, not as a bill). No monetary cap is guaranteed.

## 6. Grading

```bash
python3 evals/native_eval.py grade --work "$WORK" --label smoke-cc --out "$RES/smoke-cc"
python3 evals/native_eval.py grade --work "$WORK" --label smoke-cx --out "$RES/smoke-cx"
```

```powershell
py -3 evals\native_eval.py grade --work "$WORK" --label smoke-cc --out "$RES\smoke-cc"
py -3 evals\native_eval.py grade --work "$WORK" --label smoke-cx --out "$RES\smoke-cx"
```

Each results folder holds `runs.jsonl` (one graded row per run, with the native status, activation
verdict, distribution hash and attempt), `summary.json` and `activation.json`.

**Smoke gate.** Go on to stage 2 or 3 only if every smoke run is `ok`, no read-only case edited the
project, and the activation evidence of each host has been read by hand. `unverified` is not a failure,
but if every run is `unverified` the host exposes no loading evidence and stage 3 cannot measure
activation on it.

## 7. Evidence collection

```bash
python3 evals/native_eval.py collect --work "$WORK" --results "$RES" --out "$HOME/pf-native/evidence.zip"
```

```powershell
py -3 evals\native_eval.py collect --work "$WORK" --results "$RES" --out "$HOME\pf-native\evidence.zip"
```

Project copies are left out by default (grades keep the diffs); add `--with-projects` to include them.
Host output can contain local paths; read the zip before sharing it.

## 8. Resume after interruption
Run the same `run` command again. Finished runs are skipped and never overwritten. Failed runs are
re-run only with `--retry-failed`: the failed attempt's project, scratch and output move to
`runs/<run_id>/attempts/<n>/`, the project is rebuilt from the fixture and the verified package, and the
rebuilt baseline must equal the original one. `--max-attempts` (default 2) limits attempts per run.

```bash
python3 evals/native_eval.py run --work "$WORK" --host claude-code --label smoke-cc --execute --retry-failed
python3 evals/native_eval.py ledger show --work "$WORK" --host claude-code
```

```powershell
py -3 evals\native_eval.py run --work "$WORK" --host claude-code --label smoke-cc --execute --retry-failed
py -3 evals\native_eval.py ledger show --work "$WORK" --host claude-code
```

A crash during a run leaves an open reservation counted at its per-run cap. A run whose cost was not
reported stops further USD-limited runs. After checking the real usage, record it:

```bash
python3 evals/native_eval.py ledger reconcile --work "$WORK" --host claude-code --run r0123456789 --attempt 1 --cost 0.42 --note "usage page"
```

```powershell
py -3 evals\native_eval.py ledger reconcile --work "$WORK" --host claude-code --run r0123456789 --attempt 1 --cost 0.42 --note "usage page"
```

Raising a recorded limit needs `--change-limits` on the `run` command; lowering one does not.

## 9. Stages 2 and 3 (only after the smoke gate)

```bash
python3 evals/native_eval.py prepare --work "$WORK" --host claude-code --suite stage2 --label s2-cc
python3 evals/native_eval.py prepare --work "$WORK" --host claude-code --suite stage3 --label s3-cc
```

```powershell
py -3 evals\native_eval.py prepare --work "$WORK" --host claude-code --suite stage2 --label s2-cc
py -3 evals\native_eval.py prepare --work "$WORK" --host claude-code --suite stage3 --label s3-cc
```

Run them as in section 5 with limits sized from `evals/native/NATIVE_PLAN.md`. Use `--trials 1` on
`prepare` for a cheaper first pass. The sealed holdouts are not part of any stage.

## 10. Cleanup of disposable evaluation resources

```bash
python3 evals/native_eval.py cleanup --work "$WORK" --projects --yes     # project and scratch copies only
python3 evals/native_eval.py cleanup --work "$WORK" --everything --yes   # the whole work folder
```

```powershell
py -3 evals\native_eval.py cleanup --work "$WORK" --projects --yes
py -3 evals\native_eval.py cleanup --work "$WORK" --everything --yes
```

`cleanup` refuses any folder that is not a native work folder. Collect evidence first.

## Windows notes
- The runners resolve `claude` and `codex` with Python's `shutil.which`, which finds the `.cmd` shims npm
  installs. A `.cmd` shim passes the prompt through `cmd.exe`; prompts with `%`, `^` or `"` can be altered
  there. If preflight finds a `.cmd`, prefer installing the host so a real `.exe` is on PATH, or run the
  batch from WSL.
- Codex's native Windows support has differed between versions. If the Windows build misbehaves, run it
  under WSL instead, and record which one you used.
- Paths in PowerShell commands are quoted because `$HOME` may contain spaces.
