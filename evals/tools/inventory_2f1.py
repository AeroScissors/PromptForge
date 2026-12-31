"""Read-only skill inventory. No turn or thread methods."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
from threading import Timer
from build_2f1 import packages

NAME = "technical-prompt"
EXPECTED = dict(displayName="Universal Technical Prompt",
                shortDescription="Analyse, preview and implement a technical brief",
                defaultPrompt="Use $technical-prompt Analyse to show a preview of my idea and end with a copyable implementation prompt.")


def inventory(project, home):
    env = dict(os.environ, CODEX_HOME=str(home))
    for key in ("OPENAI_API_KEY", "CODEX_API_KEY"):
        env.pop(key, None)
    home.mkdir()
    requests = [
        dict(id=1, method="initialize", params=dict(clientInfo=dict(name="pf_test", version="1"))),
        dict(method="initialized"),
        dict(id=2, method="skills/list", params=dict(cwds=[str(project)], forceReload=True))]
    with tempfile.TemporaryFile() as err:
        proc = subprocess.Popen(["codex", "app-server"], cwd=project, env=env,
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err,
                                text=True, encoding="utf8")
        timer = Timer(45, proc.kill)
        timer.start()
        try:
            for req in requests:
                proc.stdin.write(json.dumps(req) + "\n")
                proc.stdin.flush()
                if "id" in req:
                    for line in proc.stdout:
                        msg = json.loads(line)
                        if msg.get("id") == req["id"]:
                            result = msg["result"]
                            break
                    else:
                        raise RuntimeError("inventory unavailable")
        finally:
            timer.cancel()
            proc.stdin.close()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            proc.stdout.close()
        err.seek(0)
        warnings = [x.split("invalid openai.yaml:")[-1].split(chr(34))[0].strip() if "invalid openai.yaml:" in x
                    else "metadata warning" for x in err.read().decode(errors="replace").splitlines()
                    if "openai.yaml" in x or "loader::metadata" in x]
    row, = result["data"]
    if Path(row["cwd"]).resolve() != project or row.get("errors"):
        raise ValueError("inventory errors or wrong cwd")
    skill, = [s for s in row["skills"] if s["name"] == NAME]
    root = project / ".agents/skills" / NAME
    iface = skill.get("interface") or {}
    icons = {k: bool(iface.get(k)) and Path(iface[k]).resolve() == root / "assets/icon.svg"
             and (root / "assets/icon.svg").is_file() for k in ("iconSmall", "iconLarge")}
    return dict(discovered=Path(skill["path"]).resolve() == root / "SKILL.md" and skill["scope"] == "repo",
                enabled=skill["enabled"], warnings=warnings, icons=icons,
                interface={k: iface.get(k) for k in EXPECTED},
                metadata_accepted=not warnings and all(icons.values()) and
                all(iface.get(k) == v for k, v in EXPECTED.items()))


def inspect(dist, dest):
    records = json.loads((dist / "conditions.json").read_bytes())
    results = {}
    for key, rec in records.items():
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            project = Path(tmp).resolve() / "repo"
            project.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=project, check=True)
            pkg = rec["targets"]["codex"]
            path = dist / key / pkg["file"]
            if packages.sha256_file(path) != pkg["sha256"]:
                raise ValueError("archive hash")
            with zipfile.ZipFile(path) as z:
                z.extractall(project / ".agents/skills", members=packages._safe_members(z))
            root = project / ".agents/skills" / NAME
            if packages.tree_manifest(str(root)) != pkg["files"]:
                raise ValueError("installed files")
            results[key] = dict(inventory(project, project.parent / "home"), installed=True, sha256=pkg["sha256"])
            print(key, results[key], flush=True)
    dest.write_text(json.dumps(results, indent=2), encoding="utf8")
    for k, r in results.items():
        if not (r["enabled"] and r["discovered"] and
                (any("unknown variant " + chr(96) + "api" in w for w in r["warnings"]) and not r["metadata_accepted"]
                 if k in ("D", "E") else r["metadata_accepted"])):
            raise ValueError(k)


if __name__ == "__main__":
    inspect(Path(sys.argv[1]), Path(sys.argv[2]))
