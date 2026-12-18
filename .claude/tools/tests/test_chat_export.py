#!/usr/bin/env python3
"""Tests for the session transcript export (.claude/tools/chat_export.py)."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import chat_export as ce  # noqa: E402


def row(role, content, **extra):
    return json.dumps({"type": role, "timestamp": "2026-12-13T21:06:00.000Z", "message": {"content": content}, **extra})


REPORT = ('Another Claude session sent a message:\n<agent-message from="abc123">\n[Subagent hand-back] frame text. '
          'The report follows:\n  Finding one.\n  \n  Finding two.\n</agent-message>\n\nThat "other Claude session" is an agent.')
LINES = [
    row("user", [{"type": "text", "text": "<system-reminder>\nnoise\n</system-reminder>"},
                 {"type": "text", "text": '\n\n<pasted_content id="97c1">\nAn agent has inputs.\n</pasted_content>\nFile it.'}]),
    row("assistant", [{"type": "text", "text": "ok"}, {"type": "tool_use", "name": "Bash", "input": {}}]),
    row("assistant", [{"type": "text", "text": "A long reply. " * 40}]),
    row("user", [{"type": "tool_result", "content": "tool output"}]),
    row("user", REPORT),
    row("user", "Stop hook feedback:\nCompleteness check"),
    row("user", "This session is being continued from a previous conversation that ran out of context."),
    row("assistant", [{"type": "text", "text": "side"}], isSidechain=True),
    "not json",
]


class Case(unittest.TestCase):
    def setUp(self):
        os.environ["TZ"] = "UTC"
        time.tzset()
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.file = self.dir / "s.jsonl"
        self.file.write_text("\n".join(LINES) + "\n")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cmd(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = ce.main([*argv, "--file", str(self.file)])
        return code, out.getvalue()

    def test_turns_are_classified(self):
        ts = ce.turns(self.file)
        self.assertEqual([t["who"] for t in ts], ["user", "agent", "agent", "report", "hook", "summary"])
        self.assertEqual(ts[0]["text"], "An agent has inputs.\nFile it.")
        self.assertEqual(ts[3]["text"], "Finding one.\n\nFinding two.")
        self.assertEqual(ts[3]["name"], "abc123")
        self.assertEqual(ts[0]["when"].strftime("%H:%M"), "21:06")

    def test_transcript_keeps_his_words_and_long_replies(self):
        out = self.dir / "t.md"
        code, _ = self.run_cmd("transcript", "--out", str(out))
        text = out.read_text()
        self.assertEqual(code, 0)
        self.assertIn("## the user, 2026-12-13 21:06\n\nAn agent has inputs.\nFile it.", text)
        self.assertIn("## Agent, 21:06 (unratified)\n\n> A long reply.", text)
        self.assertNotIn("\n> ok", text)
        self.assertNotIn("Finding one", text)
        self.assertNotIn("Stop hook", text)

    def test_reports_are_written_verbatim(self):
        code, _ = self.run_cmd("reports", "--outdir", str(self.dir / "r"), "--min", "5")
        files = list((self.dir / "r").glob("*.md"))
        self.assertEqual((code, len(files)), (0, 1))
        self.assertIn("Finding one.\n\nFinding two.", files[0].read_text())

    def test_list_respects_range(self):
        _, out = self.run_cmd("list", "--from", "2", "--to", "3")
        self.assertEqual(len(out.strip().split("\n")), 2)


if __name__ == "__main__":
    unittest.main()
