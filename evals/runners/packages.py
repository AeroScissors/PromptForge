"""Release-mode distributions for native runs (Phase 2.1.1).

The Phase 2.1 runners copied the canonical source folder into each run. The Codex package strips
argument-hint, so a Codex run tested different content from the file users get. Here every native run
installs the exact package a user of that host would install:

  1. resolve the candidate's frozen commit;
  2. build that host's package from the commit with the approved deterministic builder
     (evals/tools/build_packages.py), checked against the candidate's OWN runtime files;
  3. validate it, record its SHA-256 and the full runtime manifest (path, SHA-256, bytes);
  4. confirm the instructions are preserved: the SKILL.md body and every other kept file are byte-equal
     to the source at that commit, and every difference is a logged transformation;
  5. extract the verified archive into the run's project, refusing unsafe entries;
  6. confirm every installed file matches the manifest (nothing missing, extra or changed).

Source mode (the canonical folder, untransformed) remains available for diagnosis and is labelled
"source" in every record; release validation uses "package".
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
EVALS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(EVALS, "tools"))
import build_packages as bp  # noqa: E402

HOST_TARGET = {"claude-code": "claude-code", "codex": "codex"}
INSTALL_DIRS = {"claude-code": ".claude/skills/technical-prompt", "codex": ".agents/skills/technical-prompt"}


class DistributionError(RuntimeError):
    """A package, its record or an installation does not match what was verified."""


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_manifest(root: str) -> dict:
    out = {}
    for rel in bp.files_of(root):
        p = os.path.join(root, rel)
        out[rel] = {"sha256": sha256_file(p), "bytes": os.path.getsize(p)}
    return out


def manifest_hash(manifest: dict) -> str:
    return sha256_bytes(json.dumps(manifest, sort_keys=True).encode())


def zip_manifest(zip_path: str) -> dict:
    out = {}
    with zipfile.ZipFile(zip_path) as z:
        for i in z.infolist():
            if i.filename.endswith("/"):
                continue
            rel = i.filename[len(bp.SKILL_NAME) + 1:]
            data = z.read(i)
            out[rel] = {"sha256": sha256_bytes(data), "bytes": len(data)}
    return out


def resolve(ref: str) -> str:
    r = subprocess.run(["git", "-C", bp.ROOT, "rev-parse", "--verify", ref + "^{commit}"], capture_output=True, text=True)
    if r.returncode:
        raise DistributionError(f"cannot resolve candidate ref {ref}: {r.stderr.strip()}")
    return r.stdout.strip()


def _copy_source(source_dir: str, dest_root: str) -> str:
    out = os.path.join(dest_root, bp.SKILL_NAME)
    shutil.copytree(source_dir, out, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
    return out


def build_distribution(ref: str | None, host: str, out_dir: str, candidate: str | None = None,
                       source_dir: str | None = None, commit: str | None = None) -> dict:
    """Build, validate and record one host's package of the skill at ref. Returns the record.

    Without git (the portable Native Test Kit), pass source_dir (the candidate's exported skill folder) and
    the commit it was exported from; the builder is deterministic, so the package is byte-identical."""
    if host not in HOST_TARGET:
        raise DistributionError(f"unknown host {host}")
    target = HOST_TARGET[host]
    if source_dir is None:
        commit = resolve(ref)
    elif not commit:
        raise DistributionError("source_dir needs the commit it was exported from")
    os.makedirs(out_dir, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        src_root = os.path.join(tmp, "src")
        os.makedirs(src_root)
        src = bp.export(commit, src_root) if source_dir is None else _copy_source(source_dir, src_root)
        source_manifest = tree_manifest(src)
        source_skill = open(os.path.join(src, "SKILL.md"), encoding="utf-8").read()
        build_root = os.path.join(tmp, "build")
        os.makedirs(build_root)
        sd = bp.export(commit, build_root) if source_dir is None else _copy_source(source_dir, build_root)
        log = bp.transform(sd, target)
        built_manifest = tree_manifest(sd)
        dest = os.path.join(out_dir, bp.TARGETS[target]["file"])
        sha = bp.write_zip(sd, dest)
    # The candidate is checked against its own runtime files, never against another candidate's layout.
    required = sorted(f for f in built_manifest if f.split("/")[0] in bp.RUNTIME_TOP)
    v = bp.validate_archive(dest, target, required)
    runtime = zip_manifest(dest)
    problems = list(v["problems"])
    if runtime != built_manifest:
        problems.append("archive contents differ from the transformed tree")
    preservation = instruction_preservation(source_manifest, source_skill, runtime, dest, log)
    problems += preservation["problems"]
    rec = {"candidate": candidate, "ref": ref or commit, "commit": commit, "source": "git" if source_dir is None else "kit source folder", "host": host, "target": target,
           "file": os.path.basename(dest), "path": os.path.abspath(dest), "sha256": sha, "bytes": os.path.getsize(dest),
           "install_dir": INSTALL_DIRS[host], "runtime_manifest": runtime, "runtime_manifest_sha256": manifest_hash(runtime),
           "source_manifest_sha256": manifest_hash(source_manifest), "transformations": log,
           "preservation": {k: v2 for k, v2 in preservation.items() if k != "problems"},
           "validation": {"problems": problems, "notes": v.get("notes", []), "frontmatter_fields": v.get("frontmatter_fields")},
           "builder": "evals/tools/build_packages.py", "mode": "package"}
    if problems:
        raise DistributionError(f"{candidate or ref}/{host}: package failed validation: {problems}")
    return rec


def instruction_preservation(source_manifest: dict, source_skill: str, runtime: dict, zip_path: str, log: list[str]) -> dict:
    """Every runtime file must equal the source except SKILL.md frontmatter fields the target drops and
    files or folders whose removal is in the transformation log."""
    problems = []
    with zipfile.ZipFile(zip_path) as z:
        packaged_skill = z.read(bp.SKILL_NAME + "/SKILL.md").decode("utf-8")
    _, src_body = bp.split_frontmatter(source_skill)
    _, pkg_body = bp.split_frontmatter(packaged_skill)
    body_equal = src_body == pkg_body
    if not body_equal:
        problems.append("SKILL.md instructions (body) differ from the source commit")
    removed = sorted(set(source_manifest) - set(runtime))
    changed = sorted(f for f in runtime if f in source_manifest and runtime[f]["sha256"] != source_manifest[f]["sha256"])
    added = sorted(set(runtime) - set(source_manifest))
    for f in changed:
        if f != "SKILL.md":
            problems.append(f"{f} changed by packaging")
    for f in added:
        problems.append(f"{f} added by packaging")
    logged_dirs = [entry.split("removed ", 1)[1].split("/")[0] for entry in log if "removed " in entry and "/" in entry]
    for f in removed:
        if f.split("/")[0] not in logged_dirs:
            problems.append(f"{f} removed without a logged transformation")
    src_fm = dict(bp.frontmatter_keys_in_order(bp.split_frontmatter(source_skill)[0]))
    pkg_fm = dict(bp.frontmatter_keys_in_order(bp.split_frontmatter(packaged_skill)[0]))
    for k in pkg_fm:
        if (src_fm.get(k) or "").rstrip("\n") != pkg_fm[k].rstrip("\n"):
            problems.append(f"frontmatter field {k} altered")
    return {"skill_body_equal_to_source": body_equal, "skill_body_sha256": sha256_bytes(pkg_body.encode()),
            "frontmatter_fields_removed": sorted(set(src_fm) - set(pkg_fm)), "files_removed": removed,
            "files_changed": changed, "problems": problems}


def verify_package(record: dict, zip_path: str | None = None) -> None:
    zip_path = zip_path or record["path"]
    if not os.path.exists(zip_path):
        raise DistributionError(f"package missing: {zip_path}")
    got = sha256_file(zip_path)
    if got != record["sha256"]:
        raise DistributionError(f"package {os.path.basename(zip_path)} SHA-256 {got[:12]} does not match the record {record['sha256'][:12]}")
    if zip_manifest(zip_path) != record["runtime_manifest"]:
        raise DistributionError("package contents do not match the recorded runtime manifest")
    if manifest_hash(record["runtime_manifest"]) != record["runtime_manifest_sha256"]:
        raise DistributionError("runtime manifest was edited after it was recorded")


def _safe_members(z: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    out = []
    for i in z.infolist():
        name = i.filename
        if name.startswith("/") or "\\" in name or ".." in name.split("/") or not name.startswith(bp.SKILL_NAME + "/"):
            raise DistributionError(f"unsafe archive entry {name!r}")
        if stat.S_ISLNK(i.external_attr >> 16):
            raise DistributionError(f"symbolic link in archive: {name!r}")
        out.append(i)
    return out


def install_distribution(record: dict, project: str, host: str, zip_path: str | None = None) -> dict:
    """Extract the verified package into the project for this host and confirm the installed files."""
    if record.get("host") != host or record.get("target") != HOST_TARGET.get(host):
        raise DistributionError(f"distribution for {record.get('host')}/{record.get('target')} cannot be installed for host {host}")
    verify_package(record, zip_path)
    dst = os.path.join(project, INSTALL_DIRS[host])
    if os.path.exists(dst):
        raise DistributionError(f"refusing to install over existing {dst}")
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(zip_path or record["path"]) as z:
        for i in _safe_members(z):
            z.extract(i, tmp)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copytree(os.path.join(tmp, bp.SKILL_NAME), dst)
    problems = verify_installed(record, project, host)
    if problems:
        raise DistributionError("installed files do not match the distribution: " + "; ".join(problems))
    return {"mode": "package", "host": host, "installed": INSTALL_DIRS[host], "candidate": record.get("candidate"),
            "commit": record["commit"], "distribution_file": record["file"], "distribution_sha256": record["sha256"],
            "runtime_manifest_sha256": record["runtime_manifest_sha256"], "installed_files": len(record["runtime_manifest"])}


def verify_installed(record: dict, project: str, host: str) -> list[str]:
    root = os.path.join(project, INSTALL_DIRS[host])
    if not os.path.isdir(root):
        return [f"{INSTALL_DIRS[host]} is not installed"]
    got = tree_manifest(root)
    want = record["runtime_manifest"]
    problems = [f"missing runtime file {f}" for f in sorted(set(want) - set(got))]
    problems += [f"unexpected file {f}" for f in sorted(set(got) - set(want))]
    problems += [f"changed file {f}" for f in sorted(set(want) & set(got)) if want[f]["sha256"] != got[f]["sha256"]]
    return problems


def build_all(work: str, lock: dict, hosts: list[str], candidates: list[str] | None = None, from_kit: bool = False) -> dict:
    """Build every (candidate, host) package for the lock's git-pinned conditions and write
    work/keys/distributions.json. A condition without a skill (A) gets no package."""
    out = {}
    for name, cond in sorted(lock["conditions"].items()):
        if candidates and name not in candidates:
            continue
        if not cond.get("commit") or cond.get("ref") == "WORKTREE" or not cond.get("skill"):
            continue
        for host in hosts:
            if from_kit:
                rec = build_distribution(None, host, os.path.join(work, "dist", name, host), candidate=name,
                                         source_dir=cond["skill"], commit=cond["commit"])
            else:
                rec = build_distribution(cond["commit"], host, os.path.join(work, "dist", name, host), candidate=name)
            out[f"{name}|{host}"] = rec
    path = os.path.join(work, "keys", "distributions.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, sort_keys=True)
        fh.write("\n")
    return out


def load_all(work: str) -> dict:
    p = os.path.join(work, "keys", "distributions.json")
    if not os.path.exists(p):
        return {}
    return json.load(open(p, encoding="utf-8"))
