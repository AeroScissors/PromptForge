# Offline agent runner (used in Phase 2)

Any agent that can read a file, use a shell and write files can execute prepared runs.
Phase 2 used general-purpose subagents of the same model inside a Claude Duet cloud session.
This is a **simulation of skill use**, not native activation: the brief tells the agent that the
skill is installed and activated, and the agent reads SKILL.md itself.

1. `python3 evals/run.py freeze --work W`
2. `python3 evals/run.py prepare --work W --plan plan.json --label L`
3. For each entry of `W/keys/manifest_L.json`, start one fresh agent (no shared context) with exactly:
   `Read <task path> and do what it says.`
   Nothing else goes in the agent's prompt: no condition name, no case id, no grading criteria.
4. `python3 evals/run.py grade --work W --label L --out results/L`

Rules that keep runs comparable:
- one run per agent, never several cases in one context;
- the agent must not see W/keys, W/evidence, other runs, the cases, fixtures' ground truth or this repository;
- record the agent's model and the date in the results folder (`meta.json`);
- an agent that does not write `out/reply.md` produces an `incomplete` run, which is reported, not retried silently.
