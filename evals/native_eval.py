#!/usr/bin/env python3
"""Native evaluation command line (Phase 2.1.1). Standard library only.

Every command takes an explicit --work folder (absolute or relative to where you run it). Nothing starts a
model unless `run` is given --execute. Typical order:

  python3 evals/native_eval.py preflight --host claude-code
  python3 evals/native_eval.py packages  --work W                       # freeze D and E, build + verify packages
  python3 evals/native_eval.py prepare   --work W --host claude-code --suite smoke --label smoke-cc
  python3 evals/native_eval.py run       --work W --host claude-code --label smoke-cc            # install + baseline only
  python3 evals/native_eval.py run       --work W --host claude-code --label smoke-cc --execute \\
          --max-budget-usd 0.50 --max-total-usd 10 --max-total-runs 25 --billing subscription
  python3 evals/native_eval.py grade     --work W --label smoke-cc --out R
  python3 evals/native_eval.py collect   --work W --out evidence.zip
  python3 evals/native_eval.py cleanup   --work W --projects --yes

Other commands: ledger (show | reconcile), verify-frozen (repository clone), kit-check (inside the
portable Native Test Kit, which has no git history), plan-check.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "runners"))
sys.path.insert(0, os.path.join(HERE, "tools"))
from pf_eval import harness  # noqa: E402
import budget  # noqa: E402
import claude_code  # noqa: E402
import codex  # noqa: E402
import native  # noqa: E402
import packages  # noqa: E402

RUNNERS = {"claude-code": claude_code, "codex": codex}
PLAN = os.path.join(HERE, "native", "native_plan.json")
FROZEN_E = "55364ca6d6ac9c5cb7a89f409ba734e32681f2f2"


def load_plan() -> dict:
    return json.load(open(PLAN, encoding="utf-8"))


def cmd_preflight(a):
    mod = RUNNERS[a.host]
    exe = "claude" if a.host == "claude-code" else "codex"
    helps = [["--help"]] if a.host == "claude-code" else [["--help"], ["exec", "--help"]]
    skill_dirs = ["~/.claude/skills"] if a.host == "claude-code" else ["~/.agents/skills", "~/.codex/skills"]
    pre = native.preflight(exe, helps, mod.REQUIRED, mod.OPTIONAL, skill_dirs)
    print(json.dumps(pre, indent=1))
    if a.out:
        harness.write_json(a.out, pre)
    return 1 if pre["problems"] else 0


KIT_ROOT = os.path.dirname(HERE)


def in_kit() -> bool:
    """True inside the portable Native Test Kit: candidate sources are shipped, there is no git history."""
    return os.path.exists(os.path.join(KIT_ROOT, "candidates", "CANDIDATES.json"))


def freeze_from_kit(work: str, names: list[str], with_no_skill: bool) -> dict:
    from pf_eval import core
    cands = harness.load_json(os.path.join(KIT_ROOT, "candidates", "CANDIDATES.json"))
    lock = {"conditions": {}, "history": [], "source": "native test kit"}
    for n in names:
        c = cands[n]
        skill = os.path.join(KIT_ROOT, "candidates", n, "technical-prompt")
        got = packages.manifest_hash(packages.tree_manifest(skill))
        if got != c["source_manifest_sha256"]:
            raise SystemExit(f"kit source for {n} does not match its recorded manifest ({got[:12]} vs {c['source_manifest_sha256'][:12]})")
        lock["conditions"][n] = {"label": c["label"], "ref": c["commit"], "commit": c["commit"], "worktree_dirty": False,
                                 "skill": skill, "files": core.snapshot(skill)}
    if with_no_skill:
        lock["conditions"]["A"] = {"label": "no skill", "skill": None}
    harness.write_json(os.path.join(work, "keys", "lock.json"), lock)
    return lock


def cmd_packages(a):
    work = os.path.abspath(a.work)
    lock_p = os.path.join(work, "keys", "lock.json")
    lock = harness.load_json(lock_p) if os.path.exists(lock_p) else None
    kit = in_kit()
    if not lock or any(c not in lock["conditions"] for c in a.candidates):
        if kit:
            lock = freeze_from_kit(work, a.candidates, a.with_no_skill)
        else:
            lock = harness.freeze(work, only=sorted(set(a.candidates) | ({"A"} if a.with_no_skill else set())))
    plan = load_plan()
    for c in a.candidates:
        want = plan["candidates"].get(c, {}).get("commit")
        if want and lock["conditions"][c]["commit"] != want:
            print(f"condition {c} resolves to {lock['conditions'][c]['commit']}, the plan pins {want}")
            return 1
    dists = packages.build_all(work, lock, a.hosts, a.candidates, from_kit=kit)
    bad = []
    for key, r in sorted(dists.items()):
        planned = plan.get("packages", {}).get(key)
        same = planned is None or planned["sha256"] == r["sha256"]
        if not same:
            bad.append(key)
        print(f"{key:18} {r['file']:34} {r['sha256'][:16]}  {len(r['runtime_manifest'])} files  "
              f"{'matches plan' if planned and same else ('NOT the planned package' if planned else 'not in plan')}  "
              f"{'; '.join(r['transformations'])}")
    print(f"records: {os.path.join(work, 'keys', 'distributions.json')}")
    return 1 if bad else 0


def cmd_prepare(a):
    work = os.path.abspath(a.work)
    plan = load_plan()
    if a.cases:
        ids = a.cases
    else:
        st = next((s for s in plan["stages"] if s["name"] == a.suite), None)
        if not st:
            print(f"unknown suite {a.suite}; plan stages: {[s['name'] for s in plan['stages']]}")
            return 1
        ids = st["ids"]
    trials = a.trials or (next((s["trials"] for s in plan["stages"] if s["name"] == a.suite), 1) if not a.cases else 1)
    cases = native.native_cases()
    missing = [i for i in ids if i not in cases]
    if missing:
        print(f"unknown ids: {missing}")
        return 1
    lock = harness.load_json(os.path.join(work, "keys", "lock.json"))
    for c in a.candidates:
        if c not in lock["conditions"]:
            print(f"condition {c} is not frozen in {work}; run `packages` first")
            return 1
    items = [{"case": i, "condition": c, "trial": t + 1, "host": a.host} for i in ids for c in a.candidates for t in range(trials)]
    if os.path.exists(os.path.join(work, "keys", f"manifest_{a.label}.json")):
        print(f"label {a.label} already exists in {work}; choose a new label (runs are never overwritten)")
        return 1
    m = harness.prepare(work, cases, items, seed=a.seed, label=a.label)
    print(f"{len(m)} runs prepared for {a.host} ({len(ids)} items x {len(a.candidates)} candidates x {trials} trials); "
          f"manifest {os.path.join(work, 'keys', 'manifest_' + a.label + '.json')}")
    return 0


def cmd_run(a, rest):
    if "--execute" in rest and not (a.pilot or a.after_pilot):
        keys = os.path.join(a.work, "keys")
        manifest = harness.load_json(os.path.join(keys, f"manifest_{a.label}.json"))
        if len(manifest) == 2 * len(load_plan()["smoke_suite"]):
            ids = {harness.load_json(os.path.join(keys, m["run_id"] + ".json"))["case"] for m in manifest}
            if ids == {i["id"] for i in load_plan()["smoke_suite"]}:
                raise SystemExit("Full smoke execution needs a pilot and an independent continuation review")
    if a.pilot or a.after_pilot:
        # The pilot is one of the 20 planned runs. Never start the whole suite
        # because a selector was empty or a pilot failed to finish.
        if any(x.split("=")[0] in ("--only", "--max-runs") for x in rest):
            raise SystemExit("Use the pilot options without other run selectors.")
        keys = os.path.join(a.work, "keys")
        manifest = harness.load_json(os.path.join(keys, f"manifest_{a.label}.json"))
        metas = [harness.load_json(os.path.join(keys, m["run_id"]+".json")) for m in manifest]
        pilot = [m for m in metas if m["case"]=="R-HELP-01" and m["condition"]=="E" and m["trial"]==1]
        expected = {(i["id"], c, 1) for i in load_plan()["smoke_suite"] for c in ("D","E")}
        if (len(pilot)!=1 or len(metas)!=len(expected) or any(m["host"]!=a.host for m in metas)
                or {(m["case"],m["condition"],m["trial"]) for m in metas}!=expected):
            raise SystemExit("Expected the full smoke manifest for this host.")
        rid = pilot[0]["run_id"]
        root = os.path.join(a.work, "runs", rid)
        print("E pilot R-HELP-01 evidence folder", os.path.abspath(os.path.join(root, "out")))
        if a.pilot:
            rest += ["--only", rid, "--max-runs", "1"]
        else:
            from pf_eval import core
            status = native.run_status(os.path.join(root,"out")) or {}
            if (status.get("status")!="ok" or status.get("candidate_commit")!=load_plan()["candidates"]["E"]["commit"]
                    or core.snapshot(os.path.join(root,"project")) != pilot[0]["before"]):
                raise SystemExit("Pilot missing, unsuccessful or modified. Review it before continuing.")
            from pathlib import Path
            from review_gate import digest, help_contract
            if not a.review_file:
                raise SystemExit("Missing independent review. Use comparison.py for G.")
            review = harness.load_json(a.review_file)
            out = Path(root) / "out"
            grade = harness.grade_run(a.work, rid, native.native_cases())
            ledger = harness.load_json(os.path.join(a.work, "ledger", a.host + ".json"))
            act = harness.load_json(str(out / "activation.json"))
            err = (out / "host_stderr.txt").read_text(encoding="utf8")
            rows = ledger["entries"]
            if not (review == {"approved": True, "metadata_accepted": True, "run_id": rid,
                               "evidence": digest([status, grade, ledger, act, err])}
                    and grade["status"] == "complete" and grade["checks_total"] == grade["checks_passed"] == 4
                    and help_contract((out / "reply.md").read_text(encoding="utf8"))
                    and not grade["edited"] and not grade["fixture_problems"] and not grade["previews"]
                    and status["returncode"] == 0 and status["host_requested"] == a.host
                    and "invalid openai.yaml" not in err.lower() and status["activation"] == act
                    and act["verdict"] == "confirmed" and ledger["host"] == a.host and len(rows) == 1
                    and rows[0]["run_id"] == rid and rows[0]["state"] == "settled" and rows[0]["status"] == "ok"
                    and status["distribution_sha256"] == load_plan()["packages"]["E|" + a.host]["sha256"]):
                raise SystemExit("Pilot review failed")
            for meta in metas:
                project = os.path.join(a.work, "runs", meta["run_id"], "project")
                if (meta["before"] != core.snapshot(project) or
                        meta["commit"] != load_plan()["candidates"][meta["condition"]]["commit"] or
                        meta.get("setup", {}).get("distribution_sha256") !=
                        load_plan()["packages"][meta["condition"] + "|" + a.host]["sha256"]):
                    raise SystemExit("Prepared environment drift")
            rest += ["--max-runs", str(len(metas)-1)]
    return RUNNERS[a.host].main(["--work", a.work, "--label", a.label] + rest)


def cmd_grade(a):
    work = os.path.abspath(a.work)
    cases = native.native_cases()
    rows = harness.grade_all(work, cases, a.label)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "runs.jsonl"), "w", encoding="utf-8") as fh:
        for r in rows:
            st = native.run_status(os.path.join(work, "runs", r["run_id"], "out")) or {}
            r["native_status"] = st.get("status")
            r["activation_verdict"] = (st.get("activation") or {}).get("verdict")
            r["distribution_sha256"] = st.get("distribution_sha256")
            r["attempt"] = st.get("attempt")
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    harness.write_json(os.path.join(a.out, "summary.json"), harness.summarize(rows))
    harness.write_json(os.path.join(a.out, "activation.json"), activation_summary(work, a.label, cases))
    print(f"graded {len(rows)} runs -> {a.out}")
    return 0


def activation_summary(work: str, label: str, cases: dict) -> dict:
    """Per condition: activation verdicts for queries that should and should not load the skill, and for
    explicit invocations. 'confirmed' on a should-not query is a false activation; 'unverified' is not
    counted either way."""
    out: dict = {}
    for m in harness.load_json(os.path.join(work, "keys", f"manifest_{label}.json")):
        meta = harness.load_json(os.path.join(work, "keys", m["run_id"] + ".json"))
        st = native.run_status(os.path.join(work, "runs", m["run_id"], "out")) or {}
        act = st.get("activation") or {}
        case = cases[meta["case"]]
        exp = case.get("activation_expected")
        explicit = bool(act.get("explicit_invocation_requested"))
        group = "explicit" if explicit else ("should_load" if exp is True else "should_not_load" if exp is False else "benchmark")
        c = out.setdefault(meta["condition"], {})
        g = c.setdefault(group, {"runs": 0, "confirmed": 0, "failed": 0, "unverified": 0, "not_run": 0})
        g["runs"] += 1
        g[act.get("verdict") or "not_run"] = g.get(act.get("verdict") or "not_run", 0) + 1
    return out


def cmd_collect(a):
    work = os.path.abspath(a.work)
    if not os.path.exists(os.path.join(work, "keys", "lock.json")):
        print(f"{work} is not a native work folder (no keys/lock.json)")
        return 1
    n = 0
    with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as z:
        for base, dirs, files in os.walk(work):
            rel = os.path.relpath(base, work).replace(os.sep, "/")
            parts = rel.split("/")
            dirs[:] = [d for d in dirs if not (len(parts) >= 2 and parts[0] == "runs" and d in ("project",) and not a.with_projects)]
            if parts[0] == "skills":
                continue  # exported source folders: rebuilt from git, not evidence
            for f in files:
                p = os.path.join(base, f)
                z.write(p, os.path.relpath(p, work))
                n += 1
        if a.results and os.path.isdir(a.results):
            for base, _, files in os.walk(a.results):
                for f in files:
                    p = os.path.join(base, f)
                    z.write(p, os.path.join("results", os.path.relpath(p, a.results)))
                    n += 1
    print(f"{n} files -> {a.out} (project copies {'included' if a.with_projects else 'left out; grades hold their diffs'})")
    return 0


def cmd_cleanup(a):
    work = os.path.abspath(a.work)
    if not os.path.exists(os.path.join(work, "keys", "lock.json")) or not os.path.isdir(os.path.join(work, "runs")):
        print(f"{work} is not a native work folder; nothing removed")
        return 1
    if not a.yes:
        print("add --yes to remove; run `collect` first")
        return 1
    if a.everything:
        shutil.rmtree(work)
        print(f"removed {work}")
        return 0
    removed = 0
    for rid in os.listdir(os.path.join(work, "runs")):
        for sub in ("project", "scratch"):
            p = os.path.join(work, "runs", rid, sub)
            if a.projects and os.path.isdir(p):
                shutil.rmtree(p)
                removed += 1
    shutil.rmtree(os.path.join(work, "skills"), ignore_errors=True)
    print(f"removed {removed} disposable project and scratch folders; keys, out, attempts, ledger and reports kept")
    return 0


def cmd_ledger(a):
    if a.action == "show":
        print(json.dumps(budget.Ledger.open(a.work, a.host).summary(), indent=1))
        return 0
    lg = budget.Ledger.open(a.work, a.host)
    e = lg.reconcile(a.run, a.attempt, a.cost, a.note)
    print(json.dumps(e, indent=1))
    return 0


def cmd_kit_check(a):
    """Inside the kit: the shipped packages and a rebuild from the shipped sources must both equal the plan."""
    if not in_kit():
        print("not inside the Native Test Kit; use verify-frozen in a repository clone")
        return 1
    import tempfile
    plan = load_plan()
    cands = harness.load_json(os.path.join(KIT_ROOT, "candidates", "CANDIDATES.json"))
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        for key, want in sorted(plan["packages"].items()):
            cand, host = key.split("|")
            shipped = os.path.join(KIT_ROOT, "dist", cand, host, want["file"])
            s1 = packages.sha256_file(shipped) if os.path.exists(shipped) else None
            r = packages.build_distribution(None, host, os.path.join(tmp, cand, host), cand,
                                            source_dir=os.path.join(KIT_ROOT, "candidates", cand, "technical-prompt"),
                                            commit=cands[cand]["commit"])
            ok = s1 == want["sha256"] == r["sha256"]
            print(f"{key:18} shipped {str(s1)[:16]} rebuilt {r['sha256'][:16]} plan {want['sha256'][:16]} {'ok' if ok else 'MISMATCH'}")
            if not ok:
                problems.append(key)
    print("kit packages verified" if not problems else f"mismatch: {problems}")
    return 1 if problems else 0


def cmd_verify_frozen(a):
    repo = os.path.dirname(HERE)
    problems = []
    diff = subprocess.run(["git", "-C", repo, "diff", "--stat", FROZEN_E, "--", "technical-prompt"], capture_output=True, text=True)
    status = subprocess.run(["git", "-C", repo, "status", "--porcelain", "--", "technical-prompt"], capture_output=True, text=True)
    if diff.stdout.strip() or status.stdout.strip():
        problems.append("technical-prompt/ differs from 55364ca:\n" + diff.stdout + status.stdout)
    plan = load_plan()
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        for key, want in sorted(plan["packages"].items()):
            cand, host = key.split("|")
            r = packages.build_distribution(plan["candidates"][cand]["commit"], host, os.path.join(tmp, cand, host), cand)
            ok = r["sha256"] == want["sha256"]
            print(f"{key:18} {r['sha256'][:16]} {'ok' if ok else 'DIFFERS from plan ' + want['sha256'][:16]}")
            if not ok:
                problems.append(f"{key} package differs from the plan")
    print("\n".join(problems) or "technical-prompt/ equals 55364ca and every planned package rebuilds to its recorded hash")
    return 1 if problems else 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("preflight"); s.add_argument("--host", choices=RUNNERS, required=True); s.add_argument("--out")
    s = sub.add_parser("packages"); s.add_argument("--work", required=True)
    s.add_argument("--candidates", nargs="+", default=["D", "E"]); s.add_argument("--hosts", nargs="+", default=list(RUNNERS))
    s.add_argument("--with-no-skill", action="store_true", help="also freeze condition A (no skill)")
    s = sub.add_parser("prepare"); s.add_argument("--work", required=True); s.add_argument("--host", choices=RUNNERS, required=True)
    s.add_argument("--label", required=True); s.add_argument("--suite", default="smoke"); s.add_argument("--cases", nargs="*")
    s.add_argument("--candidates", nargs="+", default=["D", "E"]); s.add_argument("--trials", type=int); s.add_argument("--seed", type=int, default=0)
    s = sub.add_parser("run", help="everything after --label goes to the host runner (see its --help)")
    s.add_argument("--work", required=True); s.add_argument("--host", choices=RUNNERS, required=True); s.add_argument("--label", required=True)
    s.add_argument("--review-file", help="Independent review record required for legacy smoke continuation")
    sel = s.add_mutually_exclusive_group()
    sel.add_argument("--pilot", action="store_true", help="Select only E R-HELP-01 in the prepared smoke suite")
    sel.add_argument("--after-pilot", action="store_true", help="Check the pilot and continue the same smoke suite")
    s = sub.add_parser("grade"); s.add_argument("--work", required=True); s.add_argument("--label", required=True); s.add_argument("--out", required=True)
    s = sub.add_parser("collect"); s.add_argument("--work", required=True); s.add_argument("--out", required=True)
    s.add_argument("--results"); s.add_argument("--with-projects", action="store_true")
    s = sub.add_parser("cleanup"); s.add_argument("--work", required=True); s.add_argument("--projects", action="store_true")
    s.add_argument("--everything", action="store_true"); s.add_argument("--yes", action="store_true")
    s = sub.add_parser("ledger"); s.add_argument("action", choices=("show", "reconcile")); s.add_argument("--work", required=True)
    s.add_argument("--host", choices=RUNNERS, required=True); s.add_argument("--run"); s.add_argument("--attempt", type=int)
    s.add_argument("--cost", type=float); s.add_argument("--note", default="")
    sub.add_parser("verify-frozen")
    sub.add_parser("kit-check")
    sub.add_parser("plan-check")
    if argv and argv[0] == "run":
        a, rest = ap.parse_known_args(argv)
        return cmd_run(a, rest)
    a = ap.parse_args(argv)
    if a.cmd == "plan-check":
        import build_native_plan
        return build_native_plan.main(["--check"])
    return {"preflight": cmd_preflight, "packages": cmd_packages, "prepare": cmd_prepare, "grade": cmd_grade,
            "collect": cmd_collect, "cleanup": cmd_cleanup, "ledger": cmd_ledger, "verify-frozen": cmd_verify_frozen,
            "kit-check": cmd_kit_check}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
