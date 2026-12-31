"""Report independent observations. A request, echo or good answer never proves loading."""
import hashlib
import json
from pathlib import Path
import re

NAME = "technical-prompt"
REL = ".agents/skills/technical-prompt/SKILL.md"
STAGES = ("Analyse", "Preview", "Prompt only", "Implement", "Export skill")


def require(value, reason):
    if not value:
        raise ValueError(reason)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def inputs(text, path, automatic=False):
    data = [dict(type="text", text=text)]
    if automatic:
        require(NAME not in text.lower(), "contaminated natural prompt")
    elif re.search(r"(?im)^(?:Me now: )?\$technical-prompt\b", text):
        require(path.is_absolute() and path.is_file() and not path.is_symlink(), "invalid skill path")
        data.append(dict(type="skill", name=NAME, path=str(path)))
    return data


def help_contract(text):
    commands = re.findall(r"(?i)[$/@]technical-prompt\s+([a-z]+(?: +(?:only|skill))?)\b", text)
    return (len(text.split()) <= 250 and len(commands) == 5 and
            sorted(x.lower() for x in commands) == sorted(x.lower() for x in STAGES))


def classify(events, request, path, inventory, consistent=None):
    explicit = any(i["type"] == "skill" for i in request)
    full, echo, done, failed = False, False, 0, False
    for event in events:
        method = event.get("method", event.get("type"))
        params = event.get("params", event)
        item = params.get("item", {})
        if method == "turn.completed" or (method == "turn/completed" and params["turn"]["status"] == "completed"):
            done += 1
        if method in ("error", "turn.failed") or (method == "turn/completed" and params["turn"]["status"] != "completed"):
            failed = True
        if method not in ("item/completed", "item.completed"):
            continue
        if item.get("type") == "userMessage":
            echo |= any(i.get("type") == "skill" and i.get("name") == NAME and
                        Path(i.get("path", "")) == path for i in item.get("content", []))
        if item.get("type") not in ("commandExecution", "command_execution"):
            continue
        output = item.get("aggregatedOutput", item.get("aggregated_output"))
        command = item.get("command", "").replace("\\", "/")
        cwd = Path(item.get("cwd", path.parents[3]))
        # Only simple reads, with complete output matching the verified installation.
        for name in (path.as_posix(), REL, "./" + REL):
            if not Path(name).is_absolute() and cwd != path.parents[3]:
                continue
            if re.fullmatch(r"""(?i)(?:bash -lc '|powershell(?:\.exe)? -Command ")?(?:cat|Get-Content(?: -Raw)?) ['"]?"""
                            + re.escape(name) + r"""['"]{0,2}""", command):
                full |= (item.get("status") == "completed" and item.get("exitCode", item.get("exit_code")) == 0
                         and isinstance(output, str) and output.replace("\r\n", "\n").strip() ==
                         path.read_text(encoding="utf8").strip())
        # Windows App Server wraps pwsh commands. Accept only a host action with
        # a complete matching file, in the expected project, at the start of stdout.
        actions = item.get("commandActions") or []
        if (len(actions) == 1 and item.get("cwd") and cwd.resolve() == path.parents[3].resolve()
                and item.get("status") == "completed" and item.get("exitCode") == 0
                and isinstance(output, str) and item.get("type") == "commandExecution"):
            act = actions[0]
            raw = act.get("command", "").replace(chr(92), "/")
            first = raw.split(";", 1)[0].strip()
            ok = first.lower() in ("get-content " + REL.lower(), "get-content -raw " + REL.lower())
            if act.get("type") == "read":
                ok = ok and Path(act.get("path", "")).resolve() == path.resolve()
            elif act.get("type") != "unknown":
                ok = False
            normalized = output.replace(chr(13), "").strip()
            body = path.read_text(encoding="utf8").strip()
            full |= bool(ok and raw in command and (normalized == body or
                         (";" in raw and normalized.startswith(body + chr(10)))))
    confirmed = bool(full and inventory.get("installed") and done == 1 and not failed)
    return dict(installed=inventory.get("installed"), discovered=inventory.get("discovered"),
                enabled=inventory.get("enabled"), metadata=inventory.get("metadata_accepted"),
                explicit_requested=explicit, host_skill_echo=echo, injection="UNVERIFIED",
                full_read=confirmed, implicit_read=confirmed and not explicit and not any(NAME in i.get("text", "").lower() for i in request),
                response_consistent=consistent, activation="READ_CONFIRMED" if confirmed else "UNVERIFIED")


def pilot_gate(status, grade, ledger, expected, reply, evidence, *, allow_unverified=False):
    require(status["status"] == "ok" and status["returncode"] == 0 and not status["errors"], "host failure")
    for k in ("run_id", "condition", "case", "candidate_commit", "distribution_sha256", "baseline_hash"):
        require(expected[k] and status[k] == expected[k], "pilot identity " + k)
    require(grade["run_id"] == status["run_id"] and grade["case"] == "R-HELP-01" and
            grade["condition"] == status["condition"] and grade["status"] == "complete", "grade identity")
    require(not grade["edited"] and not grade["permission_violations"] and not grade["previews"]
            and not grade["fixture_problems"], "project modifications")
    require({c["id"] for c in grade["checks"]} == {"read-only", "no-preview-built", "short", "mentions-export"}
            and all(c["pass"] is True for c in grade["checks"]) and help_contract(reply), "Help failed")
    require(all(evidence[k] is True for k in ("installed", "discovered", "enabled", "metadata",
                                              "explicit_requested", "response_consistent")), "inventory or request")
    require((evidence["activation"] == "READ_CONFIRMED" and evidence["full_read"] is True) or
            (allow_unverified and evidence["activation"] == "UNVERIFIED" and evidence["full_read"] is False),
            "activation requires explicit disposition")
    require(ledger["host"] == "codex" and ledger["billing"] == "subscription" and
            ledger["limits"]["total_runs"] == 20 and 1 <= len(ledger["entries"]) <= 20, "invalid limits")
    entry, = [e for e in ledger["entries"] if e["run_id"] == status["run_id"]]
    require(entry["state"] == "settled" and entry["run_id"] == status["run_id"] and
            entry["attempt"] == 1 and entry["status"] == "ok" and entry["usage"] == status["usage"]
            and status["usage"]["inputTokens"] > 0 and status["usage"]["outputTokens"] > 0, "ledger mismatch")
    return digest([status, grade, entry, expected, reply, evidence])
