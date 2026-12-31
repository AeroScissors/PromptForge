> Phase 2F.1 supersedes the execution examples below. For the G comparison use comparison.py
> with the new paired manifest only. Do not execute any historical pilot or continuation.
> Legacy --after-pilot now also requires an independent --review-file, validated checks,
> verified installed projects and confirmed activation. The archived commands alone cannot approve it.

# Native evaluation runbook (Phase 2.1.1)

Every command below is complete. **Working directory:** the extracted kit root or repository root. **WORK** is a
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
cd /path/to/PromptForge_211_Reviewed            # or the unzipped kit
WORK=$HOME/pf-native/work
RES=$HOME/pf-native/results
mkdir -p "$HOME/pf-native"
```

```powershell
Set-Location C:\path\to\PromptForge_211_Reviewed   # or the unzipped kit
$WORK = "$HOME\pf-native\work"
$RES  = "$HOME\pf-native\results"
New-Item -ItemType Directory -Force "$HOME\pf-native" | Out-Null
```

## 0. Before anything

Use a fresh work folder. You can test just one host by following only its lines throughout. Keep the same folder and labels for the pilot and continuation. On Windows, prefer WSL for the full unit suite. The mock executables require POSIX and their tests skip on native Windows.

Steps 0 to 3 run local checks and prepare separate disposable folders. Stop on a failed check for the selected host. Steps 4 and 5 use your account allowance. Check your sign-in and billing settings first. The subscription flag labels the cost recorded by the tool. It cannot choose your sign-in method or prevent charges. No step requires enabling paid overage.

1. Use an isolated evaluation environment. Check for personal copies without changing them at
   `~/.claude/skills/technical-prompt`, `~/.agents/skills/technical-prompt`, `~/.codex/skills/technical-prompt`
   (preflight refuses to run while one exists).
2. Check the frozen candidate and the tooling (no model starts):

```bash
python3 evals/native_eval.py kit-check
python3 -m unittest discover -s evals/tests
python3 evals/native_eval.py plan-check
```

```powershell
py -3 evals\native_eval.py kit-check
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

## 4. Run one pilot only after approving native usage

For a one-attempt Codex authorisation set --max-total-runs 1 --max-attempts 1 --billing subscription.
On compatible Codex builds add --isolated-config for ChatGPT authentication without user config,
memory reads, subagents or search. Keep that option for continuation. Check stderr for metadata
rejection and grade the response before any continuation. The wrapper checks process status and
project edits only. It cannot approve a result or establish activation.

The pilot selects candidate E on R-HELP-01 from the existing 20-run manifest. No additional case is created. Choose the single line for the host you want. A single invocation starts at most one run. The two-attempt limit allows a separately requested retry.

On Linux or macOS

```bash
python3 evals/native_eval.py run --work "$WORK" --host codex --label smoke-cx --pilot --execute --git-init --max-total-runs 2
python3 evals/native_eval.py run --work "$WORK" --host claude-code --label smoke-cc --pilot --execute --max-budget-usd 0.50 --max-total-usd 1 --max-total-runs 2 --billing subscription
```

On Windows PowerShell

```powershell
py -3 evals\native_eval.py run --work "$WORK" --host codex --label smoke-cx --pilot --execute --git-init --max-total-runs 2
py -3 evals\native_eval.py run --work "$WORK" --host claude-code --label smoke-cc --pilot --execute --max-budget-usd 0.50 --max-total-usd 1 --max-total-runs 2 --billing subscription
```

Stop and review the printed evidence folder. Check status.json, reply.md and activation.json. Expect five short examples, no project edits, the correct host and frozen package hash, and a successful status. If activation is unverified, review the raw transcript before proceeding. Never count missing evidence as a confirmed activation. If there is a failure, investigate it before using the same pilot command with --retry-failed.

## 5. Optional continuation after reviewing the pilot

Run only with your approval to increase this host's limit from two attempts to twenty total in this fresh work folder. The Claude example also increases the total estimated usage limit from $1 to $10, keeping the $0.50 per-run limit. Codex tracks attempts only. These are example limits. The higher limits require the explicit --change-limits option. Skip this section if you only want the pilot.

The wrapper checks that E's pilot completed without project edits. It skips this successful pilot and runs up to 19 remaining cases. If earlier attempts consumed the allowance, the ledger may stop the suite early. Check the ledger before making any further decision.

On Linux or macOS

```bash
python3 evals/native_eval.py run --work "$WORK" --host codex --label smoke-cx --after-pilot --execute --git-init --change-limits --max-total-runs 20
python3 evals/native_eval.py run --work "$WORK" --host claude-code --label smoke-cc --after-pilot --execute --change-limits --max-budget-usd 0.50 --max-total-usd 10 --max-total-runs 20 --billing subscription
```

On Windows PowerShell

```powershell
py -3 evals\native_eval.py run --work "$WORK" --host codex --label smoke-cx --after-pilot --execute --git-init --change-limits --max-total-runs 20
py -3 evals\native_eval.py run --work "$WORK" --host claude-code --label smoke-cc --after-pilot --execute --change-limits --max-budget-usd 0.50 --max-total-usd 10 --max-total-runs 20 --billing subscription
```

The ledger persists across restarts for each host. Estimated cost limits depend on the host's reporting and enforcement. No monetary cap is guaranteed.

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
python3 evals/native_eval.py run --work "$WORK" --host claude-code --label smoke-cc --after-pilot --execute --retry-failed
python3 evals/native_eval.py ledger show --work "$WORK" --host claude-code
```

```powershell
py -3 evals\native_eval.py run --work "$WORK" --host claude-code --label smoke-cc --after-pilot --execute --retry-failed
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

For these later labels omit both --pilot and --after-pilot. Use separately approved limits sized from `evals/native/NATIVE_PLAN.md`. Use `--trials 1` on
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
