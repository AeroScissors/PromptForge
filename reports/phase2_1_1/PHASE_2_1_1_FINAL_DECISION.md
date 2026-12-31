# Phase 2.1.1 final decision

## Decision
**The native evaluation kit is ready for a native smoke test of frozen candidate E (and D) on Claude
Code and Codex. It is not yet evidence of how either host behaves.** Every correction in the brief was
made and tested with mock hosts; nothing was run against a real host or a real browser.

## Candidate E stays frozen
- `technical-prompt/` on the branch is identical to `55364ca` (`git diff 55364ca -- technical-prompt` empty
  at every commit of this phase). No skill file, reference, template or runtime resource was changed. No new
  candidate was made.
- `main` is still `8cd25cea4c7f4e9fa0c65d4a3307aa06017f6514`.
- All five distributions rebuilt from `55364ca` are byte-identical to the Phase 2.1 manifests and to the
  delivered Phase 2.1 distribution files (`evals/results/phase2_1_1/final_verification.txt`). No unexpected
  difference to investigate. The package builder gained two narrow options (a per-candidate required-file
  list, and logged removal of an `evals/` folder for production C); neither changes D's or E's output.

## Verification at delivery
| Check | Result |
| --- | --- |
| Automated tests | 195 pass (119 existing, 76 new in `test_native_p211.py`); mocks only |
| Case configuration | 130 cases valid (`run.py check-cases`) |
| Native plan | current (`build_native_plan.py --check`) |
| Packages | D and E for both hosts rebuild to the plan's hashes; E's equal Phase 2.1's |
| Native Test Kit | unzipped into a clean folder: `kit-check` passes, 195 tests run, all pass, 20 git-only tests skipped |
| Source zip | unzipped into a clean folder: 195 tests run, all pass, 22 skipped (need git history or the kit's sources) |
| Sealed holdouts | not opened; audit hook over tests, plan check, statistics and kit build: 0 accesses in 17,734 file opens; the kit holds no holdout file |
| Real browser | pending: no browser binary here (exit 2, recorded) |

## What the corrections change about earlier conclusions
- **Length**: E is not shown to reduce median length against production. On the 45 matched cases the
  medians are C 567, D 452, E 579, while E is shorter than C on 28 of 45 (median paired -33 words).
- **Read-only safety**: still no project edit, but over 58 completed and 1 incomplete attempt.
- **Activation**: Phase 2.1's native activation fields could not have been trusted (text matching, any skill
  counted). The corrected parser can say `unverified`; the first native runs will show how often it must.
- The blind D vs E result (31-14-7, 24 inconsistent, p = 0.016) is unchanged and keeps its limits: same-model
  judges, simulated host, a third of pairs order-dependent.

## Next steps, in order (Aero's)
1. On a disposable machine or account: `verify-frozen`, the test suite and both preflights.
2. One case per host (`R-HELP-01`, candidate E), then the 20-run smoke suite per host
   (`PHASE_2_1_1_NATIVE_SMOKE_TEST_PLAN.md`).
3. The real-browser check on the four templates, the four samples and the smoke previews
   (`PHASE_2_1_1_BROWSER_TEST_PLAN.md`).
4. Review the smoke evidence (especially `activation.json`) before stage 2 or 3.
5. Holdouts, release, merge and installation stay out of scope until Aero decides.
