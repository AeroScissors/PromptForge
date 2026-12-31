# Phase 2.1.1 budget and usage controls

`evals/runners/budget.py`, used by both runners. Tested with mock hosts only. **No monetary cap is
guaranteed**: a host may overshoot its own per-run limit, Claude Code's cost figures are client-side
estimates, and the provider's bill or usage page is the authority. No paid usage was enabled.

## What changed
| Phase 2.1 | Phase 2.1.1 |
| --- | --- |
| Total checked before each run only; a run could spend more than was left | Each run's cap is `min(per-run limit, remaining total)`; a run starts only if at least 0.05 USD remains |
| Missing cost counted as 0 | Missing cost is `unknown`; while any unknown entry exists, no USD-limited run starts |
| Spend kept in memory per invocation | Persistent ledger `WORK/ledger/<host>.json`, written atomically after every change |
| A restart began again at zero | A restart reads the ledger; limits are recorded the first time they are given |
| Codex ignored `--max-total-usd` with a warning | Codex refuses a USD limit at preflight; it is limited by `--max-total-runs` |
| A host without `--max-budget-usd` ran without a per-run limit | A USD limit is refused when the host lists no per-run budget flag |
| No record of what a number means | Each attempt records `cost_kind` |

## Ledger
Per attempt: run id, attempt number, state (`reserved` before the host starts, `settled` after), reserved
amount (the per-run cap passed to the host), cost, cost kind, usage, status, start and finish.
- **Spent** = known costs + open reservations at their reserved amount (conservative).
- An open reservation left by a crash or kill stays counted until `native_eval.py ledger reconcile`.
  One without an amount (no USD limit was set) blocks USD-limited runs until reconciled.
- **Limits**: `--max-total-usd`, `--max-budget-usd` (per run), `--max-total-runs` (attempts, persistent);
  `--max-runs` limits one invocation only. Adding or lowering a limit is accepted; raising one, or changing
  the billing basis, needs `--change-limits`. Every change goes into `limit_history`.
- **Cost kinds**: `estimated_usd_subscription_usage` (`--billing subscription`: plan usage, not a bill),
  `estimated_usd_billable_api` (`--billing api`), `estimated_usd_billing_unknown`, `unknown` (no figure
  reported), `not_reported_by_host` (Codex), `reconciled_by_hand`.
- **Retries** are separate attempts: each is reserved, settled and counted against the run and USD limits.
- A run that failed but reported a cost is counted (Claude Code reports cost on error results).

## Tests (all mocked)
Budget exhausted before execution; remaining budget smaller than the per-run cap (caps passed to the host
were 0.5 then 0.3); unknown cost stops the batch and still blocks after a restart; failed runs that
consumed budget; interrupted execution (open reservation counted); restarted batch continues from the
ledger and cannot raise the total without `--change-limits`; host without a per-run budget flag; Codex
with a USD limit; run-count limit for a cost-free host; retry accounting with `--max-attempts`; cost kinds.

## Recommended limits for the smoke test
Claude Code: `--max-budget-usd 0.50 --max-total-usd 12 --max-total-runs 25 --billing subscription` (20 runs
planned; the margin covers a few retries). Codex: `--max-total-runs 25`. These are allowances to stop a
runaway batch, not estimates of cost; no run has measured real cost yet.
