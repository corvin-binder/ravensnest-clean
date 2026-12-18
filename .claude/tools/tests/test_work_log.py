#!/usr/bin/env python3
"""Tests for the work log hook (.claude/hooks/work_log.py)."""
import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hooks"))
import work_log as wl  # noqa: E402

MOMENT = dt.datetime(2026, 12, 5, 9, 41).astimezone()


class WorkLog(unittest.TestCase):
    def test_prompt_and_stop_lines(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d)
            path = wl.record("prompt", {"session_id": "s1", "cwd": str(Path.home() / "x"),
                                        "prompt": "ingest <pasted_content id=\"a\">long\ntranscript</pasted_content> please"},
                             MOMENT, log)
            wl.record("stop", {"session_id": "s1"}, MOMENT, log)
            self.assertEqual(path, log / "2026-12-05" / "s1.jsonl")
            first, second = [json.loads(x) for x in path.read_text().splitlines()]
            self.assertEqual((first["ev"], first["cwd"], first["text"]), ("prompt", "~/x", "ingest  [pasted: long transcript]  please"))
            self.assertEqual(second, {"t": MOMENT.isoformat(timespec="seconds"), "ev": "stop"})

    def test_system_turns_and_long_prompts(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(wl.record("prompt", {"session_id": "s", "prompt": "<task-notification>x"}, MOMENT, Path(d)))
            self.assertIsNone(wl.record("prompt", {"session_id": "s", "prompt": "This session is being continued from"},
                                        MOMENT, Path(d)))
        self.assertEqual(wl.summarize("word " * 500), ("word " * 500).strip())   # their own words stay whole
        self.assertEqual(wl.summarize("open <pasted_content id=\"a\">never closed"), "open  [pasted: never closed]")
        long = wl.summarize("see <pasted_content>" + "x" * 5000 + "</pasted_content>")
        self.assertIn("[pasted, 5000 chars: " + "x" * wl.PASTE_CHARS + "…]", long)

    def test_session_id_is_a_safe_filename(self):
        with tempfile.TemporaryDirectory() as d:
            path = wl.record("stop", {"session_id": "../../etc/x"}, MOMENT, Path(d))
            self.assertEqual(path.name, "etcx.jsonl")

    def test_droplet_runs_are_skipped(self):
        import os
        os.environ["RAVENSNEST_RUN_MODEL"] = "opus"
        try:
            self.assertEqual(wl.main(["work_log.py", "prompt"]), 0)
        finally:
            del os.environ["RAVENSNEST_RUN_MODEL"]


if __name__ == "__main__":
    unittest.main()
