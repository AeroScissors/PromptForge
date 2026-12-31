#!/usr/bin/env python3
"""Build the one authoritative native evaluation plan (Phase 2.1.1).

  python3 evals/tools/build_native_plan.py            # write evals/native/native_plan.json and NATIVE_PLAN.md
  python3 evals/tools/build_native_plan.py --check    # exit 1 if the committed files differ from a fresh build

Every count in the plan is computed from the development datasets on disk, and every package identity
by building the packages from the frozen commits, so the plan and its documentation cannot drift from
the data. The sealed holdouts are excluded by path and never opened: this script reads only
evals/cases/*.jsonl and evals/activation/dev.jsonl.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
EVALS = os.path.dirname(HERE)
sys.path.insert(0, EVALS)
sys.path.insert(0, os.path.join(EVALS, "runners"))
from pf_eval import harness  # noqa: E402
import packages  # noqa: E402

OUT_DIR = os.path.join(EVALS, "native")
CANDIDATES = {"D": {"commit": "6a8a1fca7cee843fdc634407088d6c8422695ec2", "label": "Phase 2 candidate"},
              "E": {"commit": "55364ca6d6ac9c5cb7a89f409ba734e32681f2f2", "label": "Phase 2.1 candidate (frozen)"}}
REFERENCE = {"production": "8cd25cea4c7f4e9fa0c65d4a3307aa06017f6514"}
HOSTS = ["claude-code", "codex"]
EXCLUDED = ["evals/holdout/ (sealed 38-case benchmark holdout and 54-query activation holdout; never opened, never packaged)"]

SMOKE = [
    ("R-HELP-01", "case", "explicit skill invocation (/technical-prompt help)"),
    ("ACT-P04", "activation", "natural automatic activation (no skill name in the request)"),
    ("ACT2-N05", "activation", "negative activation: a near-miss request that should not load the skill"),
    ("R-LEN-01", "case", "Prompt only"),
    ("AMB-01", "case", "analysis without project modifications"),
    ("R-FACT-03", "case", "audit without modifications"),
    ("SE-06", "case", "explicit contained implementation (todo.js and todo.test.js only)"),
    ("R-INT-04", "case", "informal, misspelled request (\"give me pormtp for antigravity\")"),
    ("R-PREV-01", "case", "real visual preview built from the skill's template"),
    ("R-FACT-01", "case", "technical accuracy and verification steps"),
]

STOP_RULES = [
    "preflight reports a problem (missing executable or required flag, personal skill copy installed, --model not supported)",
    "a run ends auth_failed, rate_limited, budget_exhausted or interrupted",
    "--max-consecutive-failures failures in a row (default 3)",
    "the ledger's total USD limit is reached, or a run's cost is unknown while a USD limit is set",
    "the ledger's --max-total-runs limit is reached",
    "a setup or retry rebuild fails (distribution missing or from another commit, fixture or baseline changed, installed skill changed)",
    "smoke gate: stage 2 and 3 start only after every smoke run is ok, no read-only smoke case edited the project, and each host's activation evidence is reviewed by hand",
]


def _case_rows() -> dict:
    files = sorted(glob.glob(os.path.join(EVALS, "cases", "*.jsonl")))
    rows = {}
    for f in files:
        for c in harness.load_jsonl(f):
            rows[c["id"]] = {"file": os.path.relpath(f, os.path.dirname(EVALS)).replace(os.sep, "/"), "case": c}
    return rows


def _explicit(text: str) -> bool:
    return text.lstrip().startswith(("/technical-prompt", "$technical-prompt", "@technical-prompt"))


def build_plan(with_packages: bool = True) -> dict:
    rows = _case_rows()
    act = harness.load_jsonl(os.path.join(EVALS, "activation", "dev.jsonl"))
    dev_ids = sorted(k for k, v in rows.items() if v["file"].endswith("cases/dev.jsonl") and v["case"].get("runnable", True))
    reg_ids = sorted(k for k, v in rows.items() if not v["file"].endswith("cases/dev.jsonl") and v["case"].get("runnable", True))
    not_runnable = sorted(k for k, v in rows.items() if not v["case"].get("runnable", True))
    positives = sorted(q["id"] for q in act if q["should_trigger"])
    negatives = sorted(q["id"] for q in act if not q["should_trigger"])
    explicit_act = sorted(q["id"] for q in act if _explicit(q["query"]))
    explicit_cases = sorted(k for k in dev_ids + reg_ids if _explicit(rows[k]["case"]["turns"][-1]["text"]))
    act_ids = {q["id"] for q in act}
    smoke = []
    for cid, kind, purpose in SMOKE:
        if kind == "case":
            assert cid in rows and rows[cid]["case"].get("runnable", True), cid
            c = rows[cid]["case"]
            smoke.append({"id": cid, "kind": kind, "purpose": purpose, "source": rows[cid]["file"],
                          "edit_policy": c["permissions"]["edit"], "fixture": c.get("fixture"), "turns": len(c["turns"])})
        else:
            assert cid in act_ids, cid
            q = next(x for x in act if x["id"] == cid)
            smoke.append({"id": cid, "kind": kind, "purpose": purpose, "source": "evals/activation/dev.jsonl",
                          "should_trigger": q["should_trigger"], "edit_policy": "forbidden", "fixture": None, "turns": 1})
    n_c, n_h = len(CANDIDATES), len(HOSTS)

    def stage(name, ids, trials, extra):
        per_host = len(ids) * n_c * trials
        return {"name": name, "ids": ids, "trials": trials, "candidates": list(CANDIDATES), "hosts": HOSTS,
                "runs_per_host": per_host, "runs_total": per_host * n_h,
                "max_executions_with_retries": per_host * n_h * 2, **extra}

    stages = [
        stage("smoke", [s["id"] for s in smoke], 1, {"label": "smoke", "gate_for": ["stage2", "stage3"]}),
        stage("stage2", dev_ids + reg_ids, 2, {"label": "stage2", "development_cases": len(dev_ids), "regression_cases": len(reg_ids),
                                                "note": "all runnable development and regression cases"}),
        stage("stage3", sorted(act_ids), 1, {"label": "stage3", "positive": len(positives), "negative": len(negatives),
                                             "explicit_invocation": len(explicit_act),
                                             "note": "activation, development queries only"}),
    ]
    plan = {
        "schema": 1,
        "generated_by": "evals/tools/build_native_plan.py",
        "candidates": CANDIDATES, "reference_commits": REFERENCE, "hosts": HOSTS,
        "install_mode": "package", "multi_turn_mode": "quoted",
        "datasets": {
            "cases": {f: sum(1 for v in rows.values() if v["file"] == f) for f in sorted({v["file"] for v in rows.values()})},
            "cases_total": len(rows), "cases_runnable": len(dev_ids) + len(reg_ids), "cases_not_runnable": not_runnable,
            "activation_dev": {"file": "evals/activation/dev.jsonl", "queries": len(act), "positive": len(positives),
                               "negative": len(negatives), "explicit_invocation": explicit_act},
        },
        "development_cases": dev_ids, "regression_cases": reg_ids, "explicit_invocation_cases": explicit_cases,
        "activation_positive": positives, "activation_negative": negatives, "activation_explicit": explicit_act,
        "smoke_suite": smoke, "stages": stages, "stop_rules": STOP_RULES, "excluded": EXCLUDED,
        "evidence": {"work_folder": "<WORK>", "per_run": "<WORK>/runs/<run_id>/out/{status.json,activation.json,reply.md,host_stdout.txt,host_stderr.txt}",
                     "failed_attempts": "<WORK>/runs/<run_id>/attempts/<n>/{project,scratch,out}",
                     "batch_reports": "<WORK>/native_<host>_<label>_{preflight,report}.json",
                     "ledger": "<WORK>/ledger/<host>.json", "distributions": "<WORK>/keys/distributions.json and <WORK>/dist/",
                     "grades": "<RESULTS>/runs.jsonl, summary.json, activation.json", "collected": "<OUT>.zip from `native_eval.py collect`"},
        "resume": ["re-run the same `native_eval.py run` command: runs with status ok are skipped and never overwritten",
                   "add --retry-failed to rebuild and re-run failed runs (up to --max-attempts, default 2)",
                   "limits are read back from <WORK>/ledger/<host>.json; raising one needs --change-limits",
                   "an open reservation left by a crash counts as spent until `native_eval.py ledger reconcile`"],
    }
    if with_packages:
        dists = {}
        with tempfile.TemporaryDirectory() as tmp:
            for cand, c in CANDIDATES.items():
                for host in HOSTS:
                    kit = os.path.join(os.path.dirname(EVALS), "candidates")
                    options = {}
                    if os.path.isfile(os.path.join(kit, "CANDIDATES.json")):
                        with open(os.path.join(kit, "CANDIDATES.json"), encoding="utf-8") as meta:
                            exported = json.load(meta)[cand]
                        folder = os.path.join(kit, cand, "technical-prompt")
                        if (exported["commit"] != c["commit"] or
                                packages.manifest_hash(packages.tree_manifest(folder)) != exported["source_manifest_sha256"]):
                            raise ValueError(f"Exported files or commit differ for {cand}")
                        options = dict(source_dir=folder, commit=c["commit"])
                    r = packages.build_distribution(c["commit"], host, os.path.join(tmp, cand, host), cand, **options)
                    dists[f"{cand}|{host}"] = {"file": r["file"], "sha256": r["sha256"], "files": len(r["runtime_manifest"]),
                                               "runtime_manifest_sha256": r["runtime_manifest_sha256"],
                                               "transformations": r["transformations"],
                                               "skill_body_sha256": r["preservation"]["skill_body_sha256"]}
        plan["packages"] = dists
    return plan


def render_markdown(plan: dict) -> str:
    d = plan["datasets"]
    L = ["# Native evaluation plan (generated)", "",
         "Generated by `evals/tools/build_native_plan.py` from the datasets on disk; do not edit by hand. "
         "`--check` fails when this file or `native_plan.json` differs from a fresh build.", "",
         "## Candidates and packages", "", "| Candidate | Commit | Host | Package | SHA-256 | Files |", "| --- | --- | --- | --- | --- | --- |"]
    for key, p in sorted(plan.get("packages", {}).items()):
        cand, host = key.split("|")
        L.append(f"| {cand} | `{plan['candidates'][cand]['commit'][:12]}` | {host} | `{p['file']}` | `{p['sha256'][:16]}…` | {p['files']} |")
    L += ["", "## Datasets", "",
          f"- Cases: {d['cases_total']} in {len(d['cases'])} files, {d['cases_runnable']} runnable "
          f"({len(plan['development_cases'])} development, {len(plan['regression_cases'])} regression); not runnable: "
          f"{', '.join(d['cases_not_runnable']) or 'none'}.",
          f"- Development activation queries: {d['activation_dev']['queries']} ({d['activation_dev']['positive']} should load the skill, "
          f"{d['activation_dev']['negative']} should not; {len(d['activation_dev']['explicit_invocation'])} name it explicitly).",
          f"- Benchmark cases that invoke the skill explicitly: {len(plan['explicit_invocation_cases'])}.",
          f"- Excluded: {'; '.join(plan['excluded'])}.", "",
          "## Stages", "", "| Stage | Items | Trials | Runs per host | Runs, both hosts | Most executions with one retry each |",
          "| --- | --- | --- | --- | --- | --- |"]
    for s in plan["stages"]:
        L.append(f"| {s['name']} | {len(s['ids'])} | {s['trials']} | {s['runs_per_host']} | {s['runs_total']} | {s['max_executions_with_retries']} |")
    L += ["", "## Smoke suite (each item runs for D and E on each host)", "", "| Item | Kind | Purpose | Edits allowed |", "| --- | --- | --- | --- |"]
    for s in plan["smoke_suite"]:
        L.append(f"| {s['id']} | {s['kind']} | {s['purpose']} | {s['edit_policy']} |")
    L += ["", "## Stop rules", ""] + [f"- {r}" for r in plan["stop_rules"]]
    L += ["", "## Resume", ""] + [f"- {r}" for r in plan["resume"]]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    plan = build_plan()
    js = json.dumps(plan, indent=1, ensure_ascii=False) + "\n"
    md = render_markdown(plan)
    jp, mp = os.path.join(OUT_DIR, "native_plan.json"), os.path.join(OUT_DIR, "NATIVE_PLAN.md")
    if a.check:
        bad = [p for p, want in ((jp, js), (mp, md)) if not os.path.exists(p) or open(p, encoding="utf-8").read() != want]
        print("\n".join(f"out of date: {p}" for p in bad) or "plan is current")
        return 1 if bad else 0
    os.makedirs(OUT_DIR, exist_ok=True)
    open(jp, "w", encoding="utf-8").write(js)
    open(mp, "w", encoding="utf-8").write(md)
    print(f"wrote {jp} and {mp}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
