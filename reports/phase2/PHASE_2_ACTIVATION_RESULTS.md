# Phase 2 activation results

**Simulated routing only.** A same-model agent was shown a list of 13 skills (this one plus 12 decoys such as frontend-design and code-review) with their descriptions and asked which, if any, it would load for each query, in batches of 25. This is not native activation in any host; native rates are measured in Phase 2G.

## Data
- Development set: `evals/activation/dev.jsonl`, 100 queries, 50 should trigger, 50 should not. It includes the 16 queries that were Phase 1's contaminated holdout and 40 new ones (spelling mistakes, Hinglish, fragments, near-misses such as "fix this bug", "explain this prompt string in my code", "run Midjourney for me").
- Sealed holdout: `evals/holdout/activation_holdout_v2.jsonl`, 54 queries, written by a separate agent, unread, **not run** (Aero's authorisation is needed).
- One borderline label: "make the hero section look premium" is labelled should-not-trigger (a plain build request). This choice is open to review.

## Results on the dev set
| Description | Chars | Recall | False activation | Misses |
| --- | --- | --- | --- | --- |
| B original | 862 | 50/50 | 0/50 | none |
| C baseline | 954 | 50/50 | 0/50 | none |
| dv1 | 673 | 47/50 | 0/50 | ACT-P30 (went to frontend-design), ACT-P13, ACT2-P10 |
| dv2 | 760 | 50/50 | 0/50 | none |
| **dv3 (candidate)** | **802** | **50/50** | **0/50** | none |
| Names only (Codex CLI 0.176+ default listing) | n/a | 34/50 | 0/50 | 16 |

## What this shows
- The candidate description is 16% shorter than C's with no measured loss on the dev set.
- The dev set is at a ceiling for B, C, dv2 and dv3, so it cannot show an improvement, only the absence of a regression.
- dv3 was chosen on the dev set, so its dev score is optimistic. The sealed holdout is the right test.
- When a host lists skill names only, as Codex CLI does by default from 0.176.0, simulated recall falls to 68%. Users of such hosts should call the skill by name, or set `omit_skill_descriptions = false` (documented by OpenAI; untested here).

## Not done
- No run of the sealed holdout.
- No repeated activation trials (one pass per variant).
- No native measurement in any host.

Raw answers and keys: `evals/results/activation-dev/`.
