#!/usr/bin/env python3
"""The long-input list of the 03:00 review: what a night did not reach comes back, and Brutus's chat counts.

    python3 .claude/tools/tests/test_nightly_review_scope.py
"""

import contextlib
import datetime as dt
import importlib.util
import io
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

TOOL = pathlib.Path(__file__).resolve().parents[1] / "nightly_review_scope.py"
LONG = "word " * 450


class LongInputs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = pathlib.Path(tmp.name)
        spec = importlib.util.spec_from_file_location("nightly_review_scope", TOOL)
        self.tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.tool)
        self.tool.REPO = self.repo
        self.tool.STATE = self.repo / "state.json"
        (self.repo / "daily_logs").mkdir()
        (self.repo / "_steward" / "chat").mkdir(parents=True)
        self.now = dt.datetime.now().astimezone()

    def run_tool(self, *args):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["nightly_review_scope.py", *args]), contextlib.redirect_stdout(out):
            code = self.tool.main()
        return code, out.getvalue()

    def set_last_run(self, when):
        self.tool.STATE.write_text(json.dumps({"last_run": when.isoformat()}))

    def test_deferred_entry_is_listed_once_until_read(self):
        self.set_last_run(self.now - dt.timedelta(hours=1))
        heading = "## 00:01 +0100 - chat - A long one"
        day = self.now.date()
        (self.repo / "daily_logs" / f"{day}.md").write_text(f"{heading}\n\nRouting: x.md\n\n> {LONG}\n")
        ref = f"daily_logs/{day}.md  {heading}"
        self.assertEqual(self.run_tool("--long-inputs")[1].count(ref), 1)
        self.assertEqual(self.run_tool("--defer", ref)[0], 0)
        self.assertEqual(self.run_tool("--defer", ref)[0], 0)   # a retry does not list it twice
        self.assertEqual(self.run_tool("--mark")[0], 0)         # marking the run keeps it
        out = self.run_tool("--long-inputs")[1]
        self.assertEqual(out.count(ref), 1)
        self.assertIn("earlier night", out)
        self.assertEqual(self.run_tool("--read", ref)[0], 0)
        self.assertNotIn("earlier night", self.run_tool("--long-inputs")[1])

    def test_deferred_entry_outlives_its_window_and_its_heading(self):
        ref = "daily_logs/2026-01-02.md  ## 09:00 +0100 - chat - Heading since edited"
        self.run_tool("--defer", ref)
        self.run_tool("--mark")
        self.assertIn(ref, self.run_tool("--long-inputs")[1])

    def test_read_refuses_an_unknown_reference(self):
        self.run_tool("--defer", "daily_logs/a.md  ## one")
        code, out = self.run_tool("--read", "daily_logs/a.md  ## two")
        self.assertEqual(code, 1)
        self.assertIn("## one", out)
        self.assertEqual(self.tool.load_state()["unread"], ["daily_logs/a.md  ## one"])

    def test_brutus_chat_lists_only_his_long_turns_since_the_last_run(self):
        day = self.now.date() - dt.timedelta(days=1)
        self.set_last_run(dt.datetime.combine(day, dt.time(3, 8)).astimezone())
        (self.repo / "_steward" / "chat" / f"{day}.md").write_text(
            f"# day\n\n## the user, 02:00 · telegram\n\n{LONG}\n"
            f"\n## the user, 13:27 · telegram\n\nword\n\n## a heading of their own\n\n{LONG}\n"
            f"\n## Brutus, 13:32 · telegram\n\n{LONG}\n"
            "\n## the user, 13:43 · telegram\n\nshort\n")
        out = self.run_tool("--long-inputs")[1]
        self.assertIn("## the user, 13:27", out)
        self.assertEqual(out.count("in Brutus's chat"), 1)

    def test_mark_works_without_a_state_file(self):
        self.assertEqual(self.run_tool("--mark")[0], 0)
        self.assertIn("last_run", self.tool.load_state())


if __name__ == "__main__":
    unittest.main()
