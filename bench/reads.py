#!/usr/bin/env python3
"""What the method's agents open before they judge or write, measured from Claude Code transcripts.

Zero-cost and deterministic: stdlib only, no LLM, no network; it only reads the transcripts.

    python3 bench/reads.py ~/.claude/projects/<escaped-project-path>... [--json]

Layout read: `<dir>/<session>/subagents/agent-<id>.jsonl` + `agent-<id>.meta.json` (one per
dispatch). For each builder, slice reviewer and release reviewer: whether one of its tool calls
names the project's conventions skill (the `Skill` tool, or a path under
`.claude/skills/conventions/`) and whether one names the review table; its seconds from first to
last line and its tool calls. A call that writes (`Write`, `Edit`, the body of a shell here-document)
opens nothing and is not read. A count of opened files, not of rules applied: zero is the finding.
"""
import argparse
import glob
import json
import os
import re
import sys
from datetime import datetime
from statistics import median

SKILL = re.compile(r"skills/conventions(/|\b)")
WRITES = ("Write", "Edit", "NotebookEdit")
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1.*?^\s*\2\s*$", re.S | re.M)
TABLE = "review-table"
ROLES = ("builder", "reviewer: slice", "reviewer: release")


def role(agent_type, prompt):
    """The row a dispatch counts under, or None when it is no builder or reviewer of the method."""
    kind = (agent_type or "").split(":")[-1]
    if not kind.startswith("mismagent-"):
        return None
    if kind.endswith("builder"):
        return ROLES[0]
    if kind.endswith("reviewer"):
        return ROLES[2] if re.search(r"MODE:\s*release", prompt or "") else ROLES[1]
    return None


def text_of(content):
    if isinstance(content, str):
        return content
    return " ".join(x.get("text", "") for x in content or [] if isinstance(x, dict))


def seconds(first, last):
    try:
        at = [datetime.fromisoformat(t.replace("Z", "+00:00")) for t in (first, last)]
    except (AttributeError, ValueError):
        return 0
    return int((at[1] - at[0]).total_seconds())


def run(path):
    """One dispatch: {role, skill, table, seconds, calls}, or None (not the method's, or no tool call)."""
    agent_type, prompt, first, last, calls, skill, table = None, None, None, None, 0, False, False
    meta = path[:-len(".jsonl")] + ".meta.json"
    try:
        with open(meta, encoding="utf-8") as f:
            agent_type = json.load(f).get("agentType")
    except (OSError, ValueError):
        pass
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            first, last = first or d.get("timestamp"), d.get("timestamp") or last
            message = d.get("message") or {}
            if d.get("type") == "user" and prompt is None:
                prompt = text_of(message.get("content"))
            if d.get("type") != "assistant":
                continue
            for x in message.get("content") or []:
                if not isinstance(x, dict) or x.get("type") != "tool_use":
                    continue
                calls += 1
                given = x.get("input") or {}
                if x.get("name") in WRITES:
                    continue
                said = HEREDOC.sub("", str(given.get("command", ""))) if x.get("name") == "Bash" else json.dumps(given)
                skill = skill or bool(SKILL.search(said)) or (
                    x.get("name") == "Skill" and str(given.get("skill", "")).split(":")[-1] == "conventions")
                table = table or TABLE in said
    r = role(agent_type, prompt)
    if not r or not calls:
        return None
    return {"role": r, "skill": skill, "table": table, "seconds": seconds(first, last), "calls": calls}


def report(directory):
    """{role: {n, skill, table, seconds, calls}} of a project's transcripts: counts, then medians."""
    out = {}
    for path in sorted(glob.glob(os.path.join(directory, "*", "subagents", "*.jsonl"))):
        r = run(path)
        if r:
            out.setdefault(r["role"], []).append(r)
    return {k: {"n": len(v), "skill": sum(x["skill"] for x in v), "table": sum(x["table"] for x in v),
                "seconds": int(median(x["seconds"] for x in v)), "calls": int(median(x["calls"] for x in v))}
            for k, v in out.items()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dirs", nargs="+", help="~/.claude/projects/<escaped-project-path>")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    reports = {os.path.basename(os.path.normpath(d)): report(d) for d in a.dirs}
    if a.json:
        print(json.dumps(reports, indent=2))
        return 0
    print("| project | agent | n | opened the skill | opened the review table | median s | median tool calls |")
    print("|---|---|---|---|---|---|---|")
    for name, rep in reports.items():
        for r in ROLES:
            if r in rep:
                x = rep[r]
                print("| %s | %s | %d | %d | %d | %d | %d |" % (name, r, x["n"], x["skill"], x["table"],
                                                             x["seconds"], x["calls"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
