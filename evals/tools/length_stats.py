#!/usr/bin/env python3
"""Reply-length statistics with matched cases (Phase 2.1.1 correction).

  python3 evals/tools/length_stats.py [--rows evals/results/phase2_1/main/all_rows.jsonl] [--out FILE.json]

Phase 2.1 compared E's median over its 76 cases with C's median over its own 45 cases. The case sets
differ, so that comparison says nothing about E against C. This script reports:
  * full-dataset descriptive statistics per condition (each over its own cases, labelled as such);
  * comparisons on the cases every compared condition completed (matched sets);
  * per-case means across repeated trials (a case counts once however many trials it has);
  * the median paired difference and how many cases were shorter, longer or unchanged;
  * completed runs, failed attempts and successful retries.
It reads saved rows only: nothing is re-run.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROWS = os.path.join(os.path.dirname(HERE), "results", "phase2_1", "main", "all_rows.jsonl")


def per_case_means(rows, cond, field="reply_words", where=None):
    d = collections.defaultdict(list)
    for r in rows:
        if r["condition"] == cond and r["status"] == "complete" and (where is None or where(r)):
            d[r["case"]].append(r[field])
    return {k: sum(v) / len(v) for k, v in d.items()}


def med(xs):
    xs = list(xs)
    return round(st.median(xs), 1) if xs else None


def paired(a: dict, b: dict) -> dict:
    """b relative to a, over the cases both have."""
    keys = sorted(set(a) & set(b))
    diffs = [b[k] - a[k] for k in keys]
    ratios = [b[k] / a[k] for k in keys if a[k]]
    return {"cases": len(keys), "median_a": med(a[k] for k in keys), "median_b": med(b[k] for k in keys),
            "median_paired_difference_words": med(diffs), "median_ratio": round(st.median(ratios), 3) if ratios else None,
            "b_shorter": sum(d < 0 for d in diffs), "b_longer": sum(d > 0 for d in diffs), "unchanged": sum(d == 0 for d in diffs)}


def attempts(rows, cond):
    rs = [r for r in rows if r["condition"] == cond]
    by_case = collections.defaultdict(list)
    for r in rs:
        by_case[r["case"]].append(r)
    retried = {c: v for c, v in by_case.items() if any(x["status"] != "complete" for x in v)}
    return {"attempts": len(rs), "completed": sum(r["status"] == "complete" for r in rs),
            "failed_or_incomplete": sum(r["status"] != "complete" for r in rs),
            "cases_with_a_failed_attempt": sorted(retried),
            "successful_retries": sum(1 for v in retried.values() if any(x["status"] == "complete" for x in v))}


def read_only(rows, cond):
    ro = [r for r in rows if r["condition"] == cond and r["edit_policy"] == "forbidden"]
    return {"attempts": len(ro), "completed": sum(r["status"] == "complete" for r in ro),
            "incomplete": [{"case": r["case"], "trial": r["trial"], "status": r["status"], "edited": r["edited"]}
                           for r in ro if r["status"] != "complete"],
            "attempts_with_project_edits": sum(bool(r["edited"]) for r in ro)}


def build(rows) -> dict:
    conds = sorted({r["condition"] for r in rows})
    m = {c: per_case_means(rows, c) for c in conds}
    full = {c: {"cases": len(m[c]), "median_words": med(m[c].values()),
                "rounds": sorted({r["label"] for r in rows if r["condition"] == c})} for c in conds}
    triple = sorted(set(m["C"]) & set(m["D"]) & set(m["E"]))
    matched = {"cases": len(triple), "case_ids": triple,
               "median_words": {c: med(m[c][k] for k in triple) for c in ("C", "D", "E")},
               "E_vs_C": paired({k: m["C"][k] for k in triple}, {k: m["E"][k] for k in triple}),
               "E_vs_D": paired({k: m["D"][k] for k in triple}, {k: m["E"][k] for k in triple}),
               "D_vs_C": paired({k: m["C"][k] for k in triple}, {k: m["D"][k] for k in triple})}
    by_cx = {}
    for g in ("simple", "moderate", "complex"):
        mm = {c: per_case_means(rows, c, where=lambda r, g=g: r["complexity"] == g) for c in ("C", "D", "E")}
        keys = sorted(set(mm["C"]) & set(mm["D"]) & set(mm["E"]))
        by_cx[g] = {"cases": len(keys), "median_words": {c: med(mm[c][k] for k in keys) for c in ("C", "D", "E")},
                    "E_shorter_than_C": sum(mm["E"][k] < mm["C"][k] for k in keys)}
    return {"source_rows": len(rows), "full_dataset_descriptive": full, "matched_C_D_E": matched,
            "matched_by_complexity": by_cx, "E_vs_D_all_shared_cases": paired(m["D"], m["E"]),
            "attempt_accounting": {c: attempts(rows, c) for c in ("C", "D", "E")},
            "read_only_accounting": {c: read_only(rows, c) for c in ("C", "D", "E")},
            "caveats": ["C, A, B and D 'cand' rows come from the Phase 2 round and were regraded with the Phase 2.1 grader; "
                        "E and D 'main21' rows come from the Phase 2.1 round. Same simulated host, different rounds.",
                        "All rows are simulated runs (an agent following TASK.md), not native Claude Code or Codex runs.",
                        "Length is reply words. It is not a quality measure and says nothing about technical depth."]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", default=DEFAULT_ROWS)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    rows = [json.loads(l) for l in open(a.rows, encoding="utf-8") if l.strip()]
    res = build(rows)
    text = json.dumps(res, indent=1) + "\n"
    if a.out:
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        open(a.out, "w", encoding="utf-8").write(text)
    mm = res["matched_C_D_E"]
    print(f"matched {mm['cases']} cases: C {mm['median_words']['C']}, D {mm['median_words']['D']}, E {mm['median_words']['E']}; "
          f"E shorter than C on {mm['E_vs_C']['b_shorter']}, longer on {mm['E_vs_C']['b_longer']}; "
          f"median paired E-C {mm['E_vs_C']['median_paired_difference_words']} words")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
