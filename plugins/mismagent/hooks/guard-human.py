#!/usr/bin/env python3
"""PreToolUse(Edit|Write|MultiEdit|NotebookEdit and Serena's writing tools) guard: the builder, the reviewer and the architect
never write the human's files — the requirements (REQUISITI*.md, requirements*.md, any case),
.mismagent/examples/ (and the old single .mismagent/examples.md), the artboards (.mismagent/design/) and the conventions skill (.claude/skills/conventions/). A doubt becomes a
Question in the slice file; a convention, a line in .mismagent/conventions-proposals.md. The curator
writes the conventions skill from the landed code (the human reads it after), and nothing else of
theirs. Main-session calls pass untouched. A courtesy like guard-git.py: it reads the tool's path, not what a Bash command writes.
"""
import fnmatch
import json
import os
import sys

CURATOR, SKILL_DIR = "mismagent-curator", ".claude/skills/conventions/"
GUARDED = ("mismagent-builder", "mismagent-reviewer", "mismagent-architect", CURATOR)
HUMAN_NAMES = ("requisiti*.md", "requirements*.md")
HUMAN_SUFFIX = ".mismagent/examples.md"
HUMAN_DIRS = (".mismagent/examples/", ".mismagent/design/", ".claude/skills/conventions/")


def human_file(path):
    norm = path.replace("\\", "/")
    base = os.path.basename(norm).lower()
    if any(fnmatch.fnmatchcase(base, pattern) for pattern in HUMAN_NAMES):
        return True
    return (norm == HUMAN_SUFFIX or norm.endswith("/" + HUMAN_SUFFIX)
            or any(norm.startswith(d) or "/" + d in norm for d in HUMAN_DIRS))


try:
    event = json.load(sys.stdin)
except ValueError:
    sys.exit(0)
agent = event.get("agent_type") or ""  # absent in the main session
if agent.split(":")[-1] not in GUARDED:  # tolerate a plugin-namespaced type
    sys.exit(0)
tool_input = event.get("tool_input") or {}
path = tool_input.get("file_path") or tool_input.get("notebook_path") or tool_input.get("relative_path") or ""


def in_skill(p):
    p = p.replace("\\", "/")
    return p.startswith(SKILL_DIR) or "/" + SKILL_DIR in p


# where the path leads, not how it is written: `..` out of the skill, or a link in it, is no skill file
at = os.path.join(event.get("cwd") or os.getcwd(), path)
curating = agent.split(":")[-1] == CURATOR and bool(path) and in_skill(os.path.normpath(at)) and in_skill(
    os.path.realpath(at)) and not human_file(os.path.normpath(at).replace(SKILL_DIR, "", 1))
if path and (human_file(path) or human_file(os.path.normpath(at))) and not curating:
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": (
            "%s is denied to %s: these files belong to the human. Write a Question in the slice "
            "file instead (a convention: a line in .mismagent/conventions-proposals.md)." % (path, agent)),
    }}))
sys.exit(0)
