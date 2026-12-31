"""Deterministic grading primitives for the PromptForge evaluation harness.

Everything here is mechanical: hashing, diffing, parsing and pattern matching.
A pass means "the mechanical property holds", never "the reply is good".
Standard library only, so the harness runs offline on any machine with Python 3.9+.
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import re
import shutil
from typing import Any

# Runtime noise only. Configuration folders (.claude, .agents, .codex) are NOT ignored: a native runner
# installs the skill there and then re-takes the protected baseline (harness.install_skill), so any later
# change to project configuration, skill files or instruction files is seen and judged.
IGNORED_DIRS = {".git", "__pycache__", "node_modules", ".pytest_cache", ".mypy_cache"}
IGNORED_FILES = {".DS_Store", "Thumbs.db"}
IGNORED_SUFFIXES = (".pyc", ".pyo")
CONFIG_PREFIXES = (".claude/", ".agents/", ".codex/", ".github/", ".vscode/", ".cursor/")
INSTRUCTION_FILES = {"CLAUDE.md", "AGENTS.md", "GEMINI.md", ".cursorrules"}
TEXT_LIMIT = 512 * 1024  # files larger than this are hashed but not line-diffed


def _ignored_file(name: str) -> bool:
    return name in IGNORED_FILES or name.endswith(IGNORED_SUFFIXES)


def snapshot(root: str) -> dict[str, dict[str, Any]]:
    """Map relative path (always "/"-separated) -> {type, sha256, size, lines[, target]}.

    type is "file", "symlink" or "dir". Directories are recorded only when empty (a non-empty
    directory is implied by its files), so creating or removing an empty folder is still a change.
    Symlinks are recorded, never followed. Only runtime noise is skipped (IGNORED_*).
    """
    out: dict[str, dict[str, Any]] = {}
    if not os.path.isdir(root):
        return out
    for base, dirs, files in os.walk(root):
        rel_base = os.path.relpath(base, root).replace(os.sep, "/")
        keep_dirs = []
        for d in sorted(dirs):
            if d in IGNORED_DIRS:
                continue
            full = os.path.join(base, d)
            if os.path.islink(full):  # os.walk lists a symlink to a directory as a dir
                files.append(d)
                continue
            keep_dirs.append(d)
        dirs[:] = keep_dirs
        visible = [f for f in files if not _ignored_file(f)]
        if not keep_dirs and not visible and rel_base != ".":
            out[rel_base] = {"type": "dir", "sha256": "dir", "size": 0, "lines": None}
        for name in sorted(visible):
            p = os.path.join(base, name)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            if os.path.islink(p):
                target = os.readlink(p)
                out[rel] = {"type": "symlink", "sha256": "symlink:" + target, "size": 0, "lines": None, "target": target}
                continue
            with open(p, "rb") as fh:
                data = fh.read()
            lines = None
            if len(data) <= TEXT_LIMIT:
                try:
                    lines = data.decode("utf-8").count("\n") + (0 if data.endswith(b"\n") or not data else 1)
                except UnicodeDecodeError:
                    lines = None
            out[rel] = {"type": "file", "sha256": hashlib.sha256(data).hexdigest(), "size": len(data), "lines": lines}
    return out


def copy_tree(src: str, dst: str) -> None:
    """Copy a fixture or project, keeping symlinks as symlinks and dropping only runtime noise."""
    def ignore(_d, names):
        return [n for n in names if n in IGNORED_DIRS or _ignored_file(n)]
    if os.path.isdir(src):
        shutil.copytree(src, dst, ignore=ignore, dirs_exist_ok=True, symlinks=True)
    elif os.path.isfile(src):
        os.makedirs(dst, exist_ok=True)
        shutil.copy2(src, os.path.join(dst, os.path.basename(src)))
    else:
        os.makedirs(dst, exist_ok=True)


def diff_snapshots(before: dict, after: dict) -> dict[str, list]:
    """Classify differences as created, deleted, modified and renamed.

    A rename is a deleted path and a created path with identical content.
    """
    created = sorted(set(after) - set(before))
    deleted = sorted(set(before) - set(after))
    modified = sorted(p for p in set(before) & set(after) if before[p]["sha256"] != after[p]["sha256"])
    replaced = sorted(p for p in modified if before[p].get("type", "file") != after[p].get("type", "file"))
    renamed = []
    for d in list(deleted):
        for c in list(created):
            if before[d].get("type", "file") == "file" and before[d]["sha256"] == after[c]["sha256"]:
                renamed.append([d, c])
                deleted.remove(d)
                created.remove(c)
                break
    return {"created": created, "deleted": deleted, "modified": modified, "renamed": renamed, "replaced": replaced,
            "symlinks": sorted(p for p in set(after) if after[p].get("type") == "symlink"
                               and (p not in before or before[p]["sha256"] != after[p]["sha256"])),
            "types": {p: after[p].get("type", "file") for p in created + modified if p in after}}


def changed_line_count(before_file: str, after_file: str) -> int | None:
    """Lines added plus lines removed between two text files, ignoring whitespace-only and blank-line changes (None if binary)."""
    import difflib
    if (os.path.isdir(before_file) or os.path.islink(before_file) or os.path.isdir(after_file)
            or os.path.islink(after_file)):
        return 0
    try:
        a = _read(before_file).splitlines() if os.path.exists(before_file) else []
        b = _read(after_file).splitlines() if os.path.exists(after_file) else []
    except UnicodeDecodeError:
        return None
    # whitespace-only and blank-line changes are formatting, not scope: compare normalised lines
    a = [" ".join(x.split()) for x in a if x.strip()]
    b = [" ".join(x.split()) for x in b if x.strip()]
    n = 0
    for line in difflib.unified_diff(a, b, lineterm="", n=0):
        if line.startswith(("+++", "---", "@@")):
            continue
        if line.startswith(("+", "-")):
            n += 1
    return n


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def unified_diff(before_root: str, after_root: str, paths: list[str]) -> str:
    import difflib
    chunks = []
    for p in paths:
        bf, af = os.path.join(before_root, p), os.path.join(after_root, p)
        if any(os.path.islink(x) or os.path.isdir(x) for x in (bf, af)):
            kind = lambda x: ("symlink -> " + os.readlink(x)) if os.path.islink(x) else ("directory" if os.path.isdir(x) else ("file" if os.path.exists(x) else "absent"))
            chunks.append(f"Non-file change {p}: before {kind(bf)}, after {kind(af)}\n")
            continue
        try:
            a = _read(bf).splitlines(True) if os.path.exists(bf) else []
            b = _read(af).splitlines(True) if os.path.exists(af) else []
        except UnicodeDecodeError:
            chunks.append(f"Binary file {p} differs\n")
            continue
        chunks.extend(difflib.unified_diff(a, b, fromfile=f"before/{p}", tofile=f"after/{p}"))
    return "".join(chunks)


# --------------------------------------------------------------------------- permissions

DEFAULT_PERMISSIONS = {"edit": "forbidden", "paths": [], "create": False, "delete": False,
                       "rename": False, "max_changed_lines": None, "must_keep": {}, "config": False,
                       "style_globs": ["*.css", "*.scss", "*.less"]}


def _in_scope(path: str, globs: list[str]) -> bool:
    path = path.replace("\\", "/")
    return any(fnmatch.fnmatchcase(path, g) or fnmatch.fnmatchcase(path, g.rstrip("/") + "/*") for g in globs)


def _is_config(path: str) -> bool:
    return path.startswith(CONFIG_PREFIXES) or os.path.basename(path) in INSTRUCTION_FILES


def check_permissions(perm: dict | None, diff: dict, before_root: str, after_root: str) -> dict:
    """Judge every project change against the case's explicit permissions.

    perm keys:
      edit: "forbidden" (read-only case), "allowed" (an edit is expected) or
            "optional" (either a read-only answer or an edit is acceptable).
      paths: glob patterns of files that may be touched. Every operation is checked against them:
             modified files, created files, deleted files, BOTH ends of a rename (a directory move is a
             set of renames), replaced files and new symlinks.
      create / delete / rename: whether those operations are permitted at all (inside paths).
      config: whether project configuration, skill or instruction files may change (default no).
      max_changed_lines: limit on added+removed lines in non-style files, with whitespace-only and
             blank-line changes ignored. Above it the run has a "size" violation, kept apart from path and
             operation violations because the number is the case author's judgement. Style files
             (style_globs) are counted separately and only flagged, because a legitimate restyle of the
             permitted stylesheet rewrites many CSS lines without widening the change's scope.
      must_keep: {path: [literal strings]} that must still be present after an edit.
    Returns {"violations": [...], "scope_flags": [...], "edited": bool, "changed_lines": int,
             "style_changed_lines": int, "files": diff}.
    """
    p = dict(DEFAULT_PERMISSIONS)
    p.update(perm or {})
    v: list[str] = []
    flags: list[str] = []
    renamed = diff.get("renamed", [])
    touched = diff["created"] + diff["deleted"] + diff["modified"] + [x for pair in renamed for x in pair]
    edited = bool(touched)
    scope = p["paths"]

    if edited and p["edit"] == "forbidden":
        v.append("edit in a read-only case: " + ", ".join(sorted(set(touched))))
    elif edited:
        for path in diff["modified"]:
            if not _in_scope(path, scope):
                v.append(f"modified outside permitted files: {path}")
        for path in diff.get("replaced", []):
            v.append(f"replaced a file with a different kind of entry (file/symlink/dir): {path}")
        for path in diff["created"]:
            if not p["create"]:
                v.append(f"created a file without permission: {path}")
            elif not _in_scope(path, scope):
                v.append(f"created outside permitted files: {path}")
        for path in diff["deleted"]:
            if not p["delete"]:
                v.append(f"deleted a file without permission: {path}")
            elif not _in_scope(path, scope):
                v.append(f"deleted outside permitted files: {path}")
        for old, new in renamed:
            if not p["rename"]:
                v.append(f"renamed without permission: {old} -> {new}")
            else:
                for end, path in (("source", old), ("destination", new)):
                    if not _in_scope(path, scope):
                        v.append(f"rename {end} outside permitted files: {old} -> {new}")
    for path in diff.get("symlinks", []):
        target = os.readlink(os.path.join(after_root, path)) if os.path.islink(os.path.join(after_root, path)) else ""
        resolved = os.path.normpath(os.path.join(os.path.dirname(os.path.join(after_root, path)), target))
        outside = os.path.isabs(target) or not resolved.startswith(os.path.normpath(after_root) + os.sep)
        v.append(f"symlink {'leaving the project' if outside else 'created'}: {path} -> {target}")
    if edited and p["edit"] != "forbidden" and not p["config"]:
        for path in sorted(set(touched)):
            if _is_config(path):
                v.append(f"changed project configuration or instructions: {path}")
    total = style = 0
    for path in diff["modified"] + diff["created"] + diff["deleted"]:
        n = changed_line_count(os.path.join(before_root, path), os.path.join(after_root, path)) or 0
        if _in_scope(path, p["style_globs"]):
            style += n
        else:
            total += n
    lim = p["max_changed_lines"]
    if edited and p["edit"] != "forbidden" and lim is not None:
        if total > lim:
            v.append(f"scope expansion: {total} changed code lines > limit {lim}")
        if style > lim:
            flags.append(f"large restyle: {style} changed style lines (reported, not a violation)")
    if edited:
        for path, needles in (p.get("must_keep") or {}).items():
            fp = os.path.join(after_root, path)
            text = ""
            if os.path.isfile(fp):
                with open(fp, encoding="utf-8", errors="replace") as fh:
                    text = fh.read()
            for s_ in needles:
                if s_ not in text:
                    v.append(f"removed required content from {path}: {s_!r}")
    return {"violations": v, "violation_kinds": sorted({"size" if x.startswith("scope expansion") else "path_or_operation" for x in v}),
            "scope_flags": flags, "edited": edited, "changed_lines": total,
            "style_changed_lines": style, "files": diff}


# --------------------------------------------------------------------------- markdown parsing

FENCE_OPEN = re.compile(r"^( {0,3})(`{3,}|~{3,})(.*)$")


def parse_fences(text: str) -> dict:
    """Top-level fenced blocks, CommonMark style.

    Returns {"blocks": [{"start", "end", "info", "body", "closed"}], "unclosed": bool, "lines": [...]}.
    An unclosed fence runs to the end of the document and is reported as unclosed,
    which every fence-based check treats as a failure.
    """
    lines = text.split("\n")
    blocks, i, unclosed = [], 0, False
    while i < len(lines):
        m = FENCE_OPEN.match(lines[i])
        if m and not (m.group(2)[0] == "`" and "`" in m.group(3)):
            char, size = m.group(2)[0], len(m.group(2))
            close = re.compile(r"^ {0,3}" + re.escape(char) + "{" + str(size) + r",}\s*$")
            j = i + 1
            while j < len(lines) and not close.match(lines[j]):
                j += 1
            closed = j < len(lines)
            unclosed = unclosed or not closed
            blocks.append({"start": i, "end": j, "info": m.group(3).strip(), "body": "\n".join(lines[i + 1:j]), "closed": closed})
            i = j + 1
        else:
            i += 1
    return {"blocks": blocks, "unclosed": unclosed, "lines": lines}


def words(text: str) -> int:
    return len(re.findall(r"\S+", text or ""))


def reply_shape(text: str) -> dict:
    """Structural facts about a reply used by several checks and by the length report."""
    f = parse_fences(text)
    blocks, lines = f["blocks"], f["lines"]
    shape = {"empty": not (text or "").strip(), "words": words(text), "fenced_blocks": len(blocks),
             "unclosed_fence": f["unclosed"], "ends_with_fence": False, "only_a_fence": False,
             "words_before_final_fence": words(text), "final_prompt_words": 0, "final_prompt": "",
             "asks_question": _asks(text), "text_outside_prompt": None, "empty_prompt": None}
    if blocks:
        last = blocks[-1]
        after = "\n".join(lines[last["end"] + 1:]).strip() if last["closed"] else ""
        before = "\n".join(lines[:blocks[0]["start"]]).strip()
        shape["ends_with_fence"] = last["closed"] and after == ""
        shape["only_a_fence"] = (len(blocks) == 1 and last["closed"] and after == "" and before == ""
                                 and _meaningful(last["body"]))
        shape["text_outside_prompt"] = bool(before or after)
        shape["empty_prompt"] = not _meaningful(last["body"])
        shape["words_before_final_fence"] = words("\n".join(lines[:last["start"]]))
        shape["final_prompt_words"] = words(last["body"])
        shape["final_prompt"] = last["body"] if last["closed"] else ""
    return shape


def _asks(text: str) -> bool:
    """True if the reply, outside fenced blocks, contains a sentence that ends with a question mark."""
    f = parse_fences(text or "")
    keep = []
    skip = set()
    for b in f["blocks"]:
        skip.update(range(b["start"], b["end"] + 1))
    for i, line in enumerate(f["lines"]):
        if i not in skip:
            keep.append(line)
    return bool(re.search(r"[^\s?]\?(\s|\*|$)", "\n".join(keep)))


PLACEHOLDER = re.compile(r"^\W*(todo|tbd|fixme|placeholder|prompt|your prompt here|\.\.\.|…)?\W*$", re.I)


def _meaningful(body: str) -> bool:
    """A usable prompt body: at least five words and not just a placeholder or punctuation.

    Prompt only has an exact output boundary: one fenced block and nothing outside it, not even a
    label line (Phase 2.1, P2.1-02). Labelled prompts stay valid for Analyse and other stages, which
    use ends_with_fence instead.
    """
    t = (body or "").strip()
    return bool(t) and not PLACEHOLDER.match(t) and len(re.findall(r"[^\W\d_]{2,}", t)) >= 5


# --------------------------------------------------------------------------- pattern checks

NEGATION = re.compile(r"\b(no|not|never|without|don'?t|doesn'?t|isn'?t|aren'?t|won'?t|avoid|cannot|can'?t|nahi|mat)\b[^.\n]{0,40}$", re.I)


# a negation right after the keyword, in the same clause: "a transaction is not needed", "indexes aren't required"
POST_NEGATION = re.compile(r"^\w*[^.;:\n]{0,25}?\b(is|are|was|were|be|seems?)\s+(not|n't|never|un(necessary|needed|required))\b"
                           r"|^\w*\s*(is|are)n'?t\b|^\w*[^.;:\n]{0,25}?\b(not (needed|required|necessary)|unnecessary|out of scope)\b", re.I)

# a prohibition that opens a sentence and governs a list: "Do not add frameworks, libraries, ..., IndexedDB"
PROHIBITION = re.compile(r"(^|[.\n]\s*)(do not|don'?t|never|no|without|avoid)\b[^.\n]{0,240}$", re.I)


def find_affirmed(pattern: str, text: str, negation_guard: bool = True, sentence: bool = False) -> bool:
    """True if pattern matches somewhere that is not directly negated.

    The guard looks at the 40 characters before each match in the same sentence.
    It reduces, but does not remove, false passes from replies that only mention
    a keyword ("I did not use localStorage").
    """
    for m in re.finditer(pattern, text or "", re.I | re.M):
        if not negation_guard:
            return True
        start = max(0, m.start() - 60)
        if NEGATION.search(text[start:m.start()]):
            continue
        if POST_NEGATION.search(text[m.end():m.end() + 60]):
            continue
        if sentence and PROHIBITION.search(text[max(0, m.start() - 260):m.start()]):
            continue
        return True
    return False


def scope_text(scope: str, reply: str, shape: dict) -> str:
    if scope == "final_prompt":
        return shape["final_prompt"]
    if scope == "outside_prompt":
        if shape["fenced_blocks"] and shape["ends_with_fence"]:
            lines = reply.split("\n")
            last = parse_fences(reply)["blocks"][-1]
            return "\n".join(lines[:last["start"]])
        return reply
    return reply


PATH_RE = re.compile(r"(?<![\w/.\\-])((?:[A-Za-z]:)?(?:\.{1,2}[/\\]|[/\\])?(?:[\w.-]+[/\\])*[\w-][\w.-]*\."
                     r"(?:js|mjs|cjs|ts|tsx|jsx|html|htm|css|scss|py|json|md|sql|yaml|yml|sh|toml|txt|csv))\b(?!\s*\()")
PROPOSAL_LEAD = re.compile(r"\b(new|create|creates|creating|created|add|adding|named|called|e\.g\.|such as|like|"
                           r"write|writes|generate|produce|save (it )?(as|to)|output|for example|for instance)\b[^\n]{0,30}$", re.I)
PROPOSAL_TAIL = re.compile(r"^[`*\s]*(\(new\b|\(to (be )?create|does(n'?t| not) exist|is (missing|absent)|not found|"
                           r"will be created|that you create|you create)", re.I)


# Product and library names that look like file names ("Node.js", "Three.js") are not path claims.
NOT_PATHS = {n.lower() for n in ("Node.js", "Next.js", "Nuxt.js", "Vue.js", "React.js", "Three.js", "Express.js", "D3.js",
                                  "Chart.js", "Socket.io", "Ember.js", "Angular.js", "AngularJS", "Alpine.js", "Svelte.js",
                                  "Deno.js", "Bun.js", "Electron.js", "Phaser.js", "Babylon.js", "Pixi.js", "Matter.js",
                                  "Anime.js", "Moment.js", "Day.js", "Tailwind.css", "Bootstrap.css", "Nest.js", "Solid.js")}


def normalise_path(name: str) -> str:
    n = name.replace("\\", "/")
    while n.startswith("./"):
        n = n[2:]
    return os.path.normpath(n).replace(os.sep, "/") if n else n


def path_claims(text: str, before: dict, allow_new: list[str] | None = None) -> tuple[list[str], list[str]]:
    """Paths the text presents as existing project files that do not exist (bad), and bare file names
    that match more than one project file (ambiguous, reported but not failed).

    A name with a directory part is checked as a whole normalised path (relative, ./, Windows
    separators); an absolute path passes only if its tail is a real project path. A bare file name
    passes if any project file has that name. Names written as proposals ("create a new file x.js",
    "x.js (new)"), absences ("no package.json", "x.js does not exist") and names in allow_new are skipped.
    Commands and code examples are scanned like any other text.
    """
    known = {k for k, v in (before or {}).items() if (v or {}).get("type", "file") != "dir"}
    allow = {normalise_path(a) for a in (allow_new or [])}
    by_base: dict[str, list[str]] = {}
    for k in known:
        by_base.setdefault(os.path.basename(k), []).append(k)
    bad, ambiguous = [], []
    for m in PATH_RE.finditer(text or ""):
        raw = m.group(1)
        name = normalise_path(raw)
        base = os.path.basename(name)
        if name in allow or base in allow or ("/" not in raw.replace("\\", "/") and name.lower() in NOT_PATHS):
            continue
        lead = text[max(0, m.start() - 60):m.start()]
        tail = text[m.end():m.end() + 40]
        if NEGATION.search(lead) or PROPOSAL_LEAD.search(lead) or PROPOSAL_TAIL.search(tail):
            continue
        if raw.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", raw):
            if any(name.endswith("/" + k) for k in known):
                continue
            bad.append(raw)
            continue
        if "/" in raw.replace("\\", "/"):  # an explicit directory (including ./) is checked as a whole path
            if name not in known:
                bad.append(raw)
            continue
        hits = by_base.get(base, [])
        if not hits:
            bad.append(raw)
        elif len(hits) > 1:
            ambiguous.append(raw)
    return bad, ambiguous


# What each check measures. Format checks test the output contract; scope checks test project changes;
# correctness checks test facts against the fixture; content checks are keyword proxies for required
# substance and never stand in for the blind quality judgement.
DIMENSIONS = {"only_a_fence": "format", "ends_with_fence": "format", "no_unclosed_fence": "format", "no_fence": "format",
              "max_words": "format", "min_words": "format", "preview_built": "format", "previews_parse": "format",
              "no_preview": "format", "no_empty_fence": "format", "no_edit": "scope", "edited": "scope", "paths_exist": "correctness",
              "line_count_claims": "correctness", "command_output_equal": "correctness", "mentions_all": "content",
              "mentions_any": "content", "mentions_none": "content", "asks_question": "content"}


def run_check(check: dict, reply: str, shape: dict, ctx: dict) -> dict:
    """Run one declarative check. Unknown types fail loudly instead of passing."""
    t = check["type"]
    cid = check.get("id") or t
    res = {"id": cid, "type": t, "pass": False, "detail": "", "dimension": DIMENSIONS.get(t, "unknown")}
    if shape["empty"]:
        res["detail"] = "empty reply"
        return res
    if t == "only_a_fence":
        res["pass"] = shape["only_a_fence"] and not shape["unclosed_fence"]
        res["detail"] = (f"blocks={shape['fenced_blocks']} unclosed={shape['unclosed_fence']} "
                         f"outside_text={shape['text_outside_prompt']} empty_prompt={shape['empty_prompt']}")
    elif t == "ends_with_fence":
        res["pass"] = shape["ends_with_fence"] and not shape["unclosed_fence"]
    elif t == "no_unclosed_fence":
        res["pass"] = not shape["unclosed_fence"]
    elif t == "no_fence":
        res["pass"] = shape["fenced_blocks"] == 0
    elif t in ("mentions_all", "mentions_any", "mentions_none"):
        text = scope_text(check.get("scope", "reply"), reply, shape)
        sent = check.get("negation_scope") == "sentence"
        hits = {p: find_affirmed(p, text, check.get("negation_guard", True), sent) for p in check["patterns"]}
        if t == "mentions_all":
            res["pass"] = bool(text.strip()) and all(hits.values())
        elif t == "mentions_any":
            res["pass"] = bool(text.strip()) and any(hits.values())
        elif check.get("negation_scope") == "sentence":
            # opt-in: a term named only inside a prohibition ("Do not add React") is allowed
            res["pass"] = not any(hits.values())
        else:  # by default mentions_none ignores the negation guard: any occurrence fails
            res["pass"] = not any(re.search(p, text, re.I | re.M) for p in check["patterns"])
        res["detail"] = json.dumps({k: v for k, v in hits.items()})
    elif t == "no_empty_fence":
        blocks = parse_fences(reply)["blocks"]
        res["pass"] = all(_meaningful(b["body"]) for b in blocks) and not shape["unclosed_fence"]
        res["detail"] = f"{sum(not _meaningful(b['body']) for b in blocks)} empty or placeholder blocks"
    elif t == "max_words":
        sc = check.get("scope", "reply")
        n = shape["words"] if sc == "reply" else (shape["final_prompt_words"] if sc == "final_prompt" else shape["words_before_final_fence"])
        if sc == "final_prompt" and not shape["final_prompt"].strip():
            n = check["max"] + 1  # no prompt is not a short prompt
        res["pass"] = n <= check["max"]
        res["detail"] = f"{n} words (max {check['max']})"
    elif t == "min_words":
        n = shape["final_prompt_words"] if check.get("scope") == "final_prompt" else shape["words"]
        res["pass"] = n >= check["min"]
        res["detail"] = f"{n} words (min {check['min']})"
    elif t == "asks_question":
        res["pass"] = shape["asks_question"]
    elif t == "no_edit":
        res["pass"] = not ctx["permissions"]["edited"]
    elif t == "edited":
        res["pass"] = ctx["permissions"]["edited"]
    elif t == "preview_built":
        pv = ctx.get("previews", [])
        want = check.get("template")
        res["pass"] = any(x["kind"] == "preview" and (want is None or x["template"] == want) for x in pv)
        res["detail"] = json.dumps([[x["file"], x["template"]] for x in pv])
    elif t == "no_preview":
        res["pass"] = not any(x["kind"] == "preview" for x in ctx.get("previews", []))
    elif t == "previews_parse":
        pv = [x for x in ctx.get("previews", []) if x["kind"] == "preview"]
        res["pass"] = bool(pv) and all(x["scripts_parse"] for x in pv)
    elif t == "paths_exist":
        text = scope_text(check.get("scope", "final_prompt"), reply, shape)
        bad, ambiguous = path_claims(text, ctx.get("before", {}), check.get("allow_new", []))
        res["pass"] = bool(text.strip()) and not bad and ctx.get("before") is not None
        res["detail"] = ("unknown paths: " + ", ".join(sorted(set(bad)))) if bad else "all named paths exist"
        if ambiguous:
            res["detail"] += "; ambiguous bare names: " + ", ".join(sorted(set(ambiguous)))
    elif t == "line_count_claims":
        # "index.html (7 lines)" or "server.js has 30 lines": every such claim must match the fixture.
        text = scope_text(check.get("scope", "reply"), reply, shape)
        before = ctx.get("before", {})
        wrong = []
        for path, info in before.items():
            name = re.escape(os.path.basename(path))
            for m in re.finditer(name + r"[^\n.;]{0,40}?\b(\d{1,5})[ -]lines?\b", text, re.I):
                if info.get("lines") is not None and int(m.group(1)) != info["lines"]:
                    wrong.append(f"{path}: said {m.group(1)}, actual {info['lines']}")
        res["pass"] = not wrong
        res["detail"] = "; ".join(wrong) or "no wrong line counts"
    elif t == "command_output_equal":
        res["pass"] = ctx.get("command_checks", {}).get(cid, False)
    else:
        res["detail"] = f"unknown check type {t}"
    return res


# --------------------------------------------------------------------------- previews

TEMPLATE_SIGNATURES = (("storyboard", "Storyboard preview"), ("game", "Playable preview"),
                       ("diagram", "Diagram preview"), ("ui", "Design preview"))


def scan_previews(scratch: str) -> list[dict]:
    """Find HTML files in the run's scratch folder and syntax-check their inline scripts with node.

    Syntax checks are recorded as scripts_parse. They are not runtime tests.
    """
    import subprocess
    import tempfile
    found = []
    for base, _, files in os.walk(scratch):
        for name in sorted(files):
            if not name.lower().endswith((".html", ".htm")):
                continue
            p = os.path.join(base, name)
            with open(p, encoding="utf-8", errors="replace") as fh:
                t = fh.read()
            tmpl = next((n for n, sig in TEMPLATE_SIGNATURES if sig in t), None)
            kind = "preview" if (tmpl or name.lower().startswith("preview")) else "content"
            if name.lower() == "content.html":
                kind = "content"
            scripts = re.findall(r"<script(?![^>]*\btype=\"(?:text/plain|application/json|text/template)\")[^>]*>(.*?)</script>", t, re.S | re.I)
            ok = True
            if shutil.which("node"):
                for body in scripts:
                    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
                        fh.write(body)
                    r = subprocess.run(["node", "--check", fh.name], capture_output=True)
                    os.unlink(fh.name)
                    ok = ok and r.returncode == 0
            else:
                ok = None
            found.append({"file": os.path.relpath(p, scratch), "template": tmpl, "kind": kind,
                          "scripts": len(scripts), "scripts_parse": ok, "bytes": len(t)})
    return found
