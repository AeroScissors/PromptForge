#!/usr/bin/env python3
"""Package the production skill and check that it is complete.

Usage: python3 evals/tools/package_skill.py OUT_DIR
Writes OUT_DIR/technical-prompt.zip and OUT_DIR/technical-prompt.skill (the same zip layout
that Anthropic's skill-creator packager produces: the skill folder at the archive root).
Only runtime files ship: SKILL.md, references/, assets/, agents/. Evaluation material lives in
evals/ at the repository root and is never included. Exits non-zero if a required file is missing
or if anything outside the allowed folders would ship.
"""
import hashlib
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKILL = os.path.join(ROOT, "technical-prompt")
REQUIRED = ["SKILL.md", "agents/openai.yaml", "assets/icon.svg", "assets/storyboard.html", "assets/game.html",
            "assets/diagram.html", "assets/ui.html", "references/ui-ux.md", "references/media.md",
            "references/games-3d.md", "references/systems.md", "references/preview.md"]
ALLOWED_TOP = {"SKILL.md", "agents", "assets", "references"}


def files():
    out = []
    for base, dirs, names in os.walk(SKILL):
        dirs[:] = sorted(d for d in dirs if d not in {"__pycache__", ".git"})
        for n in sorted(names):
            if n == ".DS_Store" or n.endswith(".pyc"):
                continue
            out.append(os.path.relpath(os.path.join(base, n), SKILL).replace(os.sep, "/"))
    return out


def check(paths):
    problems = [f"missing {r}" for r in REQUIRED if r not in paths]
    problems += [f"not a runtime file: {p}" for p in paths if p.split("/")[0] not in ALLOWED_TOP]
    return problems


def main(out_dir):
    paths = files()
    problems = check(paths)
    if problems:
        print("\n".join(problems))
        return 1
    os.makedirs(out_dir, exist_ok=True)
    for ext in ("zip", "skill"):
        dest = os.path.join(out_dir, f"technical-prompt.{ext}")
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
            for p in paths:
                z.write(os.path.join(SKILL, p), "technical-prompt/" + p)
        with zipfile.ZipFile(dest) as z:
            bad = z.testzip()
            names = [n[len("technical-prompt/"):] for n in z.namelist()]
        if bad or check(names):
            print("archive check failed", dest, bad)
            return 1
        print(dest, len(names), "files", hashlib.sha256(open(dest, "rb").read()).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "dist"))
