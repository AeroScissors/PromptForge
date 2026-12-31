"""Shared machinery for the native Claude Code and Codex runners.

Nothing here is executed during Phase 2.1: the runners were tested with mock executables only
(evals/tests/test_runners.py). Design rules:

  * Every path is absolute, so nothing breaks when a command runs from the run's project folder.
  * A preflight records the executable, its version and which flags its --help output lists, and stops
    before any run if a required flag is missing or a personal copy of the skill is installed where
    the host would load it for every condition.
  * The skill is installed by the harness (harness.install_skill) and the protected baseline is
    re-taken afterwards, so the install never counts as an edit and any later change to it does.
  * Each run writes out/status.json. Only status "ok" with a non-empty reply counts as finished;
    every other status is reported, and the grader marks the run incomplete.
  * Successful evidence is never overwritten. A failed run's files move to out/attempts/<n>/ before a retry.
  * --max-budget-usd is a PER-RUN cap passed to the host. --max-total-usd and --max-runs cap the whole
    batch, and the batch stops on authentication failure, rate limiting, budget exhaustion or
    --max-consecutive-failures failures in a row.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from pf_eval import core, harness  # noqa: E402

STOP_STATUSES = {"auth_failed", "rate_limited", "budget_exhausted", "missing_executable", "interrupted"}
AUTH_RE = re.compile(r"(not (logged|signed) in|please (log|sign) in|unauthori[sz]ed|invalid api key|authentication (failed|error)|401\b|/login)", re.I)
RATE_RE = re.compile(r"(rate.?limit|too many requests|429\b|usage limit|overloaded)", re.I)
BUDGET_RE = re.compile(r"(max.?budget|budget (exceeded|exhausted)|spending limit|insufficient (credit|quota)|quota exceeded)", re.I)


def now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def which(exe: str) -> str | None:
    return shutil.which(exe)


def preflight(exe: str, help_args: list[list[str]], required: dict[str, str], optional: dict[str, str],
              global_skill_dirs: list[str]) -> dict:
    """Capability detection. required/optional map a feature name to the flag text looked for in --help."""
    rep = {"executable": exe, "path": which(exe), "checked_at": now(), "platform": platform.platform(),
           "python": sys.version.split()[0], "version": None, "flags": {}, "problems": [], "warnings": []}
    if not rep["path"]:
        rep["problems"].append(f"{exe} not found on PATH")
        return rep
    try:
        v = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=30)
        rep["version"] = (v.stdout or v.stderr).strip().splitlines()[0] if (v.stdout or v.stderr).strip() else None
    except (OSError, subprocess.TimeoutExpired) as e:
        rep["problems"].append(f"{exe} --version failed: {e}")
    help_text = ""
    for args in help_args:
        try:
            h = subprocess.run([exe] + args, capture_output=True, text=True, timeout=30)
            help_text += h.stdout + h.stderr
        except (OSError, subprocess.TimeoutExpired) as e:
            rep["warnings"].append(f"{' '.join([exe] + args)} failed: {e}")
    for name, flag in list(required.items()) + list(optional.items()):
        rep["flags"][name] = flag in help_text
    for name, flag in required.items():
        if not rep["flags"][name]:
            rep["problems"].append(f"required flag {flag} ({name}) not listed by --help on this version")
    for name, flag in optional.items():
        if not rep["flags"][name]:
            rep["warnings"].append(f"optional flag {flag} ({name}) not listed; the runner leaves it out")
    for d in global_skill_dirs:
        d = os.path.expanduser(d)
        if os.path.isdir(os.path.join(d, "technical-prompt")):
            rep["problems"].append(f"a personal copy of the skill is installed at {d}/technical-prompt; it would load in every "
                                   f"condition, including no-skill. Move it away for the batch.")
    return rep


def classify(returncode: int | None, stdout: str, stderr: str, reply: str, parsed_ok: bool, timed_out: bool,
             interrupted: bool, error_subtype: str | None = None) -> str:
    text = (stdout or "")[-4000:] + "\n" + (stderr or "")[-4000:]
    if interrupted:
        return "interrupted"
    if timed_out:
        return "timeout"
    if error_subtype and "budget" in error_subtype:
        return "budget_exhausted"
    if returncode not in (0, None) or error_subtype:
        if AUTH_RE.search(text):
            return "auth_failed"
        if RATE_RE.search(text):
            return "rate_limited"
        if BUDGET_RE.search(text):
            return "budget_exhausted"
        return "exit_nonzero" if returncode not in (0, None) else "host_error"
    if not parsed_ok:
        return "malformed_output"
    if not (reply or "").strip():
        return "empty_response"
    return "ok"


def archive_attempt(out_dir: str) -> str | None:
    """Move a failed attempt's files aside so a retry never mixes with, or overwrites, old evidence."""
    names = [n for n in os.listdir(out_dir) if n != "attempts"] if os.path.isdir(out_dir) else []
    if not names:
        return None
    n = 1
    while os.path.exists(os.path.join(out_dir, "attempts", str(n))):
        n += 1
    dst = os.path.join(out_dir, "attempts", str(n))
    os.makedirs(dst)
    for name in names:
        shutil.move(os.path.join(out_dir, name), os.path.join(dst, name))
    return dst


def run_status(out_dir: str) -> dict | None:
    p = os.path.join(out_dir, "status.json")
    if not os.path.exists(p):
        return None
    try:
        return harness.load_json(p)
    except (ValueError, OSError):
        return {"status": "malformed_status"}


class Interrupt:
    def __init__(self):
        self.hit = False
        self._old = None

    def __enter__(self):
        self._old = signal.signal(signal.SIGINT, self._handler)
        return self

    def _handler(self, *_):
        self.hit = True

    def __exit__(self, *_):
        signal.signal(signal.SIGINT, self._old)


def execute(cmd: list[str], cwd: str, env: dict, timeout: int, stdout_path: str, stderr_path: str):
    """Run one host process. Returns (returncode, stdout, stderr, timed_out, seconds)."""
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
        rc, out, err, to = p.returncode, p.stdout, p.stderr, False
    except subprocess.TimeoutExpired as e:
        rc, out, err, to = None, (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), \
            (e.stderr or b"").decode("utf-8", "replace") if isinstance(e.stderr, bytes) else (e.stderr or ""), True
    except FileNotFoundError as e:
        rc, out, err, to = 127, "", str(e), False
    open(stdout_path, "w", encoding="utf-8").write(out or "")
    open(stderr_path, "w", encoding="utf-8").write(err or "")
    return rc, out or "", err or "", to, round(time.time() - t0, 2)


def batch(work: str, label: str, host: str, build_cmd, parse_output, pre: dict, *, execute_runs: bool,
          max_runs: int | None, max_total_usd: float | None, max_consecutive_failures: int, timeout: int,
          retry_failed: bool, only: list[str] | None = None) -> dict:
    """Prepare (install + baseline) every run of a label, then execute them if asked.

    build_cmd(run, meta, cond, case) -> (cmd list, env additions)
    parse_output(run_dir, stdout) -> (reply text, parsed_ok, cost_usd or None, error_subtype or None, extra dict)
    """
    work = os.path.abspath(work)
    cases = harness.load_cases(_case_files())
    lock = harness.load_json(os.path.join(work, "keys", "lock.json"))
    manifest = harness.load_json(os.path.join(work, "keys", f"manifest_{label}.json"))
    report = {"host_requested": host, "label": label, "started": now(), "preflight": pre, "runs": [], "stopped": None,
              "total_cost_usd": 0.0, "executed": 0, "skipped_ok": 0}
    harness.write_json(os.path.join(work, f"native_{host}_{label}_preflight.json"), pre)
    if pre["problems"] and execute_runs:
        report["stopped"] = "preflight: " + "; ".join(pre["problems"])
        harness.write_json(os.path.join(work, f"native_{host}_{label}_report.json"), report)
        return report
    consecutive = 0
    with Interrupt() as intr:
        for m in manifest:
            rid = m["run_id"]
            if only and rid not in only:
                continue
            meta = harness.load_json(os.path.join(work, "keys", rid + ".json"))
            cond = lock["conditions"][meta["condition"]]
            case = cases[meta["case"]]
            run_dir = os.path.join(work, "runs", rid)
            out_dir = os.path.join(run_dir, "out")
            if not meta.get("setup"):
                harness.install_skill(work, rid, cond.get("skill"), host)
                meta = harness.load_json(os.path.join(work, "keys", rid + ".json"))
            st = run_status(out_dir)
            if st and st.get("status") == "ok":
                report["skipped_ok"] += 1
                report["runs"].append({"run_id": rid, "status": "ok", "skipped": True})
                continue
            if st and not retry_failed:
                report["runs"].append({"run_id": rid, "status": st.get("status"), "skipped": True, "note": "failed earlier; use --retry-failed"})
                continue
            if not execute_runs:
                continue
            if max_runs is not None and report["executed"] >= max_runs:
                report["stopped"] = f"--max-runs {max_runs} reached"
                break
            if max_total_usd is not None and report["total_cost_usd"] >= max_total_usd:
                report["stopped"] = f"--max-total-usd {max_total_usd} reached"
                break
            if st:
                archive_attempt(out_dir)
            os.makedirs(out_dir, exist_ok=True)
            cmd, extra_env = build_cmd(run_dir, meta, cond, case)
            env = dict(os.environ)
            env.update(extra_env)
            started = now()
            rc, so, se, to, secs = execute(cmd, os.path.join(run_dir, "project"), env, timeout,
                                           os.path.join(out_dir, "host_stdout.txt"), os.path.join(out_dir, "host_stderr.txt"))
            reply, parsed, cost, sub, extra = parse_output(run_dir, so)
            status = classify(rc, so, se, reply, parsed, to, intr.hit, sub)
            if status == "ok":
                with open(os.path.join(out_dir, "reply.md"), "w", encoding="utf-8") as fh:
                    fh.write(reply)
            rec = {"run_id": rid, "status": status, "returncode": rc, "seconds": secs, "started": started, "finished": now(),
                   "cost_usd": cost, "host_requested": host, "host_actual": {"path": pre.get("path"), "version": pre.get("version"),
                                                                              "platform": pre.get("platform")},
                   "command": [c if len(c) < 200 else c[:200] + "…" for c in cmd], **extra}
            harness.write_json(os.path.join(out_dir, "status.json"), rec)
            report["runs"].append(rec)
            report["executed"] += 1
            report["total_cost_usd"] = round(report["total_cost_usd"] + (cost or 0.0), 6)
            consecutive = 0 if status == "ok" else consecutive + 1
            if status in STOP_STATUSES:
                report["stopped"] = f"stopped after {status} on {rid}"
                break
            if consecutive >= max_consecutive_failures:
                report["stopped"] = f"{consecutive} failures in a row"
                break
    report["finished"] = now()
    counts: dict[str, int] = {}
    for r in report["runs"]:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    report["status_counts"] = counts
    report["all_ok"] = bool(report["runs"]) and all(r["status"] == "ok" for r in report["runs"]) and not report["stopped"]
    harness.write_json(os.path.join(work, f"native_{host}_{label}_report.json"), report)
    return report


def _case_files() -> list[str]:
    import glob
    return sorted(glob.glob(os.path.join(harness.EVALS, "cases", "*.jsonl")))


def message_for(case: dict, cond_has_skill: bool, invoke_prefix: str = "/") -> str:
    """The text sent as the user's message. Earlier turns travel as a quoted transcript, because neither
    host's non-interactive mode can inject assistant turns; the report marks such runs multi_turn_mode=quoted."""
    turns = case["turns"]
    final = turns[-1]["text"]
    if cond_has_skill:
        final = re.sub(r"^\s*[/@$]technical-prompt\b", invoke_prefix + "technical-prompt", final)
    else:
        final = harness.strip_command(final)
    parts = []
    if case.get("compacted_summary"):
        parts.append("(Summary of our earlier conversation: " + case["compacted_summary"] + ")")
    for t in turns[:-1]:
        body = t["text"] if cond_has_skill else harness.strip_command(t["text"])
        parts.append(("Me earlier: " if t["role"] == "user" else "You earlier: ") + body)
    return ("\n\n".join(parts) + "\n\n" + final) if parts else final


def common_args(ap):
    ap.add_argument("--work", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--execute", action="store_true", help="actually start the host (uses your allowance)")
    ap.add_argument("--max-runs", type=int, default=None, help="total runs this batch may start")
    ap.add_argument("--max-total-usd", type=float, default=None, help="stop once reported spend reaches this (batch total)")
    ap.add_argument("--max-consecutive-failures", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=900, help="seconds per run")
    ap.add_argument("--retry-failed", action="store_true", help="re-run failed runs (their files move to out/attempts/)")
    ap.add_argument("--only", nargs="*", help="run ids to include")
    ap.add_argument("--mode", choices=("behaviour", "locked"), default="behaviour",
                    help="behaviour: the model may edit the disposable project copy, so the grader can see an unwanted "
                         "edit; locked: edits are refused by the host for read-only cases (measures nothing about restraint)")
