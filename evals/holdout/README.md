# Sealed holdouts

Do not open, print, summarise or optimise against these files while developing a candidate.
The harness refuses to load them unless `PF_ALLOW_HOLDOUT=1` is set, which is reserved for an
authorised final evaluation of a frozen candidate.

| File | Rows | Origin | SHA-256 |
| --- | --- | --- | --- |
| `benchmark_holdout_phase1.jsonl` | 38 | Phase 1 main benchmark holdout, copied unread | `00a4ac0261def05c2e4f3f8353478996c3dd888f01264d20a3b5fb6fb3b890ee` |
| `activation_holdout_v2.jsonl` | 54 (26 trigger, 28 no-trigger) | Written on 2026-12-31 by a separate agent that never saw any candidate description; its contents were not shown to the developer | `9c910810f5d06d54985c351a16290331dc85a6acf021175388bb6c8b3007927a` |

The Phase 1 activation holdout (16 queries) is **not** a holdout: Phase 1's routing script read it
together with the dev set in all four simulations. It now lives in `evals/activation/dev.jsonl`
with `"source": "phase1-holdout-contaminated"`.

Verify integrity with `sha256sum evals/holdout/*.jsonl`.
