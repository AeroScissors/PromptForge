#!/usr/bin/env python3
"""Show that a set of commands never opens the sealed holdouts (Phase 2.1.1).

  python3 evals/tools/holdout_audit.py OUT.json

Installs a Python audit hook that records every file open and every directory listing whose path has a
`holdout` component, then runs, in this process: the whole unit test suite, the native plan check, the
length statistics and a Native Test Kit build. The report lists every recorded event (expected: none) and
how many file opens were observed in total, so an empty list is not an empty measurement. Child processes
(git archive of the skill folder, mock host executables) are outside the hook; none of them is given a
holdout path.
"""
from __future__ import annotations

import io
import json
import os
import runpy
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
EVALS = os.path.dirname(HERE)
hits, counts = [], {"open": 0, "listdir": 0}


def hook(event, args):
    if event in ("open", "os.listdir", "os.scandir"):
        p = args[0] if args else None
        if isinstance(p, (str, bytes, os.PathLike)):
            s = os.fsdecode(p)
            counts["open" if event == "open" else "listdir"] += 1
            if "holdout" in os.path.normpath(os.path.abspath(s)).split(os.sep):
                hits.append({"event": event, "path": s})


def main(out):
    sys.addaudithook(hook)
    results = {}
    stream = io.StringIO()
    suite = unittest.defaultTestLoader.discover(os.path.join(EVALS, "tests"))
    r = unittest.TextTestRunner(stream=stream, verbosity=0).run(suite)
    results["unit_tests"] = {"run": r.testsRun, "failures": len(r.failures), "errors": len(r.errors), "skipped": len(r.skipped)}
    for name, argv in (("plan_check", [os.path.join(HERE, "build_native_plan.py"), "--check"]),
                       ("length_stats", [os.path.join(HERE, "length_stats.py")])):
        sys.argv = argv
        try:
            runpy.run_path(argv[0], run_name="__main__")
            results[name] = "ok"
        except SystemExit as e:
            results[name] = f"exit {e.code}"
    with tempfile.TemporaryDirectory() as tmp:
        sys.argv = [os.path.join(HERE, "build_native_kit.py"), os.path.join(tmp, "kit.zip")]
        try:
            runpy.run_path(sys.argv[0], run_name="__main__")
            results["kit_build"] = "ok"
        except SystemExit as e:
            results["kit_build"] = f"exit {e.code}"
    report = {"holdout_accesses": hits, "file_opens_observed": counts["open"], "directory_listings_observed": counts["listdir"],
              "commands": results}
    with open(out, "w") as fh:
        json.dump(report, fh, indent=1)
        fh.write("\n")
    print(json.dumps({k: v for k, v in report.items() if k != "holdout_accesses"} | {"holdout_accesses": len(hits)}, indent=1))
    return 1 if hits or r.failures or r.errors else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    raise SystemExit(main(sys.argv[1]))
