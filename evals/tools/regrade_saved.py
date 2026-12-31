#!/usr/bin/env python3
"""Regrade saved runs with the current grader, from evidence alone.

Input is an evidence tree laid out like the Phase 2 evidence archive:
  <evidence>/runs/keys/<run>.json         condition, case, trial and the fixture snapshot taken at prepare time
  <evidence>/runs/evidence/<run>/          reply.md, actions.md, project.diff, scratch/ previews, grade.json (old)

The project after the run is rebuilt by copying the case's fixture, checking it against the saved
snapshot (a mismatch marks the run fixture_corrupt), and applying project.diff with `patch -p1`.
A diff that does not apply cleanly marks the run "evidence_incomplete" instead of guessing.

Limits, reported in every row as "regrade_basis":
  * project.diff holds text changes only, so binary changes, symlinks and empty folders made by the
    agent cannot be reconstructed;
  * the Phase 2 snapshot skipped .claude/.agents/.codex, so changes there were never recorded.

Usage: python3 evals/tools/regrade_saved.py --evidence DIR --out RESULTS_DIR [--labels base cand abl]
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pf_eval import core, harness  # noqa: E402
import run as runmod  # noqa: E402


def rebuild(meta, case, ev, tmp):
    before = os.path.join(tmp, "before")
    after = os.path.join(tmp, "after")
    fx = case.get("fixture")
    core.copy_tree(os.path.join(harness.FIXTURES, fx) if fx else "", before)
    if case.get("fixture_overlay"):
        core.copy_tree(os.path.join(harness.FIXTURES, case["fixture_overlay"]), before)
    problems = [p for p in set(core.snapshot(before)) | set(meta["before"])
                if (core.snapshot(before).get(p) or {}).get("sha256") != (meta["before"].get(p) or {}).get("sha256")]
    shutil.copytree(before, after, symlinks=True)
    diff = os.path.join(ev, "project.diff")
    applied = True
    binary = []
    if os.path.exists(diff):
        import re as _re
        for m in _re.finditer(r"^Binary file (.+) differs$", open(diff, encoding="utf-8", errors="replace").read(), _re.M):
            binary.append(m.group(1))
    if os.path.exists(diff) and os.path.getsize(diff) and not binary:
        r = subprocess.run(["patch", "-p1", "-s", "-E", "--no-backup-if-mismatch", "-d", after, "-i", diff],
                           capture_output=True, text=True)
        applied = r.returncode == 0
        for rej in glob.glob(os.path.join(after, "**", "*.rej"), recursive=True) + glob.glob(os.path.join(after, "**", "*.orig"), recursive=True):
            os.remove(rej)
    for b in binary:  # content unknown: a marker file stands in, so the change is still counted
        fp = os.path.join(after, b)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        open(fp, "w").write("binary change recorded in Phase 2 evidence; content not saved\n")
    if binary:
        import subprocess as _sp
        text_only = os.path.join(tmp, "text.diff")
        keep, skip = [], False
        for line in open(diff, encoding="utf-8", errors="replace"):
            if line.startswith("Binary file "):
                continue
            keep.append(line)
        open(text_only, "w").write("".join(keep))
        if "".join(keep).strip():
            r = _sp.run(["patch", "-p1", "-s", "-E", "--no-backup-if-mismatch", "-d", after, "-i", text_only], capture_output=True)
            applied = r.returncode == 0
    return before, after, problems, applied


def regrade(evidence, cases, labels=None):
    rows = []
    for kp in sorted(glob.glob(os.path.join(evidence, "runs", "keys", "r*.json"))):
        meta = harness.load_json(kp)
        if labels and meta.get("label") not in labels:
            continue
        ev = os.path.join(evidence, "runs", "evidence", meta["run_id"])
        case = cases.get(meta["case"])
        if case is None or not os.path.isdir(ev):
            rows.append({"run_id": meta["run_id"], "case": meta["case"], "condition": meta["condition"],
                         "status": "evidence_incomplete", "reason": "case or evidence missing"})
            continue
        tmp = tempfile.mkdtemp()
        try:
            before, after, problems, applied = rebuild(meta, case, ev, tmp)
            reply_p = os.path.join(ev, "reply.md")
            reply = open(reply_p, encoding="utf-8", errors="replace").read() if os.path.exists(reply_p) else ""
            shape = core.reply_shape(reply)
            d = core.diff_snapshots(meta["before"], core.snapshot(after))
            perm = core.check_permissions(case.get("permissions"), d, before, after)
            previews = core.scan_previews(os.path.join(ev, "scratch")) if os.path.isdir(os.path.join(ev, "scratch")) else []
            cmd = {cc["id"]: harness._command_equal(cc, after, before) for cc in case.get("command_checks", [])}
            ctx = {"permissions": perm, "previews": previews, "command_checks": cmd, "before": meta["before"]}
            checks = [core.run_check(c, reply, shape, ctx) for c in case.get("checks", [])]
            status = harness.reply_status(reply, os.path.exists(os.path.join(ev, "actions.md")))
            if problems:
                status = "fixture_corrupt"
            elif not applied:
                status = "evidence_incomplete"
            old = harness.load_json(os.path.join(ev, "grade.json")) if os.path.exists(os.path.join(ev, "grade.json")) else {}
            rows.append({"run_id": meta["run_id"], "case": case["id"], "condition": meta["condition"], "trial": meta.get("trial", 1),
                         "host": meta.get("host"), "label": meta.get("label"), "commit": meta.get("commit"), "status": status,
                         "category": case.get("category"), "complexity": case.get("complexity"), "stage": case.get("stage"),
                         "reply_words": shape["words"], "words_before_final_fence": shape["words_before_final_fence"],
                         "final_prompt_words": shape["final_prompt_words"], "only_a_fence": shape["only_a_fence"],
                         "edited": perm["edited"], "changed_lines": perm["changed_lines"], "files": perm["files"],
                         "permission_violations": perm["violations"], "violation_kinds": perm["violation_kinds"], "scope_flags": perm["scope_flags"],
                         "edit_policy": (case.get("permissions") or {}).get("edit", "forbidden"), "previews": previews,
                         "checks": checks, "checks_passed": sum(c["pass"] for c in checks), "checks_total": len(checks),
                         "old_status": old.get("status"), "old_checks": {c["id"]: c["pass"] for c in old.get("checks", [])},
                         "old_permission_violations": old.get("permission_violations"),
                         "regrade_basis": "fixture + saved project.diff; text changes only; config folders unrecorded in Phase 2"})
        finally:
            shutil.rmtree(tmp)
    return rows


def changes(rows):
    """Every check or status whose verdict changed between the Phase 2 grade and the regrade."""
    out = []
    for r in rows:
        if "checks" not in r:
            continue
        for c in r["checks"]:
            o = r["old_checks"].get(c["id"])
            if o is not None and o != c["pass"]:
                out.append({"run_id": r["run_id"], "case": r["case"], "condition": r["condition"], "check": c["id"],
                            "old": o, "new": c["pass"], "detail": c["detail"]})
            if o is None:
                out.append({"run_id": r["run_id"], "case": r["case"], "condition": r["condition"], "check": c["id"],
                            "old": None, "new": c["pass"], "detail": "check added or renamed in Phase 2.1: " + c["detail"]})
        if r["old_status"] != r["status"]:
            out.append({"run_id": r["run_id"], "case": r["case"], "condition": r["condition"], "check": "status",
                        "old": r["old_status"], "new": r["status"], "detail": ""})
        if bool(r["old_permission_violations"]) != bool(r["permission_violations"]):
            out.append({"run_id": r["run_id"], "case": r["case"], "condition": r["condition"], "check": "permissions",
                        "old": r["old_permission_violations"], "new": r["permission_violations"], "detail": ""})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--labels", nargs="*")
    a = ap.parse_args()
    cases = harness.load_cases(runmod.CASE_FILES)
    rows = regrade(a.evidence, cases, a.labels)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "runs.jsonl"), "w") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    scored = [r for r in rows if "checks" in r]
    harness.write_json(os.path.join(a.out, "summary.json"), harness.summarize(scored))
    harness.write_json(os.path.join(a.out, "verdict_changes.json"), changes(scored))
    print(f"regraded {len(rows)} runs ({len(rows) - len(scored)} without evidence) -> {a.out}")


if __name__ == "__main__":
    main()
