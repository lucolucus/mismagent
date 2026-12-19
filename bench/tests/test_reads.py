"""Unit tests for bench/reads.py on small synthetic transcripts in temp dirs (never real ones)."""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import reads  # noqa: E402


def call(name, **given):
    return {"type": "tool_use", "name": name, "input": given}


class Reads(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="reads-test-")
        self.n = 0

    def agent(self, agent_type, prompt, calls, start="2026-01-01T10:00:00.000Z", end="2026-01-01T10:00:30.000Z"):
        self.n += 1
        sub = os.path.join(self.dir, "s1", "subagents")
        os.makedirs(sub, exist_ok=True)
        base = os.path.join(sub, "agent-%d" % self.n)
        with open(base + ".meta.json", "w", encoding="utf-8") as f:
            json.dump({"agentType": agent_type}, f)
        lines = [{"type": "user", "timestamp": start, "message": {"content": prompt}}]
        lines += [{"type": "assistant", "timestamp": end, "message": {"content": [c]}} for c in calls]
        with open(base + ".jsonl", "w", encoding="utf-8") as f:
            f.write("not json\n" + "\n".join(json.dumps(x) for x in lines) + "\n")

    def test_a_slice_reviewer_that_opened_nothing_and_one_that_read_a_topic(self):
        self.agent("mismagent:mismagent-reviewer", "MODE: slice", [call("Bash", command="git diff a..b")])
        self.agent("mismagent:mismagent-reviewer", "MODE: slice", [
            call("Read", file_path="/p/.claude/skills/conventions/references/errors.md"),
            call("Bash", command="cat /plugin/skills/craft/references/review-table.md"), call("Bash", command="ls")],
            end="2026-01-01T10:01:30.000Z")
        r = reads.report(self.dir)["reviewer: slice"]
        self.assertEqual(r, {"n": 2, "skill": 1, "table": 1, "seconds": 60, "calls": 2})

    def test_roles_are_told_apart_and_other_agents_left_out(self):
        self.agent("mismagent:mismagent-builder", "Build the slice", [call("Skill", skill="conventions")])
        self.agent("mismagent:mismagent-builder", "Build", [call("Skill", skill="mismagent:craft")])
        self.agent("mismagent:mismagent-reviewer", "MODE: release\nRelease: R0", [call("Bash", command="ls")])
        self.agent("mismagent:mismagent-architect", "MODE: skeleton", [call("Bash", command="ls")])
        self.agent("other-reviewer", "MODE: slice", [call("Bash", command="ls")])  # another plugin's
        self.agent("mismagent:mismagent-reviewer", "MODE: slice", [])  # no tool call: a dispatch that never ran
        rep = reads.report(self.dir)
        self.assertEqual(sorted(rep), ["builder", "reviewer: release"])
        self.assertEqual((rep["builder"]["n"], rep["builder"]["skill"]), (2, 1))
        self.assertEqual(rep["reviewer: release"]["skill"], 0)

    def test_a_path_written_is_not_a_file_opened(self):
        topic = ".claude/skills/conventions/references/errors.md"
        self.agent("mismagent:mismagent-reviewer", "MODE: slice", [
            call("Write", file_path="/p/review.md", content="see %s and review-table.md" % topic),
            call("Bash", command="cat > draft.md <<'EOF'\nread %s, review-table\nEOF\ngit status" % topic)])
        self.assertEqual(reads.report(self.dir)["reviewer: slice"], {"n": 1, "skill": 0, "table": 0, "seconds": 30, "calls": 2})
        self.agent("mismagent:mismagent-reviewer", "MODE: slice", [
            call("Bash", command="cat > d.md <<EOF\nx\nEOF\ncat %s" % topic)])
        self.assertEqual(reads.report(self.dir)["reviewer: slice"]["skill"], 1)

    def test_the_table_printed(self):
        self.agent("mismagent:mismagent-reviewer", "MODE: slice", [call("Bash", command="git diff")])
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(reads.main([self.dir]), 0)
        self.assertIn("| %s | reviewer: slice | 1 | 0 | 0 | 30 | 1 |" % os.path.basename(self.dir), out.getvalue())


if __name__ == "__main__":
    unittest.main()
