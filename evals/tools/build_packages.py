#!/usr/bin/env python3
"""Build and validate the platform packages of the technical-prompt skill from one canonical source.

  python3 evals/tools/build_packages.py OUT_DIR [--ref GIT_REF] [--check-reproducible]

The canonical skill is the technical-prompt/ folder (from the working tree, or exported from GIT_REF
with `git archive`). Each target is produced by a few narrowly scoped transformations; the
instructions themselves are never forked:

  technical-prompt-claude-code.zip  canonical folder unchanged (keeps argument-hint, a Claude Code extension)
  technical-prompt-codex.zip        frontmatter reduced to the Agent Skills fields; agents/openai.yaml kept
  technical-prompt-claude-ai.zip    frontmatter reduced to the fields Claude.ai accepts; agents/ dropped
  technical-prompt-universal.zip    frontmatter reduced to the Agent Skills fields; agents/ dropped
  technical-prompt.skill            the Claude.ai layout, under the .skill name the skill-creator packager uses

Sources for the rules (read 2026-12-31): agentskills.io/specification (fields name, description, license,
compatibility, metadata, allowed-tools); claude.com/docs/skills/how-to (ZIP whose top level is the skill
folder, name must match the folder); code.claude.com/docs/en/skills (argument-hint is a Claude Code
extension that fails upload to claude.ai or the Skills API); learn.chatgpt.com/docs/build-skills (Codex:
name and description required; agents/openai.yaml interface, policy.allow_implicit_invocation and
dependencies documented; policy.products not documented).

Archives are deterministic: sorted entries, fixed timestamps (1980-01-01 00:00:00), fixed permissions
(0644 files, 0755 directories), fixed compression level. --check-reproducible builds every target twice
from two separate clean exports and compares SHA-256 hashes. A local validation pass is not a platform
upload or installation; nothing here uploads or installs anything.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKILL_NAME = "technical-prompt"
SPEC_FIELDS = ["name", "description", "license", "compatibility", "metadata", "allowed-tools"]
CLAUDE_CODE_EXTRA = ["argument-hint"]
RUNTIME_TOP = {"SKILL.md", "agents", "assets", "references"}
REQUIRED = ["SKILL.md", "assets/storyboard.html", "assets/game.html", "assets/diagram.html", "assets/ui.html",
            "references/ui-ux.md", "references/media.md", "references/games-3d.md", "references/systems.md",
            "references/preview.md"]
OPENAI_DOCUMENTED = {"interface": {"display_name", "short_description", "icon_small", "icon_large", "brand_color",
                                   "default_prompt"},
                     "policy": {"allow_implicit_invocation"}, "dependencies": None}

TARGETS = {
    "claude-code": {"file": "technical-prompt-claude-code.zip", "fields": SPEC_FIELDS + CLAUDE_CODE_EXTRA, "agents": True},
    "codex": {"file": "technical-prompt-codex.zip", "fields": SPEC_FIELDS, "agents": True},
    "claude-ai": {"file": "technical-prompt-claude-ai.zip", "fields": SPEC_FIELDS, "agents": False},
    "universal": {"file": "technical-prompt-universal.zip", "fields": SPEC_FIELDS, "agents": False},
    "skill": {"file": "technical-prompt.skill", "fields": SPEC_FIELDS, "agents": False},
}
FORBIDDEN_PARTS = re.compile(r"(^|/)(evals|holdout|tests?|reports|\.git|__pycache__|node_modules|scratch|dist)(/|$)|"
                             r"\.(jsonl|pyc|py|sh|zip|skill|log)$|(^|/)\.[^/]+$", re.I)
SECRET_RE = re.compile(r"(sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}|"
                       r"-----BEGIN [A-Z ]*PRIVATE KEY-----|xox[abp]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{30,})")
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
# Compatibility for older candidates only: production 8cd25ce keeps its development cases inside the skill
# folder. They are not runtime files, so they are removed and the removal is logged. Folders that are not
# present (D 6a8a1fc, E 55364ca) leave the build byte-for-byte unchanged.
COMPAT_STRIP_DIRS = ["evals"]


# --------------------------------------------------------------------------- source

def export(ref: str | None, dest: str) -> str:
    """Copy the canonical skill folder into dest/technical-prompt (from git when ref is given)."""
    out = os.path.join(dest, SKILL_NAME)
    if ref:
        data = subprocess.run(["git", "-C", ROOT, "archive", ref, SKILL_NAME], capture_output=True, check=True).stdout
        tarfile.open(fileobj=io.BytesIO(data)).extractall(dest, filter="data")
    else:
        shutil.copytree(os.path.join(ROOT, SKILL_NAME), out,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
    return out


def split_frontmatter(text: str) -> tuple[str, str]:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise ValueError("SKILL.md has no YAML frontmatter")
    return m.group(1), text[m.end():]


def parse_frontmatter(fm: str) -> dict:
    try:
        import yaml  # PyYAML, when available, is the stricter parser
        data = yaml.safe_load(fm)
        if not isinstance(data, dict):
            raise ValueError("frontmatter is not a mapping")
        return data
    except ImportError:
        out = {}
        for line in fm.splitlines():
            if line and not line.startswith(" ") and ":" in line:
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip().strip('"')
        return out


def frontmatter_keys_in_order(fm: str) -> list[tuple[str, str]]:
    """Top-level keys with their full raw text (continuation lines included), in source order."""
    items, cur = [], None
    for line in fm.splitlines(True):
        if line and not line[0].isspace() and re.match(r"^[A-Za-z][\w-]*:", line):
            cur = [line.split(":", 1)[0], line]
            items.append(cur)
        elif cur is not None:
            cur[1] += line
    return [(k, v) for k, v in items]


def transform(skill_dir: str, target: str) -> list[str]:
    """Apply one target's transformations in place. Returns a log of what changed."""
    log = []
    p = os.path.join(skill_dir, "SKILL.md")
    text = open(p, encoding="utf-8").read()
    fm, body = split_frontmatter(text)
    keep = TARGETS[target]["fields"]
    kept = []
    for k, raw in frontmatter_keys_in_order(fm):
        if k in keep:
            kept.append(raw)
        else:
            log.append(f"removed frontmatter field {k}")
    new = "---\n" + "".join(kept).rstrip("\n") + "\n---\n" + body
    if new != text:
        with open(p, "w", encoding="utf-8", newline="\n") as output:
            output.write(new)
    for d in COMPAT_STRIP_DIRS:
        if os.path.isdir(os.path.join(skill_dir, d)):
            shutil.rmtree(os.path.join(skill_dir, d))
            log.append(f"compatibility: removed {d}/ (development material inside the skill folder at this ref)")
    if not TARGETS[target]["agents"] and os.path.isdir(os.path.join(skill_dir, "agents")):
        shutil.rmtree(os.path.join(skill_dir, "agents"))
        log.append("removed agents/ (Codex and ChatGPT metadata)")
    return log


# --------------------------------------------------------------------------- archive

def files_of(skill_dir: str) -> list[str]:
    out = []
    for base, dirs, names in os.walk(skill_dir):
        dirs.sort()
        for n in sorted(names):
            out.append(os.path.relpath(os.path.join(base, n), skill_dir).replace(os.sep, "/"))
    return sorted(out)


def write_zip(skill_dir: str, dest: str) -> str:
    paths = files_of(skill_dir)
    dirs = sorted({SKILL_NAME + "/"} | {SKILL_NAME + "/" + "/".join(p.split("/")[:i]) + "/"
                                         for p in paths for i in range(1, p.count("/") + 1)})
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for d in dirs:
            zi = zipfile.ZipInfo(d, FIXED_TIME)
            zi.external_attr = (0o40755 << 16) | 0x10
            zi.create_system = 3
            z.writestr(zi, b"")
        for p in paths:
            zi = zipfile.ZipInfo(SKILL_NAME + "/" + p, FIXED_TIME)
            zi.external_attr = 0o100644 << 16
            zi.create_system = 3
            zi.compress_type = zipfile.ZIP_DEFLATED
            with open(os.path.join(skill_dir, p), "rb") as fh:
                z.writestr(zi, fh.read(), compresslevel=9)
    return hashlib.sha256(open(dest, "rb").read()).hexdigest()


# --------------------------------------------------------------------------- validation

def referenced_paths(text: str) -> set[str]:
    return set(re.findall(r"(?<![\w/.-])((?:references|assets|agents)/[\w./-]+\.\w+)", text))


def validate_archive(path: str, target: str, required: list[str] | None = None) -> dict:
    """required: runtime files that must be present. Defaults to the current candidate's list; the native
    package step passes the files of the candidate's own source tree, so an older candidate (D has no
    references/preview.md) is checked against itself and never against E's layout."""
    problems, notes = [], []
    required = REQUIRED if required is None else required
    with zipfile.ZipFile(path) as z:
        bad = z.testzip()
        if bad:
            problems.append(f"corrupt entry {bad}")
        names = z.namelist()
        infos = z.infolist()
        tops = {n.split("/")[0] for n in names}
        if tops != {SKILL_NAME}:
            problems.append(f"archive root must be exactly {SKILL_NAME}/, found {sorted(tops)}")
        files = [n[len(SKILL_NAME) + 1:] for n in names if not n.endswith("/") and n.startswith(SKILL_NAME + "/")]
        outside = [n for n in names if not n.startswith(SKILL_NAME + "/")]
        for n in outside:
            problems.append(f"unexpected file outside the skill folder {n}")
        if names != sorted(names, key=lambda n: (not n.endswith("/"), n)) and sorted(names) != names:
            notes.append("entry order is directories first, then files, each sorted")
        for i in infos:
            if i.date_time != FIXED_TIME:
                problems.append(f"timestamp not normalised: {i.filename}")
            mode = (i.external_attr >> 16) & 0o7777
            if mode not in (0o644, 0o755):
                problems.append(f"permissions not normalised: {i.filename} {oct(mode)}")
        contents = {f: z.read(SKILL_NAME + "/" + f) for f in files}
    for r in required:
        if r not in files:
            problems.append(f"missing runtime file {r}")
    for f in files:
        if f.split("/")[0] not in RUNTIME_TOP:
            problems.append(f"unexpected file {f}")
        if FORBIDDEN_PARTS.search(f):
            problems.append(f"development, evaluation or hidden file {f}")
        if SECRET_RE.search(contents[f].decode("utf-8", "replace")):
            problems.append(f"possible secret in {f}")
        if b"holdout" in contents[f].lower() or b"benchmark_" in contents[f]:
            problems.append(f"benchmark or holdout reference in {f}")
    skill = contents.get("SKILL.md", b"").decode("utf-8")
    try:
        fm_text, body = split_frontmatter(skill)
        fm = parse_frontmatter(fm_text)
    except Exception as e:  # noqa: BLE001
        return {"target": target, "file": os.path.basename(path), "problems": problems + [f"frontmatter: {e}"], "notes": notes}
    allowed = set(TARGETS[target]["fields"])
    for k in fm:
        if k not in allowed:
            problems.append(f"frontmatter field {k} not accepted for {target}")
    name, desc = fm.get("name"), fm.get("description")
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name or "") or len(name) > 64:
        problems.append(f"invalid name {name!r}")
    elif name != SKILL_NAME:
        problems.append(f"name {name!r} does not match folder {SKILL_NAME}")
    if not isinstance(desc, str) or not desc.strip() or len(desc) > 1024:
        problems.append("description missing or over 1024 characters")
    for f, data in contents.items():
        if f.endswith(".md"):
            for ref in referenced_paths(data.decode("utf-8", "replace")):
                if ref not in files and not any(x in ref for x in ("FOLDER", "SKILL_FOLDER")):
                    problems.append(f"{f} references missing file {ref}")
    if "agents/openai.yaml" in files:
        import yaml
        oy = yaml.safe_load(contents["agents/openai.yaml"]) or {}
        for k, v in oy.items():
            if k not in OPENAI_DOCUMENTED:
                notes.append(f"agents/openai.yaml key {k} is not in the Codex documentation read on 2026-12-31 (kept, unverified)")
            elif isinstance(v, dict) and OPENAI_DOCUMENTED[k] is not None:
                for kk in v:
                    if kk not in OPENAI_DOCUMENTED[k]:
                        notes.append(f"agents/openai.yaml key {k}.{kk} is not documented (kept, unverified)")
        for icon in ((oy.get("interface") or {}).get("icon_small"), (oy.get("interface") or {}).get("icon_large")):
            if icon and icon not in files:
                problems.append(f"agents/openai.yaml icon {icon} missing")
    lines = skill.count("\n")
    if lines > 500:
        problems.append(f"SKILL.md has {lines} lines (spec recommends under 500)")
    return {"target": target, "file": os.path.basename(path), "files": len(files), "problems": problems, "notes": notes,
            "frontmatter_fields": sorted(fm), "skill_md_bytes": len(skill.encode()), "description_chars": len(desc or "")}


# --------------------------------------------------------------------------- main

def build_all(out_dir: str, ref: str | None) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    result = {}
    for target, spec in TARGETS.items():
        with tempfile.TemporaryDirectory() as tmp:
            sd = export(ref, tmp)
            log = transform(sd, target)
            dest = os.path.join(out_dir, spec["file"])
            sha = write_zip(sd, dest)
        v = validate_archive(dest, target)
        result[target] = {"file": spec["file"], "sha256": sha, "bytes": os.path.getsize(dest), "transformations": log, **v}
    return result


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--ref", default=None)
    ap.add_argument("--check-reproducible", action="store_true")
    a = ap.parse_args(argv)
    res = build_all(a.out, a.ref)
    manifest = {"source": a.ref or "working tree", "commit": subprocess.run(["git", "-C", ROOT, "rev-parse", a.ref or "HEAD"],
                capture_output=True, text=True).stdout.strip(), "targets": res}
    if a.check_reproducible:
        with tempfile.TemporaryDirectory() as t2:
            res2 = build_all(t2, a.ref)
        manifest["reproducible"] = {t: res[t]["sha256"] == res2[t]["sha256"] for t in res}
    with open(os.path.join(a.out, "DISTRIBUTION_MANIFEST.json"), "w") as fh:
        json.dump(manifest, fh, indent=1)
        fh.write("\n")
    with open(os.path.join(a.out, "SHA256SUMS"), "w") as fh:
        for t in res.values():
            fh.write(f"{t['sha256']}  {t['file']}\n")
    ok = all(not t["problems"] for t in res.values()) and all((manifest.get("reproducible") or {True: True}).values())
    for t, r in res.items():
        print(f"{r['file']:38} {r['sha256'][:16]} {r.get('files', 0):3} files  problems={len(r['problems'])}  {'; '.join(r['transformations'])}")
        for p in r["problems"]:
            print("   PROBLEM", p)
    if "reproducible" in manifest:
        print("reproducible:", manifest["reproducible"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
