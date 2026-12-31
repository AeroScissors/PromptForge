#!/usr/bin/env python3
"""Build the portable Native Test Kit zip (Phase 2.1.1).

  python3 evals/tools/build_native_kit.py OUT.zip

Contents: both candidate skill folders exported from their frozen commits (candidates/D, candidates/E,
with CANDIDATES.json recording each commit and source manifest hash), the verified host packages for both
(dist/<candidate>/<host>/ with distributions.json and SHA256SUMS), and the evaluation code: runners,
grader, development and regression cases, development activation queries, fixtures, the generated
native plan, browser test script and samples, tests and instructions.

Excluded by rule and checked after writing: evals/holdout/ (both sealed holdouts), every earlier result
except the packaging hashes, skill-creator cases, git metadata, caches, and anything that looks like a
credential. The kit never contains personal configuration: nothing outside the repository is read.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
EVALS = os.path.dirname(HERE)
REPO = os.path.dirname(EVALS)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(EVALS, "runners"))
import build_packages as bp  # noqa: E402
import packages  # noqa: E402

KIT = "PromptForge_Phase_2_1_1_Native_Test_Kit"
PLAN = os.path.join(EVALS, "native", "native_plan.json")
INCLUDE_EVALS = ["README.md", "run.py", "native_eval.py", "comparison.py", "pf_eval", "runners", "tools", "native", "cases", "config",
                 "fixtures", "tests", "activation/dev.jsonl", "results/phase2_1/packaging", "results/phase2_1/main/all_rows.jsonl",
                 "results/phase2_1_1"]
NEVER = re.compile(r"(^|/)(holdout|\.git|__pycache__|node_modules)(/|$)|\.pyc$", re.I)
FIXED_TIME = (1980, 1, 1, 0, 0, 0)


def git(*a) -> bytes:
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, check=True).stdout


def copy_evals(dst: str) -> None:
    for rel in INCLUDE_EVALS:
        src = os.path.join(EVALS, rel)
        if not os.path.exists(src):
            continue
        out = os.path.join(dst, "evals", rel)
        if os.path.isdir(src):
            shutil.copytree(src, out, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "holdout"))
        else:
            os.makedirs(os.path.dirname(out), exist_ok=True)
            shutil.copy2(src, out)


def build(out_zip: str) -> dict:
    plan = json.load(open(PLAN, encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.join(tmp, KIT)
        os.makedirs(root)
        cands = {}
        for name, c in plan["candidates"].items():
            dest = os.path.join(root, "candidates", name)
            os.makedirs(dest)
            sd = bp.export(c["commit"], dest)
            cands[name] = {"commit": c["commit"], "label": c["label"],
                           "source_manifest_sha256": packages.manifest_hash(packages.tree_manifest(sd)),
                           "files": sorted(packages.tree_manifest(sd))}
        bp.export(plan["candidates"]["E"]["commit"], root)  # technical-prompt/ = frozen E, for the builder's own tests
        with open(os.path.join(root, "candidates", "CANDIDATES.json"), "w") as fh:
            json.dump(cands, fh, indent=1)
            fh.write("\n")
        dists, sums = {}, []
        for key, want in sorted(plan["packages"].items()):
            cand, host = key.split("|")
            rec = packages.build_distribution(plan["candidates"][cand]["commit"], host, os.path.join(root, "dist", cand, host), cand)
            if rec["sha256"] != want["sha256"]:
                raise SystemExit(f"{key}: built {rec['sha256']} but the plan records {want['sha256']}")
            rec["path"] = f"dist/{cand}/{host}/{rec['file']}"
            dists[key] = rec
            sums.append(f"{rec['sha256']}  dist/{cand}/{host}/{rec['file']}")
        with open(os.path.join(root, "dist", "distributions.json"), "w") as fh:
            json.dump(dists, fh, indent=1, sort_keys=True)
            fh.write("\n")
        open(os.path.join(root, "dist", "SHA256SUMS"), "w").write("\n".join(sums) + "\n")
        copy_evals(root)
        for name in ("REVIEW.md", "Check-empty-previews.html"):
            shutil.move(os.path.join(root, "evals", "native", name), os.path.join(root, name))
        with open(os.path.join(root, "README.md"), "w", encoding="utf-8") as fh:
            fh.write(open(os.path.join(EVALS, "native", "KIT_README.md"), encoding="utf-8").read())
            fh.write("\n---\n\n# Repository README (copied unchanged from the branch)\n\n")
            fh.write(open(os.path.join(REPO, "README.md"), encoding="utf-8").read())
        files = []
        for base, dirs, names in os.walk(root):
            dirs.sort()
            for n in sorted(names):
                p = os.path.join(base, n)
                files.append(os.path.relpath(p, root).replace(os.sep, "/"))
        problems = [f for f in files if NEVER.search(f)]
        for f in files:
            if f.endswith((".py", ".md", ".json", ".jsonl", ".js", ".mjs", ".html", ".txt", ".yaml", ".csv", ".sql")):
                text = open(os.path.join(root, f), encoding="utf-8", errors="replace").read()
                if bp.SECRET_RE.search(text):
                    problems.append(f"possible secret in {f}")
        if problems:
            raise SystemExit("kit refused: " + "; ".join(problems[:10]))
        manifest = {f: hashlib.sha256(open(os.path.join(root, f), "rb").read()).hexdigest() for f in files}
        with open(os.path.join(root, "KIT_MANIFEST.json"), "w") as fh:
            json.dump({"built_from_branch_commit": git("rev-parse", "HEAD").decode().strip(), "files": manifest}, fh, indent=1)
            fh.write("\n")
        files.append("KIT_MANIFEST.json")
        with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for f in sorted(files):
                zi = zipfile.ZipInfo(f"{KIT}/{f}", FIXED_TIME)
                zi.external_attr = 0o100644 << 16
                zi.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(zi, open(os.path.join(root, f), "rb").read())
    return {"zip": out_zip, "files": len(files), "sha256": hashlib.sha256(open(out_zip, "rb").read()).hexdigest()}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print(json.dumps(build(sys.argv[1]), indent=1))
