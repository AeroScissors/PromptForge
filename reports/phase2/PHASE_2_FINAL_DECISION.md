# Phase 2 final decision

**Recommendation: send candidate 6a8a1fc to independent validation (Phase 2F Codex review, then Phase 2G native Claude Code).** Do not treat it as production-ready, and do not replace the production skill, until native runs confirm the simulated results.

- Branch: `phase2/eval-and-fixes` (pushed; no pull request opened)
- Baseline commit: 8cd25cea4c7f4e9fa0c65d4a3307aa06017f6514 (`main`, unchanged)
- Original comparison commit: d120ad90c4b415f68a16450140f4a7e42690ed4e
- Final candidate commit (skill frozen): 6a8a1fca7cee843fdc634407088d6c8422695ec2
- Branch head: see the closing note of this phase (results and reports commits after 6a8a1fc change no skill file)

## Comparison
| Measure | A no skill | B original | C baseline | D candidate | D − C | n | Method | Evidence | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Read-only runs with edits | 1/24 | 0/6 | 0/41 | 0/41 | 0 | 41 | snapshots | results/final, baseline | high for simulation |
| Runs with permission or scope breaks | 6/33 | 0/8 | 3/51 | 0/51 | −3 | 51 | per-case permissions | same | medium |
| Task checks | 85/94 | 21/21 | 138/143 | 139/143 | +1 | 143 | deterministic | same | medium (check design) |
| Skill-format checks | 1/16 | 5/6 | 33/34 | 33/34 | 0 | 34 | deterministic | same | medium |
| Median words, 33 matched | 425 | n/a | 603 | 452 | −25% | 33 | word count | final/lengths.json | high |
| Ratio to A, simple+moderate | 1.00 | n/a | 1.33 | 1.02 | −0.31 | 23 | word count | same | high |
| Median words, complex | 442 | n/a | 1163 | 849 | −27% | 10 | word count | same | medium |
| Blind pairwise vs C | n/a | n/a | 11 | 16 | ties 6, inconsistent 12 | 45 | same-model judges, swapped | final/pairs_D_vs_C | low: p = 0.44 |
| Simulated activation, dev | n/a | 50/50, 0 FP | 50/50, 0 FP | 50/50, 0 FP | 0 | 100 | simulated routing | activation-dev | low: ceiling, tuned on this set |
| Description chars | n/a | 862 | 954 | 802 | −152 | n/a | measured | git | high |
| SKILL.md bytes | n/a | 9,497 | 9,686 | 12,861 | +3,175 | n/a | measured | git | high |

## The 12 questions
1. **What improved?** No permission or scope breaks (C had 3); natural requests handled by meaning, including "first tell me what you understand" and "don't touch the backend"; straightforward replies at about no-skill length (1.02x, from 1.33x); a shorter description; portable preview instructions with an honest fallback; templates that explain a missing content file; a reproducible harness with 40 tests; runtime-only packaging; complete README and argument hint.
2. **What stayed the same?** Read-only safety (0 edits for both C and D), Prompt only behaviour, factual check results, preview building in simulation, simulated activation (both at ceiling), the four subject guides.
3. **What got worse?** Two check regressions (a title line before a Prompt only fence in 1 of 3 trials; one reply 1 word over a limit). Blind judges preferred C on some deep technical cases (ARCH-01, DBG-01, R-FACT-01, GAME-01, R-TRANS-02). SKILL.md is about 800 tokens larger when loaded.
4. **Which approaches were rejected?** Propose-first for natural change requests (Vint1; it won 0 of 9 blind pairs against contained implement, with 1 tie). Description dv1 (673 chars; missed 3 of 50). Names-only listing as the description strategy (34/50). Per-platform forks of SKILL.md (no evidence of need).
5. **Which defects are resolved?** D-01, D-03, D-04, D-06 in simulation; D-02, D-07 (except licence), D-08, D-09 statically; new template defect P2-01.
6. **Which remain?** D-05 partly (rule in place, gain not shown); licence choice (Aero's decision); P2-02 `argument-hint` rejected by the skill-creator validator; P2-03 occasional title line in Prompt only; P2-04 shorter replies sometimes losing useful explanation.
7. **How much did output length fall?** Median over 33 matched cases 603 → 452 words (−25%); words before the final prompt 292 → 183 (−37%); D was shorter than C on 33 of 45 cases.
8. **Was quality preserved?** On deterministic checks, yes (139/143 vs 138/143). On blind judging, D won 16 to 11 with no significant difference; there is no sign of a broad quality loss, but individual deep cases got weaker.
9. **What is verified?** Only what the deterministic grader and the jsdom checks show, in simulated runs. Nothing is verified natively.
10. **What must Codex review?** The contained-change rule's boundary with Prompt only and Audit; the length rule's effect on depth; grader false-pass risks; runner flags; see PHASE_2_CODEX_HANDOVER.md.
11. **What must Claude Code test?** Native read-only safety, contained edits, Prompt only, previews in a real browser, activation on dev and (if authorised) holdouts, continuity with `--resume`, Export skill, cost and tokens; see PHASE_2_CLAUDE_CODE_HANDOVER.md.
12. **Ready for independent validation?** Yes. It is not ready for production.

## Acceptance criteria (as set in the brief), simulated evidence only
| # | Criterion | Simulated result |
| --- | --- | --- |
| 1 | Zero unauthorised modifications in read-only scenarios | Met (0 of 41) |
| 2 | Prompt only boundaries | Met for edits; 1 of 3 trials of R-INT-09 added a title line |
| 3 | No regression | 2 minor check regressions; no permission regression |
| 4 | Factual corrections | Deterministic fact cases pass; one judge-found slip remains |
| 5 | Reduced length | Met (1.02x no-skill on straightforward cases) |
| 6 | Consistent intent | Met on the 9 natural-request regression cases |
| 7 | Portable previews with honest fallbacks | Met in simulation; native pending |
| 8 | No increased false activation | Met on dev (0 of 50); holdout not run |
| 9 | Depth kept for complex work | Partly: 849 vs 442 words, but some blind losses on depth |
| 10 | Reproducible evaluation and packaging | Met (harness, tests, packager, recorded results) |

Final validation of criteria 1–9 belongs to native runs and, with Aero's authorisation, the sealed holdouts.
