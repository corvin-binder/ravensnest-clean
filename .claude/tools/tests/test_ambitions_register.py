#!/usr/bin/env python3
"""Tests for the ambitions register tool: parsing entries, dead pointers, and coverage of the structured lists."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ambitions_register as ar  # noqa: E402

REGISTER = """---
title: Ambitions register
---

# Ambitions register

Intro text with a `path/that/is/not/an/entry.md`.

## Skills and learning

- **Learn pottery** — a weekend course first. [L · parked on purpose · said 2026-10-04] Notes: `content/projects/zz_planned/learning_pottery/`. Live: Backlog "Pottery: find a studio".
- **Touch typing** — faster and fewer errors. [XL · never started · said 2026-03-13] Notes: `content/identity/habits.md §Aspirational habits`. Live: none.

## Writing

- **Essay on attention** — the idea. [M · never started · said 2026-09-19] Notes: `content/tasks/todo_backlog.md`. Live: Backlog "Essay on attention".
"""


class RegisterTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for rel in ("content/projects/zz_planned/learning_pottery", "content/identity", "content/tasks/projects",
                    "content/wisdom/article_ideas"):
            (self.root / rel).mkdir(parents=True)
        (self.root / "content/identity/habits.md").write_text("x")
        (self.root / "content/tasks/todo_backlog.md").write_text("## Backlog\n\n- **Essay on attention**\n  Next: x\n")
        (self.root / ar.REGISTER).write_text(REGISTER)

    def tearDown(self):
        self.tmp.cleanup()

    def test_entries_carry_their_fields(self):
        pottery, typing, essay = ar.entries(self.root)
        self.assertEqual((pottery["title"], pottery["category"], pottery["size"], pottery["state"], pottery["said"]),
                         ("Learn pottery", "Skills and learning", "L", "parked on purpose", "said 2026-10-04"))
        self.assertEqual(pottery["paths"], ["content/projects/zz_planned/learning_pottery/"])
        self.assertEqual(pottery["live"], 'Backlog "Pottery: find a studio"')
        self.assertEqual((typing["live"], essay["category"]), ("none", "Writing"))

    def test_a_sound_register_passes(self):
        self.assertEqual(ar.check(self.root), [])
        self.assertEqual(ar.main(["check"], self.root), 0)

    def test_dead_pointers_and_missing_items_are_named(self):
        (self.root / "content/tasks/todo_backlog.md").write_text(
            "## Backlog\n\n- **Essay on attention**\n\n- **Build a bookshelf**\n  Next: x\n")
        (self.root / "content/projects/zz_planned/gardening").mkdir()
        (self.root / "content/wisdom/article_ideas/article_idea_notes_on_practice.md").write_text("x")
        (self.root / "content/identity/habits.md").unlink()
        problems = ar.check(self.root)
        self.assertIn('not in the register: Backlog task "Build a bookshelf" (content/tasks/todo_backlog.md)', problems)
        self.assertIn('not in the register: planned project "gardening" (content/projects/zz_planned/gardening/)', problems)
        self.assertTrue(any("article_idea_notes_on_practice" in p for p in problems))
        self.assertTrue(any(p.startswith("dead pointer `content/identity/habits.md §Aspirational habits`") for p in problems))
        self.assertEqual(len(problems), 4)

    def test_malformed_lines_are_reported(self):
        with (self.root / ar.REGISTER).open("a") as handle:
            handle.write("- **No bracket** — something. Notes: `content/identity/`. Live: none.\n"
                         "- **Odd state** — x. [S · someday · said 2026-01-01] Notes: `content/identity/`. Live: none.\n")
        problems = ar.check(self.root)
        self.assertTrue(any(p.startswith("no [size · state · said] bracket") for p in problems))
        self.assertTrue(any(p.startswith("unknown state 'someday'") for p in problems))


if __name__ == "__main__":
    unittest.main()
