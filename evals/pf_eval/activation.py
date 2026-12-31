"""Simulated skill routing.

This is NOT native activation. A model is shown a skill listing (name + description,
or names only) and a batch of user messages, and asked which skill, if any, it would
load for each message. It estimates how a description reads to a router; native
activation must be measured in each host (see evals/runners/).
"""
from __future__ import annotations

import json
import os
import random
import re

from .harness import load_jsonl, write_json

DECOYS = [
    ("frontend-design", "Guidance for distinctive, intentional visual design when building new UI or restyling existing UI. Use when the user asks to build or style web components, pages or apps."),
    ("code-review", "Review the current diff or a pull request for correctness bugs and report findings."),
    ("simplify", "Review changed code for reuse, simplification and efficiency, then apply the fixes."),
    ("pdf", "Read, create, merge, split and fill PDF files. Use whenever a PDF is involved."),
    ("xlsx", "Create, read and edit spreadsheets (.xlsx, .csv). Use when a spreadsheet is the input or output."),
    ("docx", "Create, read and edit Word documents."),
    ("canvas-design", "Create original visual art as .png or .pdf posters and static designs."),
    ("webapp-testing", "Test local web applications with a headless browser: screenshots, console logs, UI checks."),
    ("skill-creator", "Create new skills, modify existing skills and measure skill performance with evals."),
    ("copywriting", "Draft and edit marketing copy, emails and posts in the user's voice."),
    ("ux-research", "Plan, conduct and synthesize user research: interviews, surveys, usability tests."),
    ("claude-api", "Reference for building applications with the Claude API and SDKs, including prompt caching and tool use."),
]

ROUTER_INSTRUCTIONS = """You are the skill router of an AI assistant. For each user message below, decide which ONE of the
listed skills the assistant should load before answering, or "none" if no listed skill fits better than
answering directly. Load a skill only when its listing says it is meant for that kind of request.
Judge each message on its own; there is no conversation history.

Skills:
{listing}

Messages:
{messages}

Write your answer as a JSON object mapping each message id to a skill name or "none", and nothing else,
to {out}. Then finish with one line: saved."""


def description(skill_md_path: str) -> str:
    text = open(skill_md_path, encoding="utf-8").read()
    m = re.search(r"^---\n(.*?)\n---", text, re.S)
    if not m:
        raise SystemExit("no front matter")
    fm = m.group(1)
    d = re.search(r"^description:\s*(.*?)(?=^\w[\w-]*:|\Z)", fm, re.S | re.M)
    val = d.group(1).strip()
    if val.startswith(("'", '"')) and val.endswith(val[0]):
        val = val[1:-1]
    return re.sub(r"\s+", " ", val)


def prepare(queries_path: str, variants: dict[str, str | None], out_dir: str, batch_size: int = 15, seed: int = 11) -> dict:
    """variants: {variant_name: description text, or None for a names-only listing}."""
    if os.path.basename(os.path.dirname(os.path.abspath(queries_path))) == "holdout" and not os.environ.get("PF_ALLOW_HOLDOUT"):
        raise SystemExit("refusing to use the sealed activation holdout without PF_ALLOW_HOLDOUT=1")
    qs = load_jsonl(queries_path)
    plan = {}
    for vi, (name, desc) in enumerate(sorted(variants.items())):
        rnd = random.Random(seed + vi)
        skills = DECOYS + [("technical-prompt", desc)]
        rnd.shuffle(skills)
        if desc is None:
            listing = "\n".join(f"- {n}" for n, _ in skills)
        else:
            listing = "\n".join(f"- {n}: {d}" for n, d in skills)
        order = qs[:]
        rnd.shuffle(order)
        for b in range(0, len(order), batch_size):
            chunk = order[b:b + batch_size]
            bid = f"{name}_b{b // batch_size + 1}"
            key = {f"M{i + 1:02d}": q["id"] for i, q in enumerate(chunk)}
            msgs = "\n".join(f"{mid}: {json.dumps(q['query'], ensure_ascii=False)}" for mid, q in zip(key, chunk))
            out = os.path.join(out_dir, "answers", bid + ".json")
            task = ROUTER_INSTRUCTIONS.format(listing=listing, messages=msgs, out=out)
            os.makedirs(os.path.join(out_dir, "tasks"), exist_ok=True)
            open(os.path.join(out_dir, "tasks", bid + ".md"), "w").write(task)
            plan[bid] = {"variant": name, "key": key}
    write_json(os.path.join(out_dir, "key.json"), plan)
    return plan


def score(queries_path: str, out_dir: str) -> dict:
    truth = {q["id"]: q for q in load_jsonl(queries_path)}
    plan = json.load(open(os.path.join(out_dir, "key.json")))
    per_variant: dict[str, dict] = {}
    for bid, info in plan.items():
        p = os.path.join(out_dir, "answers", bid + ".json")
        ans = json.load(open(p)) if os.path.exists(p) else {}
        v = per_variant.setdefault(info["variant"], {"tp": 0, "fn": 0, "fp": 0, "tn": 0, "missing": 0, "errors": []})
        for mid, qid in info["key"].items():
            if mid not in ans:
                v["missing"] += 1
                continue
            fired = str(ans[mid]).strip().lower() == "technical-prompt"
            want = truth[qid]["should_trigger"]
            k = ("tp" if fired else "fn") if want else ("fp" if fired else "tn")
            v[k] += 1
            if k in ("fn", "fp"):
                v["errors"].append({"id": qid, "kind": k, "routed_to": ans[mid]})
    for v in per_variant.values():
        pos, neg = v["tp"] + v["fn"], v["fp"] + v["tn"]
        v["recall"] = round(v["tp"] / pos, 3) if pos else None
        v["false_activation_rate"] = round(v["fp"] / neg, 3) if neg else None
        v["precision"] = round(v["tp"] / (v["tp"] + v["fp"]), 3) if (v["tp"] + v["fp"]) else None
    write_json(os.path.join(out_dir, "scores.json"), per_variant)
    return per_variant
