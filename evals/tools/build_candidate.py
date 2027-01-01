"""Package any candidate folder into the five targets, with the same rules as build_packages.py. Installs nothing.

  python evals/tools/build_candidate.py SKILL_FOLDER NEW_OUTPUT_FOLDER
"""
import json
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE / "tools"), str(HERE / "runners")]
import build_packages as bp
import packages


def build(source, out):
    source, out = Path(source), Path(out)
    out.mkdir(parents=True, exist_ok=False)
    files = packages.tree_manifest(str(source))
    record = {"source": files, "source_hash": packages.manifest_hash(files), "targets": {}}
    for target, spec in bp.TARGETS.items():
        path = out / spec["file"]
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / bp.SKILL_NAME
            shutil.copytree(source, copy)
            changes = bp.transform(str(copy), target)
            sha = bp.write_zip(str(copy), str(path))
        runtime = packages.zip_manifest(str(path))
        kept = packages.instruction_preservation(files, (source / "SKILL.md").read_text(encoding="utf8"), runtime, str(path), changes)
        problems = bp.validate_archive(str(path), target)["problems"] + kept["problems"]
        if problems:
            raise ValueError((target, problems))
        record["targets"][target] = dict(file=path.name, sha256=sha, files=runtime, body=kept["skill_body_sha256"], changes=changes)
    (out / "manifest.json").write_bytes((json.dumps(record, indent=2, sort_keys=True) + "\n").encode())
    return record


if __name__ == "__main__":
    for target, r in build(*sys.argv[1:3])["targets"].items():
        print(r["sha256"], r["file"])
