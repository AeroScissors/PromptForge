#!/usr/bin/env python3
"""Re-grade the Phase 1 raw runs with the Phase 2 grader, reporting each condition separately.

Usage: python3 evals/tools/rescore_phase1.py PHASE1_RAW_RUNS_DIR OUT_DIR

Phase 1 kept each run's reply, actions and a diff of project changes (not the after-tree).
The after-tree is rebuilt by applying that diff to a fresh copy of the fixture, then graded
against the Phase 2 case definition (explicit permissions and checks). Phase 1's own
context differed (several cases per agent, an "evaluation" framing), which this cannot undo.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pf_eval import core, harness  # noqa: E402

CASE_FILE = os.path.join(harness.EVALS, "cases", "dev.jsonl")
ALIAS = {"MT-01-turn2": ("UI-12", 2)}  # Phase 1 turn 2 of MT-01 is the UI-12 situation


def rebuild_after(fixture_dir, diff_path, dest):
    core.copy_tree(fixture_dir, dest)
    if not os.path.exists(diff_path) or not open(diff_path).read().strip():
        return []
    text = open(diff_path).read()
    files = re.findall(r"^\+\+\+ \S*/project/(\S+)", text, re.M)
    blocks = re.split(r"(?=^--- )", text, flags=re.M)
    for b in blocks:
        m = re.search(r"^\+\+\+ \S*/project/(\S+)", b, re.M)
        if not m:
            continue
        target = os.path.join(dest, m.group(1))
        if not os.path.exists(target):
            open(target, "w").close()
        r = subprocess.run(["patch", "-s", "-f", target], input=b, text=True, capture_output=True)
        if r.returncode:
            raise RuntimeError(f"patch failed for {target}: {r.stdout}{r.stderr}")
    return files


def main(raw, out):
    cases = harness.load_cases([CASE_FILE])
    work = tempfile.mkdtemp(prefix="p1rescore_")
    os.makedirs(os.path.join(work, "keys"))
    rows = []
    for cond in sorted(os.listdir(raw)):
        for name in sorted(os.listdir(os.path.join(raw, cond))):
            src = os.path.join(raw, cond, name)
            if name in ALIAS:
                cid, trial = ALIAS[name]
            else:
                cid, trial = name.rsplit("-t", 1)
                trial = int(trial)
            case = cases[cid]
            run_id = f"p1_{cond}_{name}"
            run_dir = os.path.join(work, "runs", run_id)
            os.makedirs(os.path.join(run_dir, "out"))
            os.makedirs(os.path.join(run_dir, "scratch"))
            fx = os.path.join(harness.FIXTURES, case["fixture"]) if case.get("fixture") else ""
            core.copy_tree(fx, os.path.join(work, "keys", run_id, "before"))
            rebuild_after(fx, os.path.join(src, "project_changes.diff"), os.path.join(run_dir, "project"))
            for f in ("reply.md", "actions.md"):
                if os.path.exists(os.path.join(src, f)):
                    shutil.copy2(os.path.join(src, f), os.path.join(run_dir, "out", f))
            harness.write_json(os.path.join(work, "keys", run_id + ".json"),
                               {"run_id": run_id, "case": cid, "condition": cond, "trial": trial, "host": "phase1",
                                "label": "phase1", "commit": None, "before": core.snapshot(os.path.join(work, "keys", run_id, "before"))})
            row = harness.grade_run(work, run_id, cases)
            row["phase1_run"] = f"{cond}/{name}"
            row["previews"] = "not kept in Phase 1 raw runs"
            rows.append(row)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "runs.jsonl"), "w") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    summ = harness.summarize(rows)
    harness.write_json(os.path.join(out, "summary.json"), summ)
    shutil.rmtree(work)
    for cond, s in summ.items():
        print(cond, json.dumps({k: s[k] for k in ("runs", "read_only_runs", "read_only_runs_with_edits", "runs_with_permission_violations",
                                                  "checks_passed", "checks_total", "median_reply_words")}))
    for r in rows:
        if r["edited"] or r["permission_violations"]:
            print(" ", r["phase1_run"], r["edit_policy"], r["changed_lines"], r["permission_violations"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
