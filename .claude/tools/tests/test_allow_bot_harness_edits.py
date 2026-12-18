#!/usr/bin/env python3
"""The droplet-only PermissionRequest hook: which `.claude/` writes a bot run may make."""
import importlib.util
import os
from pathlib import Path
import unittest
from unittest import mock

HOOK = Path(__file__).resolve().parents[2] / "hooks" / "allow_bot_harness_edits.py"
spec = importlib.util.spec_from_file_location("hook", HOOK)
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)
ROOT = Path("/repo")


def ask(path, tool="Edit", env=True):
    event = {"tool_name": tool, "tool_input": {"file_path": path}, "cwd": str(ROOT)}
    with mock.patch.dict(os.environ, {"RAVENSNEST_RUN_MODEL": "opus"} if env else {}, clear=True):
        out = hook.decision(event, ROOT)
    return bool(out and out["hookSpecificOutput"]["decision"]["behavior"] == "allow")


class Hook(unittest.TestCase):
    def test_bot_may_edit_skills_tools_and_notes(self):
        self.assertTrue(ask("/repo/.claude/skills/calendar/SKILL.md"))
        self.assertTrue(ask(".claude/tools/telegram_daily.py", tool="Write"))
        self.assertTrue(ask("/repo/.claude/napkin.md"))

    def test_guards_stay_with_the_desk(self):
        self.assertFalse(ask("/repo/.claude/settings.json"))
        self.assertFalse(ask("/repo/.claude/settings.local.json"))
        self.assertFalse(ask("/repo/.claude/hooks/protect_secrets.js"))

    def test_nothing_outside_this_repos_claude_folder(self):
        self.assertFalse(ask("/repo/.claude/../.git/config"))
        self.assertFalse(ask("/root/.claude/settings.json"))
        self.assertFalse(ask("/repo/content/x.md"))
        self.assertFalse(ask("/repo/.claude/skills/x/SKILL.md", tool="Bash"))

    def test_silent_at_the_desk(self):
        self.assertFalse(ask("/repo/.claude/skills/calendar/SKILL.md", env=False))


if __name__ == "__main__":
    unittest.main()
