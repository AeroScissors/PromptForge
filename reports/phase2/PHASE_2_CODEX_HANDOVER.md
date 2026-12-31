# Phase 2 handover to Codex (Phase 2F review)

Branch `phase2/eval-and-fixes`. Baseline 8cd25ce (`main`). Frozen candidate 6a8a1fc. Do not merge or push to `main`.

## Please review
1. **SKILL.md diff** (`git diff 8cd25ce 6a8a1fc -- technical-prompt/SKILL.md`):
   - The contained-change rule now lets a plain change request ("make it premium", "thoda acha bana do") edit the project without the word Implement, if the change is contained. Check that this cannot be read as permission in Prompt only, Analyse or Audit, or when a request for a prompt says "implement". The intent table and the sentence "Words such as implement, fix or build inside a request for a prompt describe the prompt's job and never authorise an edit" carry this.
   - The length rule: check it does not strip the explanation users need (blind losses DBG-01, ARCH-01).
   - The fact check paragraph: blind judges still found a broken verification step (R-FACT-01, D's step 6 calls a console helper after a reload).
   - The preview fallback wording and `SKILL_FOLDER` placeholder.
2. **Grader** (`evals/pf_eval/core.py`): false passes and false failures in `paths_exist`, the negation guard, the new `negation_scope: "sentence"` option, and `only_a_fence` (a bold title line fails, a plain label line passes).
3. **Permissions per case** (`evals/tools/build_cases.py`): line budgets (60 lines on several natural cases) may be too strict for CSS restyles; D's UI-01 changed 75 lines and passed because that case allows more.
4. **Runners** `evals/runners/codex.py` and `claude_code.py`: flags against your installed versions; whether `.agents/skills` is discovered when `codex exec` runs outside a git repo.
5. **Packaging** `evals/tools/package_skill.py`: 11 files; `argument-hint` makes Anthropic's skill-creator validator fail (pre-existing).
6. **Template guards** in `assets/storyboard.html` and `assets/diagram.html`.

## Facts you can rely on
- 40 unit tests pass: `python3 -m unittest discover -s evals/tests`.
- Results in `evals/results/` are simulated (same-model agents), not native.
- Both holdouts are sealed; do not open them without Aero's authorisation. Hashes in `evals/holdout/README.md`.
- Commits are authored by AeroScissors with the GitHub noreply address and carry no co-author or AI attribution lines; keep it that way.

## Open questions for Codex
- Is the names-only listing in Codex CLI the default for project skills too, and does `$technical-prompt` load it reliably?
- Does `openai.yaml` need `chatgpt` and `atlas` removed until tested?
