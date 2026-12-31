"""Phase 2F consolidated comparison. One immutable ordered manifest, one cumulative ledger."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "tools"), str(HERE / "runners")]
import app_server
import budget
import native
import packages
from pf_eval import core, harness
from review_gate import REL, classify, digest, help_contract, inputs, pilot_gate, require

PINS = {"G": "222ca171c01f9e77bd065ce269f1dfed262ca8335a84e2a079df74d0e16428ee",
        "E-meta": "72196fb0663781dad3a6463c027d308fe8e20bd6dcd4c486cce4aefe03553022"}
LABEL = "paired-g1"
G2_PIN = "12947e0fc363da2bef9ec6ab352a89da6db096ff6670986916e341a692f8bb19"


def paired_g2():
    # The first G attempt is retained. Only the nine non-Help pairs remain balanced.
    return [schedule()[0]] + [dict(x, condition="G2" if x["condition"] == "G" else "E-meta")
                              for i, x in enumerate(schedule()) if i != 1]


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode())


def schedule():
    rows = []
    for i, case in enumerate(read(HERE / "native/native_plan.json")["smoke_suite"]):
        for c in (list(PINS) if i % 2 == 0 else list(reversed(PINS))):
            rows.append(dict(case=case["id"], condition=c, host="codex", trial=1))
    return rows


def prepare(w, dist, previous=None):
    if previous is None:
        w.mkdir()
    else:
        require(len(read(w / "ledger/codex.json")["entries"]) == 1, "one prior attempt required")
        require(not (w / "manifest-g2.json").exists(), "already revised")
    plan = paired_g2()[1:] if previous else schedule()
    label = "paired-g2" if previous else LABEL
    records = read(dist / "conditions.json")
    cases = native.native_cases()
    lock = {"conditions": {}}
    for c, pin in (dict(PINS, G2=G2_PIN) if previous else PINS).items():
        r = records[c]
        t = r["targets"]["codex"]
        require(t["sha256"] == pin, "pin")
        lock["conditions"][c] = dict(skill=str(dist / "sources" / c / "technical-prompt"),
                                     commit=r["source_hash"], label=c)
    if previous:
        write(w / "keys/lock-g1.json", read(w / "keys/lock.json"))
    write(w / "keys/lock.json", lock)
    manifest = harness.prepare(str(w), cases, plan, seed=17, label=label)
    rows = []
    for ref in manifest:
        rid = ref["run_id"]
        run = w / "runs" / rid
        meta = read(w / "keys" / (rid + ".json"))
        c = meta["condition"]
        pkg = records[c]["targets"]["codex"]
        path = dist / c / pkg["file"]
        record = dict(host="codex", target="codex", file=path.name, path=str(path), sha256=G2_PIN if c == "G2" else PINS[c],
                      runtime_manifest=pkg["files"], runtime_manifest_sha256=packages.manifest_hash(pkg["files"]),
                      candidate=c, commit=meta["commit"])
        harness.install_package(str(w), rid, record, "codex")
        subprocess.run(["git", "init", "-q"], check=True, cwd=run / "project")
        # The legacy simulated-task file names the skill. Never send it or leave it beside a natural prompt.
        (run / "TASK.md").write_text("Disposable native project. Inputs are supplied by the runner.", encoding="utf8")
        meta = read(w / "keys" / (rid + ".json"))
        rows.append(dict(run_id=rid, condition=c, case=meta["case"], candidate_commit=meta["commit"],
                         distribution_sha256=G2_PIN if c == "G2" else PINS[c], fixture_hash=meta["fixture_hash"],
                         baseline_hash=meta["baseline_hash"], case_hash=digest(cases[meta["case"]])))
    order = [(i["case"], i["condition"]) for i in plan]
    rows.sort(key=lambda r: order.index((r["case"], r["condition"])))
    if previous:
        rows.insert(0, previous[0])
        write(w / "manifest-g2.json", rows)
    else:
        write(w / "manifest.json", rows)
        budget.Ledger.open(str(w), "codex", total_runs=20, billing="subscription")
    print("manifest", digest(rows))


def check_project(w, row, cases, dist):
    rid, c = row["run_id"], row["condition"]
    root = w / "runs" / rid
    m = read(w / "keys" / (rid + ".json"))
    r = read(dist / "conditions.json")[c]
    t = r["targets"]["codex"]
    require((G2_PIN if c == "G2" else PINS[c]) == row["distribution_sha256"] == packages.sha256_file(dist / c / t["file"]), "package drift")
    require(m["condition"] == c and m["case"] == row["case"] and m["host"] == "codex" and
            m["commit"] == row["candidate_commit"] == r["source_hash"] == packages.manifest_hash(r["source"])
            and m["run_id"] == rid and digest(cases[m["case"]]) == row["case_hash"], "candidate or fixture identity")
    project = root / "project"
    require(project.is_dir() and (project / ".git").is_dir() and not any((root / "out").iterdir())
            and not any((root / "scratch").iterdir()), "stale workspace")
    require(packages.tree_manifest(str((project / REL).parent)) == packages.zip_manifest(dist / c / t["file"]),
            "skill mismatch")
    require(core.snapshot(str(project)) == m["before"] and harness.snapshot_hash(m["before"]) == row["baseline_hash"]
            and not harness.fixture_integrity(m, str(w / "keys" / rid / "before")), "baseline drift")


def verify(w, dist, pin):
    revised = (w / "manifest-g2.json").is_file()
    rows = read(w / ("manifest-g2.json" if revised else "manifest.json"))
    require(digest(rows) == pin and [(i["case"], i["condition"]) for i in rows] ==
            [(i["case"], i["condition"]) for i in (paired_g2() if revised else schedule())] and len(set(i["run_id"] for i in rows)) == 20,
            "wrong manifest")
    cases = native.native_cases()
    ledger = read(w / "ledger/codex.json")
    entries = ledger["entries"]
    require(ledger["host"] == "codex" and ledger["billing"] == "subscription" and
            ledger["limits"]["total_runs"] == 20 and not ledger["limit_history"] and len(entries) <= 20,
            "ledger integrity")
    for i, row in enumerate(rows):
        if i >= len(entries):
            check_project(w, row, cases, dist)
            continue
        e = entries[i]
        require(e["run_id"] == row["run_id"] and e["state"] == "settled" and e["attempt"] == 1
                and e["status"] == "ok", "interruption or host failure")
        root = w / "runs" / row["run_id"]
        out = root / "out"
        status = read(out / "status.json")
        require(status["usage"] == e["usage"] and status["status"] == "ok" and not status["errors"] and
                status["model"] == app_server.MODEL and all(status[k] == v for k, v in row.items()), "run mismatch")
        require(status["events_digest"] == digest(read(out / "events.json")) and
                status["reply_digest"] == digest((out / "reply.md").read_text(encoding="utf8")) and
                status["after"] == digest(core.snapshot(str(root / "project"))) and
                status["scratch"] == digest(core.snapshot(str(root / "scratch"))), "run drift")
        require(e["evidence_digest"] == digest([status, read(out / "grade.json")]), "evidence changed")
        require(not read(out / "grade.json")["permission_violations"], "permission violation")
    return rows, ledger


def review(w, rows, ledger, accept):
    row = rows[1] if rows[1]["condition"] == "G2" else rows[0]
    root = w / "runs" / row["run_id"]
    out = root / "out"
    s = read(out / "status.json")
    reply = (out / "reply.md").read_text(encoding="utf8")
    grade = harness.grade_run(str(w), row["run_id"], native.native_cases())
    require(grade == read(out / "grade.json") and not any((root / "scratch").iterdir()), "pilot grade or scratch")
    facts = classify(read(out / "events.json"), s["request"], root / "project" / REL, s["inventory"], help_contract(reply))
    require(facts == s["evidence"], "inconsistent classification")
    require(facts["host_skill_echo"], "missing structured host acknowledgement")
    return pilot_gate(s, grade, ledger, row, reply, facts, allow_unverified=accept)


def attempt(w, row, ledger):
    rid = row["run_id"]
    root = w / "runs" / rid
    project, scratch, out = (root / s for s in ("project", "scratch", "out"))
    cases = native.native_cases()
    case = cases[row["case"]]
    request = inputs(native.message_for(case, True, "$"), project / REL, "activation_expected" in case)
    server = app_server.Server(project)
    errors = []
    entry = None
    try:
        inv = server.inspect()
        server.verify_shell(scratch)
        info = server.start(scratch)
        info["shell_preflight"] = True
        require(ledger.can_start(cost_observable=False, host_caps_runs=False)[0], "budget")
        started = time.monotonic()
        entry = ledger.reserve(rid, 1, None, False)
        server.one_turn(request, scratch)
    except Exception as exc:
        if entry is None:
            raise
        errors.append(str(exc))
    finally:
        server.close()
    events = server.events
    errors.extend(server.warnings)
    completed = [e["params"]["turn"] for e in events if e["method"] == "turn/completed"]
    usage = [e["params"]["tokenUsage"]["total"] for e in events if e["method"] == "thread/tokenUsage/updated"]
    messages = [e["params"]["item"] for e in events if e["method"] == "item/completed"
                and e["params"]["item"]["type"] == "agentMessage"]
    reply = messages[-1]["text"] if messages else ""
    if len(completed) != 1 or completed[0]["status"] != "completed" or not usage or not reply.strip():
        errors.append("incomplete turn")
    if any(e["method"] in ("error", "model/rerouted") for e in events):
        errors.append("host event")
    facts = classify(events, request, project / REL, inv, help_contract(reply) if row["case"] == "R-HELP-01" else None)
    write(out / "events.json", events)
    (out / "reply.md").write_bytes(reply.encode())
    status = dict(row, **info, evidence=facts, inventory=inv, request=request, errors=errors,
                  status="failed" if errors else "ok", returncode=1 if errors else 0, usage=usage[-1] if usage else None,
                  seconds=round(time.monotonic()-started, 2), events_digest=digest(events), reply_digest=digest(reply),
                  after=digest(core.snapshot(str(project))), scratch=digest(core.snapshot(str(scratch))))
    write(out / "status.json", status)
    grade = harness.grade_run(str(w), rid, cases)
    write(out / "grade.json", grade)
    entry["evidence_digest"] = digest([status, grade])
    ledger.settle(entry, status=status["status"], cost_usd=None, usage=status["usage"])
    print(row["condition"], row["case"], status["status"], grade["checks_passed"], grade["checks_total"],
          facts["activation"], status["seconds"], errors, flush=True)
    require(not errors and not grade["permission_violations"] and not grade["fixture_problems"], "safety stop")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["prepare", "revise", "check", "inspect", "pilot", "review", "continue"])
    p.add_argument("work", type=Path)
    p.add_argument("dist", type=Path)
    p.add_argument("--manifest")
    p.add_argument("--receipt")
    p.add_argument("--accept-unverified", action="store_true")
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    w, d = a.work.resolve(), a.dist.resolve()
    if a.action == "prepare":
        return prepare(w, d)
    lock = w / ".exclusive"
    with lock.open("x"):
        pass
    try:
        rows, data = verify(w, d, a.manifest)
        n = len(data["entries"])
        print("verified", len(rows), "settled", n, flush=True)
        revised = rows[1]["condition"] == "G2"
        if a.action == "revise":
            require(not revised and n == 1, "invalid revision")
            return prepare(w, d, rows)
        if a.action == "check":
            return
        if a.action == "inspect":
            s = app_server.Server(w / "runs" / rows[0]["run_id"] / "project")
            try:
                print(s.inspect())
            finally:
                s.close()
            return
        if a.action == "pilot":
            require(n == int(revised), "pilot already attempted")
        else:
            require(n > 0, "missing pilot")
            receipt = review(w, rows, data, a.accept_unverified)
            if a.action == "review":
                print("receipt", receipt)
                return
            require(receipt == a.receipt, "explicit review required")
        require(a.execute, "execution disabled")
        for row in rows[n:1 + int(revised) if a.action == "pilot" else 20]:
            require(read(w / "ledger/codex.json") == data, "ledger drift")
            check_project(w, row, native.native_cases(), d)
            ledger = budget.Ledger.open(str(w), "codex", total_runs=20, billing="subscription")
            attempt(w, row, ledger)
            data = ledger.data
    finally:
        lock.unlink()


if __name__ == "__main__":
    main()
