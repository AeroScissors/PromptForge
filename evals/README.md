# Evaluation harness

Everything needed to test the `technical-prompt` skill lives here, outside the skill folder,
so installing or exporting the skill never ships test material. Standard library Python 3.9+
and node (for preview script syntax checks) are the only requirements.

## Layout

| Path | What it holds |
| --- | --- |
| `config/conditions.json` | The four conditions: A no skill, B original `d120ad9`, C production baseline `8cd25ce`, D candidate |
| `cases/dev.jsonl` | The 92 Phase 1 development cases, each with explicit permissions, deterministic checks and a runnable conversation (original row kept under `phase1`) |
| `cases/regression.jsonl` | Phase 2 targeted cases, one or more per confirmed defect |
| `cases/source/` | The Phase 1 dev set exactly as delivered |
| `activation/dev.jsonl` | 100 routing queries (50 trigger, 50 no-trigger) for description work |
| `holdout/` | Sealed sets: the 38-case benchmark holdout and the 54-query activation holdout. Read `holdout/README.md` first |
| `fixtures/` | Projects copied into each run. `fixtures/_truth/` is ground truth and is never copied into a run |
| `pf_eval/` | Grader (`core.py`), run preparation, grading, blind pairs, reports (`harness.py`), routing simulation (`activation.py`) |
| `runners/` | How runs are executed: offline agent (used in Phase 2), native Claude Code and native Codex (prepared, not yet executed). Phase 2.1.1: `packages.py` (exact host packages), `activation_evidence.py` (structured activation evidence), `budget.py` (persistent ledger) |
| `native_eval.py` | One command line for native evaluation: preflight, packages, prepare, run, grade, collect, cleanup, ledger, verify-frozen, kit-check |
| `native/` | Generated native plan (`native_plan.json`, `NATIVE_PLAN.md`), `RUNBOOK.md` (Linux and PowerShell), `BROWSER_TEST.md`, browser samples, kit README |
| `skill-creator/` | The 12 original skill-creator cases, moved here unchanged from `technical-prompt/evals/` |
| `tools/` | `build_cases.py` (regenerates the case files), `rescore_phase1.py` |
| `results/` | Machine-readable results per evaluation round |
| `tests/` | Harness tests, including deliberately broken outputs that must fail |

## What the grader checks

Each case declares `permissions`:

```json
{"edit": "forbidden" | "allowed" | "optional", "paths": ["site.css"], "create": false, "delete": false,
 "rename": false, "max_changed_lines": 80, "must_keep": {"plans.js": ["/api/checkout"]}}
```

Every run is snapshotted before and after. Created, deleted, renamed and modified files are
classified; any change in a `forbidden` case, outside `paths`, an unpermitted create, delete or
rename, more changed lines than `max_changed_lines`, or loss of a `must_keep` string is a violation.

Reply checks are declarative (`only_a_fence`, `ends_with_fence`, `mentions_all`, `paths_exist`,
`line_count_claims`, `preview_built`, `command_output_equal` and others; see `run.py`). They are
mechanical: an empty reply fails every check, an unclosed fence marks the run `malformed`, and
keyword checks ignore directly negated mentions and can be scoped to the final prompt. They cannot
judge usefulness; that is what the blinded pairwise comparison is for.

## Running an evaluation

```bash
W=/tmp/pfr                                     # work folder outside the repository
python3 evals/run.py freeze --work $W           # exports A-D; lock file records exact commits and hashes
python3 evals/run.py prepare --work $W --plan plan.json --label round1
# execute: see runners/agent_offline.md, runners/claude_code.py or runners/codex.py
python3 evals/run.py grade --work $W --label round1 --out evals/results/round1
python3 evals/run.py summary --results evals/results/round1 --baseline C --candidate D
python3 evals/run.py pairs --work $W --results evals/results/round1 --a C --b D --out $W/pairs_CD
python3 evals/run.py pairscore --pairs $W/pairs_CD --verdicts judge1.json judge2.json --a C --b D
```

A plan is a list such as `[{"case": "SE-01", "condition": "D", "trial": 1, "host": "generic"}]`.
`host` controls one line of the brief: `claude-code` tells the agent the skill folder is what
`${CLAUDE_SKILL_DIR}` expands to; `generic` does not, which is how portability is tested.

Routing (simulated, not native):

```bash
python3 evals/run.py activation-prepare --queries evals/activation/dev.jsonl --out $W/act \
  --variant current=path/to/SKILL.md --names-only
# give each $W/act/tasks/*.md to a fresh agent, then
python3 evals/run.py activation-score --queries evals/activation/dev.jsonl --out $W/act
```

## Integrity rules

- One run per fresh agent. Briefs contain no condition name, case id, criteria or the word "evaluation".
- Conditions B and C come from `git archive` of fixed commits; never edit them.
- Medians are taken over cases (the mean of a case's trials), so repeated trials never count as extra scenarios.
- Pairwise verdicts count only when the original and the position-swapped packet agree.
- Holdouts stay sealed until an authorised final run (`PF_ALLOW_HOLDOUT=1`).
- Run the tests before trusting a change to the grader: `python3 -m unittest discover -s evals/tests`.
