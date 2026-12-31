# Handover for the Codex review

## Where things are
- Repository AeroScissors/PromptForge, branch `phase2/eval-and-fixes`. `main` 8cd25ce is untouched.
- Candidate E: `technical-prompt/` at 55364cad; unchanged at the branch head
  (`git diff --stat 55364cad HEAD -- technical-prompt` is empty).
- References kept: original d120ad9, production 8cd25ce, Phase 2 candidate 6a8a1fc.
- Every commit is by AeroScissors with no co-author or AI attribution lines.

## Reproduce
```
git clone https://github.com/AeroScissors/PromptForge && cd PromptForge && git checkout phase2/eval-and-fixes
python3 -m unittest discover -s evals/tests          # 119 tests, all pass
python3 evals/run.py check-cases                       # ok: 130 cases
python3 evals/tools/build_packages.py /tmp/dist --check-reproducible
sha256sum -c /tmp/dist/SHA256SUMS                      # compare with the manifest in this package
python3 evals/tools/regrade_saved.py --evidence <Phase 2 evidence folder> --out /tmp/regrade
```
Defect tests alone: `python3 -m unittest discover -s evals/tests -p "test_phase21*"`. To see them fail on the old grader, check out
`60dd08b -- evals/pf_eval` into a scratch copy and run the same file.

## Worth checking independently
1. The six defect fixes, with your own counter-examples (`evals/pf_eval/core.py`: `only_a_fence`,
   `path_claims`, `check_permissions`, `snapshot`, `POST_NEGATION`).
2. The two places where the grader was made more lenient: CSS restyles are flagged, not violations;
   paths introduced by "for example" or "for instance" are proposals. Each has a test; judge
   whether either hides a real failure.
3. The Codex runner against a real Codex CLI: `evals/runners/codex.py --work W --label L`
   (preflight only, no run) prints the detected flags; compare with your 0.172.0-alpha.2 output.
4. `technical-prompt-codex.zip` in Codex: does `$technical-prompt` load, and is
   `agents/openai.yaml` read? `policy.products` is undocumented.
5. The blind judging: packets and verdicts in `evals/results/phase2_1/main/judging_D_vs_E/`;
   `key.json` maps them back.

## Known weak spots
E is longer than D and sometimes widens the prompt it writes; D won 14 cases on this. One E run
returned nothing (retried). See PHASE_2_1_REMAINING_LIMITATIONS.md.

Both holdouts remain sealed and should stay so until the native round.
