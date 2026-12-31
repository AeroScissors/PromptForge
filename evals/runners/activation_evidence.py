"""Skill activation evidence from native host event streams (Phase 2.1.1).

Phase 2.1 counted the Codex skill as read when the file name appeared anywhere in the serialised events
(an assistant saying "I did not read technical-prompt/SKILL.md" counted), and counted every Claude Code
Skill tool call whatever skill it named. Both are replaced here.

Rules
  * Only host-generated structured events count: Codex command_execution items, Claude Code tool_use
    blocks with their matching tool_result. Assistant or reasoning text, the user's request, error
    messages and echoed commands never establish activation.
  * A loading attempt is a command (or Read tool call) that reads the installed SKILL.md. A confirmed
    load needs the host's record of success AND the captured output carrying a line of the installed
    file. A success without captured output is a successful attempt that stays unverified.
  * When the stream holds no observable loading event, activation is "unverified", not "not activated":
    a host can inject a skill without any tool call (Claude Code's /skill prompt expansion; Codex's
    native skill support). The absence is reported separately as no_loading_event_observed.

Verdicts: confirmed | failed | unverified. Evidence fields keep every observation for later inspection.

Event formats handled
  Codex `exec --json` (JSONL): thread.started, turn.started, turn.completed, turn.failed, error, and
  item.started / item.updated / item.completed whose item has id, type and, for command_execution,
  command (string, or argv list in older builds), aggregated_output, exit_code and status
  (in_progress | completed | failed | declined). Sources: learn.chatgpt.com/docs/non-interactive-mode
  (event and item kinds, read 2026-12-31) and the field names used by third-party parsers of the same
  stream (docs.rs codex-codes items.rs); camelCase spellings are accepted as aliases. Field names not in
  the official page are treated as optional: when absent the evidence is "unverified".
  Claude Code `-p --output-format stream-json --verbose`: system/init (model, tools, optional skills and
  slash_commands lists), assistant messages with tool_use blocks (Skill input field skill, or command /
  name in other versions), user messages with tool_result blocks (tool_use_id, is_error, content), and a
  final result message. Source: code.claude.com/docs/en/headless (read 2026-12-31).
"""
from __future__ import annotations

import json
import os
import re
import shlex

SKILL = "technical-prompt"
READERS = {"cat", "head", "tail", "sed", "nl", "less", "more", "bat", "batcat", "awk", "get-content", "gc", "type",
           "grep", "egrep", "fgrep", "rg", "od", "xxd", "strings"}
FULL_READERS = READERS - {"grep", "egrep", "fgrep", "rg", "od", "xxd", "strings"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
PWSH = {"pwsh", "powershell", "powershell.exe", "pwsh.exe"}
OPERATORS = {"&&", "||", ";", "|", "&", "\n"}


def fingerprints(skill_md_text: str | None) -> list[str]:
    """Distinctive lines of the installed SKILL.md: the name line and the first body lines."""
    if not skill_md_text:
        return []
    out = []
    lines = skill_md_text.splitlines()
    for ln in lines:
        if ln.strip().startswith("name:"):
            out.append(ln.strip())
            break
    body = skill_md_text.split("\n---\n", 1)[1] if "\n---\n" in skill_md_text else skill_md_text
    for ln in body.splitlines():
        if len(ln.strip()) >= 12:
            out.append(ln.strip()[:80])
        if len(out) >= 3:
            break
    return out


# --------------------------------------------------------------------------- command parsing

def _split_script(script: str) -> list[list[str]]:
    """Split a shell script into simple commands (argv lists)."""
    try:
        lex = shlex.shlex(script.replace("\r", "").replace("\n", " ; "), posix=True, punctuation_chars=";&|")
        lex.whitespace_split = True
        lex.commenters = ""
        lex.escape = ""  # keep Windows backslash paths intact
        toks = list(lex)
    except ValueError:
        return [script.split()]
    cmds, cur = [], []
    for t in toks:
        if t in OPERATORS or set(t) <= set(";&|"):
            if cur:
                cmds.append(cur)
            cur = []
        else:
            cur.append(t)
    if cur:
        cmds.append(cur)
    return cmds


def simple_commands(command) -> list[list[str]]:
    """Codex's command (string or argv list) -> simple commands, unwrapping `bash -lc '...'` and
    `pwsh -Command '...'` once."""
    if isinstance(command, list):
        argv = [str(a) for a in command]
        if not argv:
            return []
        cmds = [argv]
    elif isinstance(command, str):
        cmds = _split_script(command)
    else:
        return []
    out = []
    for argv in cmds:
        exe = os.path.basename(argv[0]).lower() if argv else ""
        if exe in SHELLS and len(argv) >= 3 and re.fullmatch(r"-[a-z]*c[a-z]*", argv[1]):
            out += _split_script(argv[2])
        elif exe in PWSH:
            idx = next((i for i, a in enumerate(argv) if a.lower() in ("-command", "-c")), None)
            out += _split_script(" ".join(argv[idx + 1:])) if idx is not None else [argv]
        else:
            out.append(argv)
    return out


def _norm_path(token: str, project: str | None) -> str:
    t = token.strip().strip("'\"").replace("\\", "/")
    if project:
        pr = project.replace("\\", "/").rstrip("/") + "/"
        if t.startswith(pr):
            t = t[len(pr):]
    t = re.sub(r"^\./", "", t)
    return os.path.normpath(t).replace("\\", "/") if t else t


def classify_path(path: str, install_dir: str) -> tuple[str, str | None]:
    """-> (kind, skill name): target_skill_md | target_resource | other_skill | none."""
    if path == f"{install_dir}/SKILL.md":
        return "target_skill_md", SKILL
    if path.startswith(install_dir + "/"):
        return "target_resource", SKILL
    m = re.search(r"(?:^|/)(?:\.agents|\.codex|\.claude)/skills/([^/]+)/", path)
    if m and m.group(1) != SKILL:
        return "other_skill", m.group(1)
    return "none", None


def reads_in(command, project: str | None, install_dir: str) -> list[dict]:
    """Every file read by a reader program in the command, with what it targets."""
    found = []
    for argv in simple_commands(command):
        if not argv:
            continue
        exe = os.path.basename(argv[0]).lower()
        if exe not in READERS:
            continue
        for a in argv[1:]:
            if a.startswith("-") and not a.startswith("-/"):
                continue
            kind, name = classify_path(_norm_path(a, project), install_dir)
            if kind != "none":
                found.append({"program": exe, "path": _norm_path(a, project), "kind": kind, "skill": name,
                              "full_read": exe in FULL_READERS})
    return found


# --------------------------------------------------------------------------- Codex

def _item_type(item: dict) -> str:
    t = str(item.get("type") or item.get("item_type") or "")
    return {"commandExecution": "command_execution", "agentMessage": "agent_message"}.get(t, t)


def codex_activation(events: list[dict], *, unparsed_lines: int = 0, message: str = "", project: str | None = None,
                     installed: bool = False, installed_skill_md: str | None = None,
                     install_dir: str = ".agents/skills/technical-prompt") -> dict:
    fps = fingerprints(installed_skill_md)
    items: dict[str, dict] = {}
    order: list[str] = []
    problems = []
    if unparsed_lines:
        problems.append(f"{unparsed_lines} lines were not JSON")
    types = []
    for n, ev in enumerate(events):
        et = ev.get("type")
        if not et:
            problems.append(f"event {n} has no type")
            continue
        types.append(et)
        if not et.startswith("item."):
            continue
        item = ev.get("item")
        if not isinstance(item, dict):
            problems.append(f"{et} event {n} carries no item")
            continue
        iid = item.get("id") or f"_anon{n}"
        if not item.get("id"):
            problems.append(f"{et} event {n}: item has no id")
        st = items.setdefault(iid, {"type": _item_type(item), "phases": []})
        if iid not in order:
            order.append(iid)
        st["phases"].append(et.split(".", 1)[1])
        for k in ("command", "aggregated_output", "exit_code", "status"):
            if k in item:
                st[k] = item[k]
        if "aggregatedOutput" in item:
            st["aggregated_output"] = item["aggregatedOutput"]
        if "exitCode" in item:
            st["exit_code"] = item["exitCode"]
    if events and "turn.completed" not in types and "turn.failed" not in types:
        problems.append("stream has no turn.completed or turn.failed event")
    attempts, other, resources = [], [], []
    for iid in order:
        st = items[iid]
        if st["type"] != "command_execution" or "command" not in st:
            continue
        for rd in reads_in(st["command"], project, install_dir):
            status = str(st.get("status") or "").lower().replace("inprogress", "in_progress")
            ec = st.get("exit_code")
            out = st.get("aggregated_output")
            if status in ("failed", "declined") or (isinstance(ec, int) and ec != 0):
                outcome = "failed"
            elif "completed" in st["phases"] and status in ("completed", "") and ec == 0:
                outcome = "succeeded"
            elif "completed" in st["phases"] and ec is None:
                outcome = "unknown"  # completed item without an exit code: missing metadata
            else:
                outcome = "unknown"  # started, never completed
            confirmed = bool(outcome == "succeeded" and isinstance(out, str) and out.strip()
                             and fps and any(fp in out for fp in fps))
            rec = {"item_id": iid, "command": st["command"] if isinstance(st["command"], str) else " ".join(map(str, st["command"])),
                   **rd, "status": st.get("status"), "exit_code": ec, "output_captured": isinstance(out, str),
                   "outcome": outcome, "content_confirmed": confirmed}
            if rd["kind"] == "other_skill":
                other.append(rec)
            elif rd["kind"] == "target_resource":
                resources.append(rec)
            else:
                attempts.append(rec)
    return _verdict("codex", message, installed, attempts, resources, other, problems, events,
                    explicit=bool(re.search(r"(^|\s)\$technical-prompt\b", message or "")), mechanism="$-mention")


# --------------------------------------------------------------------------- Claude Code

def skill_name_of(inp: dict) -> str | None:
    for k in ("skill", "command", "name", "skill_name"):
        v = inp.get(k) if isinstance(inp, dict) else None
        if isinstance(v, str) and v.strip():
            return v.strip()
    return None


def is_target_skill(name: str | None) -> bool:
    """Exact match only. A plugin skill is namespaced plugin:skill and is a different skill; a name such
    as technical-prompt-v2 or my-technical-prompt is a different skill."""
    if not name:
        return False
    n = name.strip().lstrip("/").split()[0]
    return n == SKILL


def _result_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(c.get("text", "") if isinstance(c, dict) else str(c) for c in content)
    return ""


def claude_activation(events: list[dict], *, message: str = "", project: str | None = None, installed: bool = False,
                      installed_skill_md: str | None = None, install_dir: str = ".claude/skills/technical-prompt") -> dict:
    fps = fingerprints(installed_skill_md)
    problems = []
    uses: list[dict] = []
    results: dict[str, dict] = {}
    init = None
    for n, ev in enumerate(events):
        t = ev.get("type")
        if not t:
            problems.append(f"event {n} has no type")
            continue
        if t == "system" and ev.get("subtype") == "init":
            init = ev
        msg = ev.get("message") or {}
        content = msg.get("content") if isinstance(msg, dict) else None
        if not isinstance(content, list):
            continue
        for b in content:
            if not isinstance(b, dict):
                continue
            if t == "assistant" and b.get("type") == "tool_use":
                uses.append({"id": b.get("id"), "name": b.get("name"), "input": b.get("input") or {},
                             "parent_tool_use_id": ev.get("parent_tool_use_id")})
            elif t == "user" and b.get("type") == "tool_result":
                results[b.get("tool_use_id")] = {"is_error": bool(b.get("is_error")), "text": _result_text(b.get("content"))}
    if events and not any(e.get("type") == "result" for e in events):
        problems.append("stream has no result event")
    skill_calls, attempts, resources, other = [], [], [], []
    for u in uses:
        res = results.get(u["id"]) if u["id"] else None
        outcome = "unknown" if res is None else ("failed" if res["is_error"] else "succeeded")
        if u["name"] == "Skill":
            nm = skill_name_of(u["input"])
            rec = {"tool_use_id": u["id"], "skill": nm, "target": is_target_skill(nm), "outcome": outcome,
                   "namespaced": bool(nm and ":" in nm)}
            skill_calls.append(rec)
            if rec["target"]:
                attempts.append({**rec, "via": "Skill tool", "content_confirmed": outcome == "succeeded"})
            else:
                other.append({**rec, "via": "Skill tool"})
            continue
        paths = []
        if u["name"] == "Read":
            fp = u["input"].get("file_path") or u["input"].get("path")
            if isinstance(fp, str):
                kind, nm = classify_path(_norm_path(fp, project), install_dir)
                paths.append({"program": "Read", "path": _norm_path(fp, project), "kind": kind, "skill": nm, "full_read": True})
        elif u["name"] == "Bash" and isinstance(u["input"].get("command"), str):
            paths = reads_in(u["input"]["command"], project, install_dir)
        for pth in paths:
            if pth["kind"] == "none":
                continue
            text = (res or {}).get("text", "")
            confirmed = bool(outcome == "succeeded" and fps and any(fp in text for fp in fps))
            rec = {"tool_use_id": u["id"], **pth, "outcome": outcome, "content_confirmed": confirmed, "via": u["name"]}
            (other if pth["kind"] == "other_skill" else resources if pth["kind"] == "target_resource" else attempts).append(rec)
    mechanism = "slash-command" if re.match(r"^\s*/technical-prompt\b", message or "") else ("text" if message else None)
    v = _verdict("claude-code", message, installed, attempts, resources, other, problems, events,
                 explicit=mechanism == "slash-command", mechanism=mechanism)
    v["skill_calls_all"] = len(skill_calls)
    v["skill_calls_target"] = sum(c["target"] for c in skill_calls)
    v["skill_calls_other"] = [c["skill"] for c in skill_calls if not c["target"]]
    v["skill_calls"] = skill_calls
    lists = {k: init.get(k) for k in ("skills", "slash_commands") if init and isinstance(init.get(k), list)}
    v["host_lists_skill"] = (any(is_target_skill(str(x if not isinstance(x, dict) else x.get("name"))) for vals in lists.values() for x in vals)
                             if lists else None)
    v["model"] = init.get("model") if init else None
    if mechanism == "slash-command" and v["verdict"] == "unverified":
        v["notes"].append("explicit /technical-prompt prompt: -p expands the skill into the prompt without a Skill tool event, "
                          "so its loading is not observable in the stream unless the model also reads the file")
    return v


# --------------------------------------------------------------------------- shared

def _verdict(host, message, installed, attempts, resources, other, problems, events, *, explicit, mechanism) -> dict:
    notes = []
    confirmed = [a for a in attempts if a["outcome"] == "succeeded" and a.get("content_confirmed")]
    succeeded = [a for a in attempts if a["outcome"] == "succeeded"]
    failed = [a for a in attempts if a["outcome"] == "failed"]
    if confirmed:
        verdict = "confirmed"
    elif succeeded:
        verdict = "unverified"
        notes.append("the host reports a successful read but its captured output does not show the installed file")
    elif attempts and len(failed) == len(attempts):
        verdict = "failed"
    else:
        verdict = "unverified"
        if not attempts:
            notes.append("no loading event observed; the host may load skills without a tool call, so this is not evidence "
                         "that the skill was not used")
    quality = "empty" if not events else ("degraded" if problems else "complete")
    return {"host": host, "verdict": verdict, "skill_available_in_environment": bool(installed),
            "explicit_invocation_requested": explicit, "invocation_mechanism": mechanism,
            "loading_attempted": bool(attempts), "loading_attempts": attempts,
            "confirmed_resource_access": bool(confirmed) or any(r["outcome"] == "succeeded" for r in resources),
            "confirmed_successful_loading": bool(confirmed), "failed_activation": verdict == "failed",
            "resource_reads": resources, "other_skill_access": other,
            "no_loading_event_observed": not attempts and quality == "complete",
            "stream_quality": quality, "stream_problems": problems[:20], "notes": notes}


def load_jsonl_text(text: str) -> tuple[list[dict], int]:
    events, bad = [], 0
    for line in (text or "").splitlines():
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
            if isinstance(ev, dict):
                events.append(ev)
            else:
                bad += 1
        except ValueError:
            bad += 1
    return events, bad
