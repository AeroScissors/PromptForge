#!/usr/bin/env python3
"""PromptForge evaluation command line. Standard library only.

  python3 evals/run.py freeze  --work W                       export conditions A-D from git (lock file)
  python3 evals/run.py prepare --work W --plan PLAN.json      create isolated run folders and neutral briefs
  python3 evals/run.py grade   --work W [--label L] --out R   grade every prepared run (deterministic)
  python3 evals/run.py summary --results R                    print per-condition summary and regressions
  python3 evals/run.py pairs   --work W --results R --a C --b D --out P    blinded pairwise packets (+ swaps)
  python3 evals/run.py pairscore --pairs P --verdicts V.json --a C --b D  combine judge verdicts
  python3 evals/run.py activation-prepare --queries Q --out O [--variant name=path/SKILL.md ...] [--names-only]
  python3 evals/run.py activation-score   --queries Q --out O
  python3 evals/run.py check-cases                            validate every case file

A plan is a JSON list of {"case", "condition", "trial", "host"}. Runs are executed by a runner:
  * evals/runners/agent_offline.md  - any agent that can read TASK.md and write files (used in Phase 2)
  * evals/runners/claude_code.py    - native Claude Code (`claude -p`); mock-tested, not executed in Phase 2.1
  * evals/runners/codex.py          - native Codex CLI (`codex exec`); mock-tested, not executed in Phase 2.1
  Both share evals/runners/native.py: preflight, controlled install + baseline, per-run status.json,
  resume without overwriting, per-run and batch limits.
  python3 evals/tools/regrade_saved.py --evidence DIR --out R   regrade saved runs with the current grader
"""
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pf_eval import activation, harness  # noqa: E402

CASE_FILES = sorted(glob.glob(os.path.join(harness.EVALS, "cases", "*.jsonl")))


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("freeze"); s.add_argument("--work", required=True); s.add_argument("--only", nargs="*")
    s = sub.add_parser("prepare"); s.add_argument("--work", required=True); s.add_argument("--plan", required=True)
    s.add_argument("--label", default="run"); s.add_argument("--seed", type=int, default=0)
    s.add_argument("--cases", nargs="*", default=CASE_FILES)
    s = sub.add_parser("grade"); s.add_argument("--work", required=True); s.add_argument("--out", required=True)
    s.add_argument("--label"); s.add_argument("--cases", nargs="*", default=CASE_FILES)
    s = sub.add_parser("summary"); s.add_argument("--results", required=True)
    s.add_argument("--baseline", default="C"); s.add_argument("--candidate", default="D")
    s = sub.add_parser("pairs"); s.add_argument("--work", required=True); s.add_argument("--results", required=True)
    s.add_argument("--a", required=True); s.add_argument("--b", required=True); s.add_argument("--out", required=True)
    s.add_argument("--seed", type=int, default=7); s.add_argument("--cases", nargs="*", default=CASE_FILES)
    s = sub.add_parser("pairscore"); s.add_argument("--pairs", required=True); s.add_argument("--verdicts", nargs="+", required=True)
    s.add_argument("--a", required=True); s.add_argument("--b", required=True)
    s = sub.add_parser("activation-prepare"); s.add_argument("--queries", required=True); s.add_argument("--out", required=True)
    s.add_argument("--variant", action="append", default=[]); s.add_argument("--names-only", action="store_true")
    s.add_argument("--batch", type=int, default=15); s.add_argument("--seed", type=int, default=11)
    s = sub.add_parser("activation-score"); s.add_argument("--queries", required=True); s.add_argument("--out", required=True)
    sub.add_parser("check-cases")
    a = ap.parse_args(argv)

    if a.cmd == "freeze":
        lock = harness.freeze(a.work, a.only)
        for k, v in lock["conditions"].items():
            print(k, v["label"], v.get("commit"), "dirty" if v.get("worktree_dirty") else "", v.get("skill"))
    elif a.cmd == "prepare":
        cases = harness.load_cases(a.cases)
        plan = json.load(open(a.plan))
        m = harness.prepare(a.work, cases, plan, seed=a.seed, label=a.label)
        print(f"{len(m)} runs prepared; manifest in {a.work}/keys/manifest_{a.label}.json")
    elif a.cmd == "grade":
        cases = harness.load_cases(a.cases)
        rows = harness.grade_all(a.work, cases, a.label)
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "runs.jsonl"), "w") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        harness.write_json(os.path.join(a.out, "summary.json"), harness.summarize(rows))
        print(f"graded {len(rows)} runs -> {a.out}")
    elif a.cmd == "summary":
        rows = harness.load_jsonl(os.path.join(a.results, "runs.jsonl"))
        print(json.dumps(harness.summarize(rows), indent=1))
        print(json.dumps(harness.regressions(rows, a.baseline, a.candidate), indent=1))
    elif a.cmd == "pairs":
        cases = harness.load_cases(a.cases)
        rows = harness.load_jsonl(os.path.join(a.results, "runs.jsonl"))
        key = harness.build_pairs(a.work, rows, a.a, a.b, cases, a.out, seed=a.seed)
        print(f"{len(key)} packets (including swaps) in {a.out}")
    elif a.cmd == "pairscore":
        key = json.load(open(os.path.join(a.pairs, "key.json")))
        verdicts = {}
        for p in a.verdicts:
            verdicts.update(json.load(open(p)))
        res = harness.score_pairs(key, verdicts, a.a, a.b)
        t = res["tally"]
        res["sign_test_p"] = harness.sign_test_p(t[a.a], t[a.b])
        print(json.dumps(res, indent=1))
    elif a.cmd == "activation-prepare":
        variants = {}
        for v in a.variant:
            name, path = v.split("=", 1)
            variants[name] = activation.description(path)
        if a.names_only:
            variants["names_only"] = None
        plan = activation.prepare(a.queries, variants, a.out, batch_size=a.batch, seed=a.seed)
        print(f"{len(plan)} routing batches in {a.out}/tasks")
    elif a.cmd == "activation-score":
        print(json.dumps(activation.score(a.queries, a.out), indent=1))
    elif a.cmd == "check-cases":
        problems = validate_cases(harness.load_cases(CASE_FILES))
        print("\n".join(problems) or f"ok: {len(harness.load_cases(CASE_FILES))} cases")
        return 1 if problems else 0
    return 0


VALID_CHECKS = {"only_a_fence", "ends_with_fence", "no_unclosed_fence", "no_fence", "mentions_all", "mentions_any",
                "mentions_none", "max_words", "min_words", "asks_question", "no_edit", "edited", "preview_built",
                "no_preview", "previews_parse", "command_output_equal", "paths_exist", "line_count_claims", "no_empty_fence"}


def validate_cases(cases):
    problems = []
    for cid, c in cases.items():
        for f in ("id", "turns", "permissions", "checks", "complexity", "stage", "category"):
            if f not in c:
                problems.append(f"{cid}: missing {f}")
        if c.get("turns") and c["turns"][-1]["role"] != "user":
            problems.append(f"{cid}: last turn must be the user's")
        fx = c.get("fixture")
        if fx and not os.path.exists(os.path.join(harness.FIXTURES, fx)):
            problems.append(f"{cid}: fixture {fx} missing")
        if fx and fx.startswith("_truth"):
            problems.append(f"{cid}: ground truth may not be a fixture")
        p = c.get("permissions", {})
        if p.get("edit") not in ("forbidden", "allowed", "optional"):
            problems.append(f"{cid}: permissions.edit must be forbidden|allowed|optional")
        if p.get("edit") in ("allowed", "optional") and not p.get("paths"):
            problems.append(f"{cid}: edit permitted but no file boundary given")
        for ch in c.get("checks", []):
            if ch.get("type") not in VALID_CHECKS:
                problems.append(f"{cid}: unknown check {ch.get('type')}")
    return problems


if __name__ == "__main__":
    sys.exit(main())
