#!/usr/bin/env python3
"""Native OpenAI Codex CLI runner (prepared in Phase 2, NOT executed in Phase 2).

Installs the condition's skill into <run>/project/.agents/skills/technical-prompt (ignored by the
grader), then runs one `codex exec` per run in the project folder with a workspace-write sandbox,
JSONL events to <run>/out/codex.jsonl and the final message to <run>/out/reply.md.

Flags follow the Codex non-interactive docs (learn.chatgpt.com/docs/non-interactive-mode, stored
copy 2026-12-30): --json, --sandbox workspace-write, --skip-git-repo-check, --ephemeral,
-o/--output-last-message. Verify on your version with `codex exec --help` before executing,
and check that repository-level skills in .agents/skills are discovered when exec runs outside
a git repository (the docs read for Phase 2 do not say; add `git init` per run if needed).
Codex CLI 0.176+ lists skills by name and location only by default, so implicit activation in
this runner tests the names-only listing unless you change that setting.

Usage: python3 evals/runners/codex.py --work W --label L [--execute]
"""
import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claude_code import message_for  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--execute", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from pf_eval import harness
    import run as runmod
    cases = harness.load_cases(runmod.CASE_FILES)
    lock = json.load(open(os.path.join(a.work, "keys", "lock.json")))
    manifest = json.load(open(os.path.join(a.work, "keys", f"manifest_{a.label}.json")))
    lines = ["#!/usr/bin/env bash", "set -u"]
    for m in manifest:
        meta = json.load(open(os.path.join(a.work, "keys", m["run_id"] + ".json")))
        cond = lock["conditions"][meta["condition"]]
        run_dir = os.path.join(a.work, "runs", m["run_id"])
        project = os.path.join(run_dir, "project")
        if cond.get("skill"):
            dst = os.path.join(project, ".agents", "skills", "technical-prompt")
            if not os.path.exists(dst):
                shutil.copytree(cond["skill"], dst)
        msg = message_for(cases[meta["case"]], bool(cond.get("skill")))
        if cond.get("skill"):
            msg = msg.replace("/technical-prompt", "$technical-prompt", 1)
        out = os.path.join(run_dir, "out")
        lines.append(f"(cd {shlex.quote(project)} && TMPDIR={shlex.quote(os.path.join(run_dir, 'scratch'))} codex exec "
                     f"--json --sandbox workspace-write --skip-git-repo-check --ephemeral "
                     f"-o {shlex.quote(os.path.join(out, 'reply.md'))} {shlex.quote(msg)} > {shlex.quote(os.path.join(out, 'codex.jsonl'))})")
    script = os.path.join(a.work, f"native_codex_{a.label}.sh")
    open(script, "w").write("\n".join(lines) + "\n")
    os.chmod(script, 0o755)
    print(f"wrote {script} ({len(manifest)} runs)")
    if a.execute:
        subprocess.run(["bash", script], check=False)


if __name__ == "__main__":
    main()
