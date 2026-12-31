"""Build only local comparison artifacts. No host process or account access."""
import json
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE / "tools"), str(HERE / "runners")]
import build_packages as bp
import packages

OVERLAY = HERE / "native/phase2f1"
PLAN = json.loads((HERE / "native/native_plan.json").read_bytes())


def build(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    records = {}
    for key in ("D", "E", "D-meta", "E-meta", "G", "G2", "G3", "G4"):
        base = "D" if key.startswith("D") else "E"
        commit = PLAN["candidates"][base]["commit"]
        dest = out / "sources" / key
        dest.mkdir(parents=True)
        src = dest / "technical-prompt"
        exported = HERE.parent / "candidates" / base / "technical-prompt"
        if (exported.parent.parent / "CANDIDATES.json").is_file():
            shutil.copytree(exported, src)
        else:
            bp.export(commit, str(dest))
        if key not in ("D", "E"):
            shutil.copyfile(OVERLAY / "openai.yaml", src / "agents/openai.yaml")
        if key in ("G", "G2", "G3", "G4"):
            shutil.copyfile(OVERLAY / (key + ".md" if key != "G" else "SKILL.md"), src / "SKILL.md")
        files = packages.tree_manifest(str(src))
        records[key] = {"base": commit, "source": files,
                        "source_hash": packages.manifest_hash(files), "targets": {}}
        for target, spec in bp.TARGETS.items():
            if key not in ("G", "G2", "G3", "G4") and target != "codex":
                continue
            folder = out / key
            folder.mkdir(exist_ok=True)
            path = folder / spec["file"]
            with tempfile.TemporaryDirectory() as tmp:
                copy = Path(tmp) / "technical-prompt"
                shutil.copytree(src, copy)
                changes = bp.transform(str(copy), target)
                sha = bp.write_zip(str(copy), str(path))
                runtime = packages.zip_manifest(str(path))
                if runtime != packages.tree_manifest(str(copy)):
                    raise ValueError("archive drift")
            validation = bp.validate_archive(str(path), target, sorted(files) if target == "codex" else None)
            kept = packages.instruction_preservation(files, (src / "SKILL.md").read_text(encoding="utf8"),
                                                      runtime, str(path), changes)
            if validation["problems"] or kept["problems"]:
                raise ValueError((validation, kept))
            if key in ("D", "E") and sha != PLAN["packages"][key + "|codex"]["sha256"]:
                raise ValueError("untrusted base")
            records[key]["targets"][target] = dict(file=path.name, sha256=sha, files=runtime,
                                                    body=kept["skill_body_sha256"], changes=changes)
    for child, parent, delta in [("D-meta", "D", "agents/openai.yaml"),
                                 ("E-meta", "E", "agents/openai.yaml"), ("G", "E-meta", "SKILL.md"), ("G2", "G", "SKILL.md"),
                                 ("G3", "G2", "SKILL.md"), ("G4", "G3", "SKILL.md")]:
        a, b = records[child]["source"], records[parent]["source"]
        if a.keys() != b.keys() or {f for f in a if a[f] != b[f]} != {delta}:
            raise ValueError("unexpected runtime difference")
    (out / "conditions.json").write_bytes((json.dumps(records, indent=2, sort_keys=True) + "\n").encode())
    return records


if __name__ == "__main__":
    build(sys.argv[1])
