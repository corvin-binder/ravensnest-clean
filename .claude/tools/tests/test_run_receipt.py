#!/usr/bin/env python3
"""Tests for the run receipt hook (.claude/hooks/run_receipt.py)."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hooks"))
import run_receipt as rr  # noqa: E402


def sh(root, *cmd):
    subprocess.run(cmd, cwd=root, check=True, capture_output=True)


class RunReceipt(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve() / "repo"
        self.folder = Path(self.tmp.name) / "ledgers"
        (self.root / "daily_logs").mkdir(parents=True)
        (self.root / "content" / "wisdom").mkdir(parents=True)
        (self.root / "daily_logs" / "d.md").write_text("old\n")
        (self.root / "content" / "wisdom" / "w.md").write_text("w\n")
        (self.root / "now.md").write_text("now\n")
        sh(self.root, "git", "init", "-q")
        sh(self.root, "git", "-c", "user.email=a@b", "-c", "user.name=t", "add", "-A")
        sh(self.root, "git", "-c", "user.email=a@b", "-c", "user.name=t", "commit", "-qm", "init")

    def tearDown(self):
        self.tmp.cleanup()

    def bash(self, command, run, tid="t1"):
        data = {"session_id": "s1", "tool_name": "Bash", "tool_use_id": tid, "cwd": str(self.root),
                "tool_input": {"command": command}}
        rr.on_pre(data, self.folder, self.root)
        run()
        rr.on_post(data, self.folder, self.root)

    def test_bash_writes_reads_commits_and_google(self):
        rr.on_prompt({"session_id": "s1"}, self.folder)
        self.bash("cat daily_logs/d.md now.md | head -3; sed -n 1,2p content/wisdom/w.md",
                  lambda: None)
        self.bash("cat >> daily_logs/d.md <<'EOF'\nnew\nEOF",
                  lambda: open(self.root / "daily_logs" / "d.md", "a").write("new\n"), "t2")

        def commit():
            (self.root / "content" / "wisdom" / "w.md").write_text("changed\n")
            sh(self.root, "git", "-c", "user.email=a@b", "-c", "user.name=t", "commit", "-qam", "x")
        self.bash("python3 - <<'E'\n...\nE\ngit commit -qam x", commit, "t3")
        self.bash("python3 .claude/tools/google_workspace.py tasks update \"X\" --notes y", lambda: None, "t4")
        rr.on_post({"session_id": "s1", "tool_name": "Edit", "cwd": str(self.root),
                    "tool_input": {"file_path": str(self.root / ".claude" / "hooks" / "h.py")}}, self.folder, self.root)
        rr.on_post({"session_id": "s1", "tool_name": "mcp__workspace-mcp__manage_event", "tool_input": {}},
                   self.folder, self.root)
        led = rr.ledger("s1", self.folder)
        self.assertEqual(sorted(led["read"]), ["content/wisdom/w.md", "daily_logs/d.md", "now.md"])
        self.assertEqual(sorted(led["wrote"]), [".claude/hooks/h.py", "content/wisdom/w.md", "daily_logs/d.md"])
        self.assertEqual((led["commits"], led["google"]), (1, 2))
        self.assertEqual(rr.line(led, ["Opus · medium effort"], 72),
                         "Opus · medium effort · 72s\nread 3 files\nwrote 1 log file\nwrote 1 self-model file\n"
                         "wrote 1 harness file\n2 Google edits")

    def test_scratch_files_outside_the_repo_and_heredoc_bodies_do_not_count(self):
        rr.on_prompt({"session_id": "s1"}, self.folder)
        self.bash("cat > /tmp/x.txt <<'EOF'\ncat now.md\nEOF", lambda: None)
        led = rr.ledger("s1", self.folder)
        self.assertEqual((led["read"], led["wrote"]), ([], []))
        self.assertEqual(rr.line(led, [], 5), "5s\nread 0 files\nnothing written")

    def test_tiers_and_merge(self):
        self.assertEqual([rr.tier(p) for p in ("daily_logs/a.md", "content/tracking/daily/2026.md",
                                                "content/tasks/todo.md", "content/identity/psychology.md",
                                                "_prompts/x.md", "content/career/CLAUDE.md", "now.md")],
                         ["log", "log", "working", "self-model", "harness", "harness", "working"])
        total = rr.merge({}, {"read": ["a"], "wrote": ["daily_logs/a"], "google": 1})
        rr.merge(total, {"read": ["a", "b"], "google": 2, "skills": ["track"]})
        self.assertEqual((total["read"], total["google"]), (["a", "b"], 3))
        self.assertIn("/track", rr.line(total, seconds=130))
        self.assertIn("2m10s", rr.line(total, seconds=130))


if __name__ == "__main__":
    unittest.main()
