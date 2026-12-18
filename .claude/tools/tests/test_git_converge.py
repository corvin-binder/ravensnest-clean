#!/usr/bin/env python3
"""Tests for resolve() in the git convergence hook (.claude/hooks/git_converge.py).

Each test builds a scratch repo where a bot commit conflicts with main, starts the
rebase, settles the conflict by hand and calls resolve(), the step the VPS sync and
pull scripts run after the Claude resolver. The resolver itself is never started.
GIT_CONVERGE_DIR points the import at another copy of the module (to check a patch).
"""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

HOOKS = Path(os.environ.get("GIT_CONVERGE_DIR") or Path(__file__).resolve().parents[2] / "hooks")
sys.path.insert(0, str(HOOKS))
import git_converge as gc  # noqa: E402


def sh(root, *cmd, check=True):
    return subprocess.run(cmd, cwd=root, check=check, capture_output=True, text=True)


class Resolve(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name).resolve() / "repo"
        self.repo.mkdir()
        for args in (("init", "-q", "-b", "main"), ("config", "user.name", "t"),
                     ("config", "user.email", "t@t"), ("config", "commit.gpgsign", "false")):
            sh(self.repo, "git", *args)
        self.write("log.md", "start\n")
        self.write("other.md", "other\n")
        self.commit("base")
        sh(self.repo, "git", "checkout", "-q", "-b", "bot")
        self.write("log.md", "start\nbot line\n")
        self.commit("bot: add a line")
        sh(self.repo, "git", "checkout", "-q", "main")
        self.write("log.md", "start\ndesk line\n")
        self.commit("desk: add a line")
        sh(self.repo, "git", "checkout", "-q", "bot")
        rebase = sh(self.repo, "git", "rebase", "-q", "main", check=False)
        self.assertNotEqual(rebase.returncode, 0)
        self.assertEqual(gc.conflicted(self.repo), ["log.md"])
        self.resolver = gc.run_resolver
        gc.run_resolver = lambda *a: self.fail("resolver must not run: nothing is conflicted")

    def tearDown(self):
        gc.run_resolver = self.resolver
        self.tmp.cleanup()

    def write(self, rel, text):
        (self.repo / rel).write_text(text, encoding="utf-8")

    def commit(self, message):
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-q", "-m", message)

    def settle(self, text):
        self.write("log.md", text)
        sh(self.repo, "git", "add", "log.md")

    def subjects(self):
        return sh(self.repo, "git", "log", "--format=%s").stdout.splitlines()

    def test_settled_conflict_with_clean_tree_is_kept(self):
        self.settle("start\ndesk line\nbot line\n")
        self.assertTrue(gc.resolve(self.repo))
        self.assertIsNone(gc.operation(self.repo))
        self.assertEqual(self.subjects()[0], "bot: add a line")

    def test_settled_conflict_with_dirty_unrelated_file_is_not_skipped(self):
        # A hook fired by the resolver's own Claude run rewrote a tracked file.
        self.settle("start\ndesk line\nbot line\n")
        self.write("other.md", "rewritten by a hook\n")
        self.assertFalse(gc.resolve(self.repo))
        self.assertEqual(gc.operation(self.repo), "rebase")
        # The callers abort on False, which gives the bot commit back.
        sh(self.repo, "git", "rebase", "--abort")
        self.assertIn("bot: add a line", self.subjects())
        log = (self.repo / ".git" / "ravensnest-converge.log").read_text(encoding="utf-8")
        self.assertIn("not empty", log)

    def test_truly_empty_pick_is_skipped(self):
        self.settle("start\ndesk line\n")  # main's side wins whole: the pick has nothing left
        self.assertTrue(gc.resolve(self.repo))
        self.assertIsNone(gc.operation(self.repo))
        self.assertEqual(self.subjects(), ["desk: add a line", "base"])

    def test_truly_empty_pick_goes_through_skip_when_continue_refuses(self):
        # Newer git drops an emptied pick on --continue itself; force the refusal
        # older git gives so the --skip branch runs.
        self.settle("start\ndesk line\n")
        real, calls = gc.git, []

        def git(repo, *args, **kw):
            calls.append(args[:2])
            if args[:2] == ("rebase", "--continue") and calls.count(args[:2]) == 1:
                return subprocess.CompletedProcess(args, 1, "", "nothing to commit")
            return real(repo, *args, **kw)

        gc.git = git
        try:
            self.assertTrue(gc.resolve(self.repo))
        finally:
            gc.git = real
        self.assertIn(("rebase", "--skip"), calls)
        self.assertIsNone(gc.operation(self.repo))
        self.assertEqual(self.subjects(), ["desk: add a line", "base"])


if __name__ == "__main__":
    unittest.main()
