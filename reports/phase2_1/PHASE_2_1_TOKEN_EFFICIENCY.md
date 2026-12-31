# Token efficiency

> **Phase 2.1.1 correction.** The medians in this report are full-dataset descriptive statistics, each over its own cases (C 45, D 76, E 76), so they do not compare E with C. On the 45 cases all three completed: C 567, D 452, E 579 words; E is shorter than C on 28 of 45 (median paired difference -33 words). E's 59 read-only attempts are 58 completed and 1 incomplete (R-INT-03 trial 1, no project edit). See `reports/phase2_1_1/PHASE_2_1_1_STATISTICAL_CORRECTIONS.md`.

Token counts are **estimates (bytes / 4)**; no tokenizer was available offline. Output tokens and
per-run token usage were not recorded by the simulated runner, so reply length is measured in words.
Data: `evals/results/phase2_1/token_sizes.json`, `main/all_rows.jsonl`.

## What loads, and when
| Version | SKILL.md bytes | ~tokens | Description chars (always loaded) | Lines |
| --- | --- | --- | --- | --- |
| A original d120ad9 | 9,497 | 2,374 | 862 | 83 |
| C production 8cd25ce | 9,686 | 2,422 | 954 | 83 |
| D Phase 2 6a8a1fc | 12,861 | 3,215 | 802 | 101 |
| **E Phase 2.1 55364ca** | **10,743** | **2,686** | 802 | 102 |
| E1 all-in-core (rejected) | 12,243 | 3,061 | 802 | 104 |
| F scope rule (rejected) | 10,983 | 2,746 | 802 | 102 |

E's core is 16.5% smaller than D's and 10.9% larger than C's. The description (metadata, loaded
in every session that lists skills) is unchanged from D and 152 characters shorter than C's.

References load only when needed: `preview.md` 2,232 bytes (only when building a preview),
`systems.md` 6,231 (D 5,263), `games-3d.md` 5,510 (D 5,140), `ui-ux.md` 4,143, `media.md` 8,013.
Templates (12 to 62 KB) are never read by the model; the preview is built with `cat`.

## Two lighter approaches compared (ablation, same 8 cases)
| | Core | Approach | Blind vs D |
| --- | --- | --- | --- |
| E1 | 12,243 B | every new rule inside SKILL.md | 6 to 2 |
| E2 = E | 10,743 B | new checks folded into existing sections, preview steps moved to a reference | 7 to 0, 1 inconsistent |
The smaller one judged better, so E2 was kept.

## Reply length (words, complete runs, the 76 cases)
| Stage or group | D median | E median |
| --- | --- | --- |
| all runs | 399.5 | 460.5 |
| simple cases | 187 | 199 |
| moderate | 432.5 | 487.5 |
| complex | 452 | 559 |
| Prompt only | 648.5 | 643 |
| plain requests ("natural") | 333 | 369.5 |
| Analyse | 1,026 | 931 |
| Preview | 474 | 579 |
| Implement | 226 | 290 |
| Prompt only with no brief | 112 | 25 |
Per case, E's mean is a median 1.10 times D's; E is more than 10% longer on 37 cases and more
than 10% shorter on 18. For comparison C's median on its 45 cases was 567.

**Verdict:** the load cost went down, the reply length went up. The extra length is mostly on
complex and preview cases, where the judges preferred E, but it also appears on some simple asks
(R-LEN-02 573 to 822 words), where they preferred D.
