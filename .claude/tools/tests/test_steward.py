#!/usr/bin/env python3
"""Tests for the steward's session prompt, chat log and conversation boundaries (no Claude)."""
import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import steward as st  # noqa: E402


def at(hour, minute=0, day=None):
    return dt.datetime.combine(day or st.now().date(), dt.time(hour, minute)).astimezone()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        folder = self.root / "_steward"
        folder.mkdir()
        (self.root / "_prompts").mkdir()
        for name, text in {"prompt_steward.md": "You are Brutus, the steward.", "soul_steward.md": "I am Brutus.",
                           "commitments_steward.md": "1. Nothing hidden.", "positions_steward.md": "No unread folder.",
                           "conversations_steward.md": ""}.items():
            (folder / name).write_text(f"---\ntitle: x\npurpose: \"secret frontmatter\"\n---\n\n{text}\n")
        (self.root / "_prompts" / "persona_brutus.md").write_text("---\ntitle: v\n---\n\nBlunt before gentle.\n")

    def tearDown(self):
        self.tmp.cleanup()


class ChatLog(Base):
    def test_first_message_creates_the_day_file_with_its_header(self):
        path = st.append(self.root, "user", "telegram", "Hello there.  \n\nSecond line.", at(9, 5))
        text = path.read_text()
        self.assertTrue(text.startswith("---\ntitle: \"Brutus — chat, "))
        self.assertIn("## User, 09:05 · telegram\n\nHello there.\n\nSecond line.\n", text)
        st.append(self.root, "brutus", "telegram", "Morning.", at(9, 6))
        self.assertIn("Second line.\n\n## Brutus, 09:06 · telegram\n\nMorning.\n", path.read_text())
        self.assertIsNone(st.append(self.root, "brutus", "telegram", "   "))

    def test_new_splits_conversations_and_an_empty_one_is_not_closed(self):
        self.assertIsNone(st.close(self.root, "telegram"))
        st.append(self.root, "user", "telegram", "one", at(9))
        st.append(self.root, "brutus", "telegram", "two", at(9, 1))
        self.assertIsNotNone(st.close(self.root, "telegram", at(10)))
        self.assertIsNone(st.close(self.root, "desk", at(10, 1)))   # nothing said since
        st.append(self.root, "user", "desk", "three", at(11))
        convs = st.conversations(self.root)
        self.assertEqual([len(c["entries"]) for c in convs], [2, 1])
        self.assertEqual(convs[1]["id"], f"{st.now():%Y-%m-%d} 10:00")
        self.assertEqual(st.open_conversation(self.root)["entries"][0]["text"], "three")

    def test_a_heading_inside_a_message_stays_part_of_it(self):
        st.append(self.root, "user", "telegram", "look:\n# A heading\n## Another, 10:00\nend", at(9))
        entries = st.open_conversation(self.root)["entries"]
        self.assertEqual(len(entries), 1)
        self.assertIn("# A heading\n## Another, 10:00\nend", entries[0]["text"])

    def test_pending_is_what_ended_without_a_digest(self):
        st.append(self.root, "user", "telegram", "one", at(9))
        st.close(self.root, "telegram", at(10))
        st.append(self.root, "user", "telegram", "two", at(11))
        st.close(self.root, "telegram", at(12))
        st.append(self.root, "user", "telegram", "three", at(13))
        ids = [c["id"] for c in st.pending(self.root)]
        self.assertEqual(len(ids), 2)
        digests = self.root / "_steward" / "conversations_steward.md"
        digests.write_text(digests.read_text() + f"\n## {ids[0]} · telegram — first\n\n- **About:** one\n")
        self.assertEqual([c["id"] for c in st.pending(self.root)], ids[1:])

    def test_unseen_is_what_other_seats_said_since_the_cursor(self):
        st.append(self.root, "user", "telegram", "morning talk", at(9))
        cursor = st.count(self.root)
        st.append(self.root, "user", "telegram", "own seat, not repeated", at(9, 30))
        st.append(self.root, "user", "desk", "said at the desk", at(10))
        st.append(self.root, "brutus", "desk", "answered at the desk", at(10, 1))
        text, new = st.unseen(self.root, cursor, "telegram")
        self.assertIn("said at the desk", text)
        self.assertIn("answered at the desk", text)
        self.assertNotIn("own seat", text)
        self.assertEqual(st.unseen(self.root, new, "telegram")[0], "")
        self.assertEqual(st.unseen(self.root, None, "telegram")[0], "")


class Prompt(Base):
    def test_prompt_carries_the_memory_without_frontmatter(self):
        st.append(self.root, "user", "desk", "the open one", at(9))
        text = st.build_prompt(self.root, "terminal")
        self.assertTrue(text.startswith("You are Brutus, the steward."))
        for piece in ("I am Brutus.", "Blunt before gentle.", "1. Nothing hidden.", "No unread folder.",
                      "This seat: a terminal", "## The conversation that is open now", "the open one"):
            self.assertIn(piece, text)
        self.assertNotIn("secret frontmatter", text)
        self.assertIn("# Telegram seat", st.build_prompt(self.root, "telegram", "# Telegram seat"))

    def test_fresh_conversation_shows_digests_and_the_end_of_undigested_ones(self):
        st.append(self.root, "user", "telegram", "about the oath", at(9))
        st.close(self.root, "telegram", at(10))
        digests = self.root / "_steward" / "conversations_steward.md"
        digests.write_text(digests.read_text() + "\n## 2026-12-01 08:00 · desk — older\n\n- **About:** founding\n")
        text = st.build_prompt(self.root, "telegram")
        self.assertIn("### 2026-12-01 08:00 · desk — older", text)
        self.assertIn("ended without a digest", text)
        self.assertIn("about the oath", text)
        self.assertIn("the user's next message starts a new conversation", text)

    def test_a_long_open_conversation_keeps_its_end(self):
        st.append(self.root, "user", "telegram", "START " + "x" * 200, at(9))
        st.append(self.root, "brutus", "telegram", "y" * 400 + " END", at(9, 1))
        text = st.render(st.open_conversation(self.root)["entries"], cap=300)
        self.assertIn("END", text)
        self.assertNotIn("START", text)
        self.assertIn("earlier part is left out", text)


class Hook(Base):
    def test_only_a_terminal_session_of_brutus_is_logged(self):
        prompt = {"hook_event_name": "UserPromptSubmit", "session_id": "s1", "prompt": "hello from the terminal"}
        self.assertEqual(st.hook(self.root, prompt, {}), "")
        self.assertEqual(st.count(self.root), 0)
        self.assertEqual(st.hook(self.root, prompt, {"RAVENSNEST_STEWARD_SEAT": "telegram"}), "")
        self.assertEqual(st.count(self.root), 0)
        env = {"RAVENSNEST_STEWARD_SEAT": "terminal", "RAVENSNEST_STEWARD_CURSOR": "0"}
        st.hook(self.root, prompt, env)
        st.hook(self.root, {"hook_event_name": "Stop", "session_id": "s1", "last_assistant_message": "hello back"}, env)
        st.hook(self.root, {**prompt, "prompt": "/clear"}, env)
        entries = st.open_conversation(self.root)["entries"]
        self.assertEqual([(e["speaker"], e["seat"], e["text"]) for e in entries],
                         [("User", "terminal", "hello from the terminal"), ("Brutus", "terminal", "hello back")])

    def test_the_next_prompt_brings_what_was_said_elsewhere(self):
        env = {"RAVENSNEST_STEWARD_SEAT": "terminal", "RAVENSNEST_STEWARD_CURSOR": "0"}
        st.hook(self.root, {"hook_event_name": "UserPromptSubmit", "session_id": "s1", "prompt": "first"}, env)
        st.append(self.root, "user", "telegram", "said on the phone")
        out = st.hook(self.root, {"hook_event_name": "UserPromptSubmit", "session_id": "s1", "prompt": "second"}, env)
        self.assertIn("said on the phone", out)
        self.assertNotIn("first", out)

    def test_reply_is_read_from_the_transcript_when_the_hook_does_not_carry_it(self):
        path = self.root / "t.jsonl"
        rows = [{"type": "user", "message": {"content": "question"}},
                {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "1"}]}},
                {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "1"}]}},
                {"type": "assistant", "message": {"content": [{"type": "text", "text": "the answer"}]}}]
        path.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
        self.assertEqual(st.last_reply({"transcript_path": str(path)}), "the answer")
        self.assertEqual(st.last_reply({"transcript_path": str(self.root / "missing.jsonl")}), "")


class WithoutSteward(unittest.TestCase):
    """A library that never opted into the steward: nothing is written and nothing fails."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_nothing_is_logged_or_created(self):
        self.assertFalse(st.enabled(self.root))
        self.assertIsNone(st.append(self.root, "user", "telegram", "hello"))
        self.assertIsNone(st.close(self.root, "telegram"))
        self.assertEqual(st.pending(self.root), [])
        self.assertEqual(st.digest(self.root), (0, "no steward"))
        self.assertTrue(st.night(self.root)[0])
        env = {"RAVENSNEST_STEWARD_SEAT": "terminal", "RAVENSNEST_STEWARD_CURSOR": "0"}
        self.assertEqual(st.hook(self.root, {"hook_event_name": "UserPromptSubmit", "prompt": "hi"}, env), "")
        self.assertFalse((self.root / "_steward").exists())
        self.assertFalse((self.root / ".local_conversations").exists())

    def test_prompt_leaves_out_missing_memory_and_persona(self):
        (self.root / "_steward").mkdir()
        (self.root / "_steward" / "prompt_steward.md").write_text("You are Brutus.\n")
        text = st.build_prompt(self.root, "terminal")
        self.assertTrue(text.startswith("You are Brutus."))
        self.assertNotIn("## How you talk", text)
        self.assertNotIn("## Core", text)


if __name__ == "__main__":
    unittest.main()
