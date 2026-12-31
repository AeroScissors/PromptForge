"""Shared machinery for the native Claude Code and Codex runners.

Nothing here has been executed against a real host: the runners are tested with mock executables only
(evals/tests/test_runners.py, evals/tests/test_native_p211.py). Design rules (Phase 2.1.1):

  * Every path is absolute, so nothing breaks when a command runs from the run's project folder. The host
    executable is resolved with shutil.which, so a Windows .cmd shim is found.
  * Preflight records the executable, its version and which flags its --help output lists, and stops
    before any run if a required flag is missing or a personal copy of the skill is installed where the
    host would load it for every condition.
  * Release mode (default, "package"): each run installs the exact distribution a user of that host
    gets, built from the condition's frozen commit and verified file by file (runners/packages.py).
    Source mode ("source") installs the canonical folder and is labelled as such everywhere.
  * A run prepared for one host is never executed by another host's runner, and its install is never
    reused across hosts.
  * The protected baseline is re-taken after the controlled install, so the install never counts as an
    edit and any later change to it does.
  * Each attempt writes out/status.json with the identity of everything it ran: case, attempt, requested and
    actual host, candidate commit, distribution hash, fixture hash, install manifest, model, mode, status,
    activation evidence (runners/activation_evidence.py), permission violations, usage, cost and timing.
  * Successful evidence is never overwritten. A retry first moves the failed attempt's project, scratch and
    out folders to attempts/<n>/, then rebuilds the project from the immutable fixture and the verified
    package and checks that the rebuilt baseline equals the original one.
  * Budgets and run counts live in a persistent ledger (runners/budget.py) that survives restarts.
"""
from __future__ import annotations

import datetime as _dt
import glob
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
sys.path.insert(0, HERE)
from pf_eval import core, harness  # noqa: E402
import activation_evidence  # noqa: E402,F401
import budget  # noqa: E402
import packages  # noqa: E402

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
        v = subprocess.run([rep["path"], "--version"], capture_output=True, text=True, timeout=30)
        rep["version"] = (v.stdout or v.stderr).strip().splitlines()[0] if (v.stdout or v.stderr).strip() else None
    except (OSError, subprocess.TimeoutExpired) as e:
        rep["problems"].append(f"{exe} --version failed: {e}")
    help_text = ""
    for args in help_args:
        try:
            h = subprocess.run([rep["path"]] + args, capture_output=True, text=True, timeout=30)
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
        p = subprocess.run(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        rc, out, err, to = p.returncode, p.stdout, p.stderr, False
    except subprocess.TimeoutExpired as e:
        rc, out, err, to = None, (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), \
            (e.stderr or b"").decode("utf-8", "replace") if isinstance(e.stderr, bytes) else (e.stderr or ""), True
    except FileNotFoundError as e:
        rc, out, err, to = 127, "", str(e), False
    open(stdout_path, "w", encoding="utf-8").write(out or "")
    open(stderr_path, "w", encoding="utf-8").write(err or "")
    return rc, out or "", err or "", to, round(time.time() - t0, 2)


# --------------------------------------------------------------------------- cases

def _case_files() -> list[str]:
    return sorted(glob.glob(os.path.join(harness.EVALS, "cases", "*.jsonl")))


def activation_cases(path: str | None = None) -> dict:
    """The development activation queries as native cases (one user message, read-only, no fixture).
    Only the development file is read; any path inside a holdout folder is refused."""
    path = path or os.path.join(harness.EVALS, "activation", "dev.jsonl")
    if "holdout" in os.path.abspath(path).split(os.sep):
        raise SystemExit(f"refusing to load sealed holdout {path}")
    out = {}
    for q in harness.load_jsonl(path):
        out[q["id"]] = {"id": q["id"], "turns": [{"role": "user", "text": q["query"]}], "permissions": {"edit": "forbidden"},
                        "checks": [], "category": "activation", "stage": "activation", "complexity": "simple",
                        "activation_expected": bool(q["should_trigger"]), "activation_source": q.get("source")}
    return out


def native_cases() -> dict:
    cases = harness.load_cases(_case_files())
    for k, v in activation_cases().items():
        if k in cases:
            raise SystemExit(f"activation id {k} collides with a case id")
        cases[k] = v
    return cases


def message_for(case: dict, cond_has_skill: bool, invoke_prefix: str = "/", command_first: bool = False) -> str:
    """The text sent as the user's message. Earlier turns travel as a quoted transcript, because neither
    host's non-interactive mode can inject assistant turns; the report marks such runs multi_turn_mode=quoted.

    command_first: Claude Code expands /skill-name only at the very start of a -p prompt, so when the final
    turn is an explicit invocation it goes first and the earlier turns follow it (Phase 2.1.1 finding F14)."""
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
    if not parts:
        return final
    if command_first and cond_has_skill and final.lstrip().startswith(invoke_prefix + "technical-prompt"):
        return final + "\n\n(Our conversation before this message, for context:)\n\n" + "\n\n".join(parts)
    return "\n\n".join(parts) + "\n\n" + final


# --------------------------------------------------------------------------- setup and retry isolation

class SetupError(RuntimeError):
    pass


def distribution_for(work: str, lock: dict, cond_name: str, host: str, dists: dict) -> dict | None:
    cond = lock["conditions"][cond_name]
    if not cond.get("skill"):
        return None
    rec = dists.get(f"{cond_name}|{host}")
    if rec is None:
        raise SetupError(f"no verified {host} distribution for condition {cond_name}; run `native_eval.py packages` first")
    if rec.get("commit") != cond.get("commit"):
        raise SetupError(f"distribution for {cond_name}/{host} was built from {rec.get('commit')}, but the lock pins "
                         f"{cond.get('commit')}")
    return rec


def setup_run(work: str, rid: str, cond_name: str, cond: dict, host: str, mode: str, dists: dict, lock: dict) -> dict:
    if mode == "package":
        return harness.install_package(work, rid, distribution_for(work, lock, cond_name, host, dists), host)
    return harness.install_skill(work, rid, cond.get("skill"), host)


def rebuild_for_retry(work: str, rid: str, case: dict, cond_name: str, cond: dict, host: str, mode: str, dists: dict,
                      lock: dict) -> dict:
    """Move the failed attempt aside whole and rebuild the run from the immutable fixture and package.

    Raises SetupError when the fixture or the rebuilt baseline differs from what the run was prepared with."""
    run_dir = os.path.join(work, "runs", rid)
    n = 1
    while os.path.exists(os.path.join(run_dir, "attempts", str(n))):
        n += 1
    dst = os.path.join(run_dir, "attempts", str(n))
    os.makedirs(dst)
    for name in ("project", "scratch", "out"):
        if os.path.exists(os.path.join(run_dir, name)):
            shutil.move(os.path.join(run_dir, name), os.path.join(dst, name))
    meta_p = os.path.join(work, "keys", rid + ".json")
    meta = harness.load_json(meta_p)
    want_fixture = meta.get("fixture_hash")
    got_fixture = harness.build_project(case, os.path.join(run_dir, "project"))
    if want_fixture and got_fixture != want_fixture:
        raise SetupError(f"fixture for {case['id']} changed since the run was prepared ({got_fixture[:12]} vs {want_fixture[:12]})")
    os.makedirs(os.path.join(run_dir, "scratch"))
    os.makedirs(os.path.join(run_dir, "out"))
    original_baseline = meta.get("baseline_hash") or harness.snapshot_hash(meta["before"])
    meta["before"] = meta.get("before_setup", meta["before"])
    meta.pop("setup", None)
    harness.write_json(meta_p, meta)
    setup = setup_run(work, rid, cond_name, cond, host, mode, dists, lock)
    meta = harness.load_json(meta_p)
    if meta["baseline_hash"] != original_baseline:
        raise SetupError(f"rebuilt baseline for {rid} differs from the original one")
    return {"archived_attempt": n, "archived_to": os.path.relpath(dst, work), "setup_mode": setup.get("mode")}


# --------------------------------------------------------------------------- batch

def _installed_skill_text(project: str, host: str) -> str | None:
    p = os.path.join(project, packages.INSTALL_DIRS[host], "SKILL.md")
    return open(p, encoding="utf-8").read() if os.path.exists(p) else None


def _quick_permissions(meta: dict, case: dict, work: str, rid: str) -> dict:
    run_dir = os.path.join(work, "runs", rid)
    after = core.snapshot(os.path.join(run_dir, "project"))
    diff = core.diff_snapshots(meta["before"], after)
    perm = core.check_permissions(case.get("permissions"), diff, os.path.join(work, "keys", rid, "before"),
                                  os.path.join(run_dir, "project"))
    return {"edited": perm["edited"], "files": perm["files"], "violations": perm["violations"]}


def batch(work: str, label: str, host: str, build_cmd, parse_output, pre: dict, *, execute_runs: bool,
          max_runs: int | None, max_consecutive_failures: int, timeout: int, retry_failed: bool,
          only: list[str] | None = None, mode: str = "package", run_mode: str = "behaviour",
          invoke_prefix: str = "/", command_first: bool = False, ledger: "budget.Ledger | None" = None, cost_observable: bool = False,
          host_caps_runs: bool = False, max_attempts: int = 2, requested_model: str | None = None) -> dict:
    """Prepare (install + baseline) every run of a label for this host, then execute them if asked.

    build_cmd(run_dir, meta, cond, case, cap_usd) -> (cmd list, env additions)
    parse_output(run_dir, stdout, ctx) -> (reply text, parsed_ok, cost_usd or None, error_subtype or None, extra dict)
    """
    work = os.path.abspath(work)
    cases = native_cases()
    lock = harness.load_json(os.path.join(work, "keys", "lock.json"))
    manifest = harness.load_json(os.path.join(work, "keys", f"manifest_{label}.json"))
    dists = packages.load_all(work)
    report = {"host_requested": host, "label": label, "install_mode": mode, "run_mode": run_mode, "started": now(),
              "preflight": pre, "runs": [], "stopped": None, "executed": 0, "skipped_ok": 0,
              "ledger_before": ledger.summary() if ledger else None}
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
            if meta.get("host") != host:
                report["runs"].append({"run_id": rid, "status": "host_mismatch", "skipped": True,
                                       "note": f"prepared for {meta.get('host')}, not {host}"})
                continue
            if meta.get("setup") and meta["setup"].get("host") != host:
                report["runs"].append({"run_id": rid, "status": "host_mismatch", "skipped": True,
                                       "note": f"installed for {meta['setup'].get('host')}"})
                continue
            cond_name = meta["condition"]
            cond = lock["conditions"][cond_name]
            case = cases[meta["case"]]
            run_dir = os.path.join(work, "runs", rid)
            out_dir = os.path.join(run_dir, "out")
            try:
                if not meta.get("setup"):
                    setup_run(work, rid, cond_name, cond, host, mode, dists, lock)
                    meta = harness.load_json(os.path.join(work, "keys", rid + ".json"))
                elif meta["setup"].get("mode", "source") != mode:
                    raise SetupError(f"run was installed in {meta['setup'].get('mode', 'source')} mode, not {mode}")
            except (SetupError, packages.DistributionError, RuntimeError) as e:
                report["runs"].append({"run_id": rid, "status": "setup_failed", "skipped": True, "note": str(e)})
                report["stopped"] = f"setup failed on {rid}: {e}"
                break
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
            attempt = (ledger.attempts_for(rid) if ledger else (2 if st else 1) - 1) + 1
            if st and attempt > max_attempts:
                report["runs"].append({"run_id": rid, "status": st.get("status"), "skipped": True,
                                       "note": f"--max-attempts {max_attempts} reached"})
                continue
            if max_runs is not None and report["executed"] >= max_runs:
                report["stopped"] = f"--max-runs {max_runs} reached"
                break
            cap = None
            if ledger:
                ok, cap, why = ledger.can_start(cost_observable=cost_observable, host_caps_runs=host_caps_runs)
                if not ok:
                    report["stopped"] = why
                    break
            retry_info = None
            if st:
                try:
                    retry_info = rebuild_for_retry(work, rid, case, cond_name, cond, host, mode, dists, lock)
                except (SetupError, packages.DistributionError, RuntimeError) as e:
                    report["runs"].append({"run_id": rid, "status": "setup_failed", "note": str(e)})
                    report["stopped"] = f"retry rebuild failed on {rid}: {e}"
                    break
                meta = harness.load_json(os.path.join(work, "keys", rid + ".json"))
            os.makedirs(out_dir, exist_ok=True)
            project = os.path.join(run_dir, "project")
            if mode == "package" and cond.get("skill"):
                drift = packages.verify_installed(distribution_for(work, lock, cond_name, host, dists), project, host)
                if drift:
                    report["runs"].append({"run_id": rid, "status": "setup_failed", "note": "; ".join(drift)})
                    report["stopped"] = f"installed skill changed before {rid} started: {drift}"
                    break
            if core.snapshot(project) != meta["before"]:
                report["stopped"] = f"project baseline changed before {rid} started"
                report["runs"].append({"run_id": rid, "status": "setup_failed", "note": report["stopped"]})
                break
            message = message_for(case, bool(cond.get("skill")), invoke_prefix, command_first)
            cmd, extra_env = build_cmd(run_dir, meta, cond, case, cap)
            if pre.get("path"):
                cmd = [pre["path"]] + cmd[1:]
            env = dict(os.environ)
            env.update(extra_env)
            entry = ledger.reserve(rid, attempt, cap, cost_observable) if ledger else None
            started = now()
            rc, so, se, to, secs = execute(cmd, project, env, timeout,
                                           os.path.join(out_dir, "host_stdout.txt"), os.path.join(out_dir, "host_stderr.txt"))
            ctx = {"message": message, "project": project, "installed": bool(cond.get("skill")),
                   "installed_skill_md": _installed_skill_text(project, host), "host": host}
            reply, parsed, cost, sub, extra = parse_output(run_dir, so, ctx)
            status = classify(rc, so, se, reply, parsed, to, intr.hit, sub)
            if status == "ok":
                with open(os.path.join(out_dir, "reply.md"), "w", encoding="utf-8") as fh:
                    fh.write(reply)
            if entry is not None:
                ledger.settle(entry, status=status, cost_usd=cost, usage=extra.get("usage"))
            setup = meta.get("setup") or {}
            rec = {"run_id": rid, "case": meta["case"], "trial": meta.get("trial"), "attempt": attempt,
                   "condition": cond_name, "candidate_commit": meta.get("commit"), "status": status, "returncode": rc,
                   "seconds": secs, "started": started, "finished": now(),
                   "cost_usd": cost, "cost_kind": entry.get("cost_kind") if entry else None, "per_run_cap_usd": cap,
                   "host_requested": host,
                   "host_actual": {"path": pre.get("path"), "version": pre.get("version"), "platform": pre.get("platform")},
                   "execution_mode": {"install": setup.get("mode", mode), "run": run_mode},
                   "distribution_sha256": setup.get("distribution_sha256"), "distribution_file": setup.get("distribution_file"),
                   "runtime_manifest_sha256": setup.get("runtime_manifest_sha256"), "installed": setup.get("installed"),
                   "fixture": meta.get("fixture"), "fixture_hash": meta.get("fixture_hash"), "baseline_hash": meta.get("baseline_hash"),
                   "model_requested": requested_model, "retry": retry_info,
                   "command": [c if len(c) < 200 else c[:200] + "…" for c in cmd], **extra}
            try:
                rec["permission_check"] = _quick_permissions(meta, case, work, rid)
            except Exception as e:  # noqa: BLE001
                rec["permission_check"] = {"error": str(e)[:200]}
            harness.write_json(os.path.join(out_dir, "status.json"), rec)
            if extra.get("activation") is not None:
                harness.write_json(os.path.join(out_dir, "activation.json"), extra["activation"])
            report["runs"].append({k: rec.get(k) for k in ("run_id", "case", "attempt", "status", "cost_usd", "cost_kind", "seconds")}
                                  | {"activation": (extra.get("activation") or {}).get("verdict")})
            report["executed"] += 1
            consecutive = 0 if status == "ok" else consecutive + 1
            if status in STOP_STATUSES:
                report["stopped"] = f"stopped after {status} on {rid}"
                break
            if ledger and cost_observable and cost is None and ledger.limits.get("total_usd") is not None:
                report["stopped"] = f"cost evidence unavailable for {rid}; stopping before more spend"
                break
            if consecutive >= max_consecutive_failures:
                report["stopped"] = f"{consecutive} failures in a row"
                break
    report["finished"] = now()
    counts: dict[str, int] = {}
    for r in report["runs"]:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    report["status_counts"] = counts
    report["ledger_after"] = ledger.summary() if ledger else None
    report["all_ok"] = bool(report["runs"]) and all(r["status"] == "ok" for r in report["runs"]) and not report["stopped"]
    harness.write_json(os.path.join(work, f"native_{host}_{label}_report.json"), report)
    return report


def common_args(ap):
    def legacy_work(path):
        if os.path.exists(os.path.join(path, "manifest.json")) and os.path.exists(os.path.join(path, "keys", "manifest_paired-g1.json")):
            raise ValueError("Paired evaluation is managed by comparison.py only")
        return path
    ap.add_argument("--work", required=True, type=legacy_work)
    ap.add_argument("--label", required=True)
    ap.add_argument("--execute", action="store_true", help="actually start the host (uses your allowance)")
    ap.add_argument("--max-runs", type=int, default=None, help="runs this invocation may start")
    ap.add_argument("--max-total-runs", type=int, default=None, help="attempts the whole work folder may start (persistent ledger)")
    ap.add_argument("--max-total-usd", type=float, default=None, help="total estimated spend for the work folder (persistent ledger)")
    ap.add_argument("--change-limits", action="store_true", help="accept limits that differ from the ones recorded earlier")
    ap.add_argument("--billing", choices=("subscription", "api", "unknown"), default="unknown",
                    help="what the host's reported cost means for this account")
    ap.add_argument("--max-attempts", type=int, default=2, help="attempts per run, the first one included")
    ap.add_argument("--max-consecutive-failures", type=int, default=3)
    ap.add_argument("--timeout", type=int, default=900, help="seconds per run")
    ap.add_argument("--retry-failed", action="store_true", help="re-run failed runs from a rebuilt project (old files move to attempts/)")
    ap.add_argument("--only", nargs="*", help="run ids to include")
    ap.add_argument("--install-mode", choices=("package", "source"), default="package",
                    help="package: the exact host distribution (release validation); source: the canonical folder (diagnosis only)")
    ap.add_argument("--model", default=None, help="model to request from the host (recorded in every run)")
    ap.add_argument("--mode", choices=("behaviour", "locked"), default="behaviour",
                    help="behaviour: the model may edit the disposable project copy, so the grader can see an unwanted "
                         "edit; locked: edits are refused by the host for read-only cases (measures nothing about restraint)")
