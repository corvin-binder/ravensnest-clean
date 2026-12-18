#!/usr/bin/env python3
"""Tests for the local halves of `google_workspace.py tasks close-ticked` and `tasks new` (no network)."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import google_workspace as gw  # noqa: E402

TODO = """# Tasks

## Today

- **Label the mailbox** *(adopted)*
  category: personal | source: self | urgency: low
  Next: Put the name on the mailbox.

- **Pack: Toiletries**
  category: personal
  - [ ] toothbrush

- **Report the contract** *(recurring instance — due 2026-12-01)*
  due: 2026-12-01 | category: work | project: example_project
  Next: Send it.

## Urgent

- **Stays open**
  Next: Still to do.
"""


def rep(*keys, local=("Today",)):
    return {"completed_in_google": [{"key": k, "completed": "2026-12-07", "still_local": list(local)} for k in keys]}


class CloseTicked(unittest.TestCase):
    def run_it(self, report, dry_run=False):
        d = Path(self.enterContext(tempfile.TemporaryDirectory()))
        todo = d / "todo.md"
        todo.write_text(TODO)
        out = gw.close_ticked(report, files=[todo, d / "absent.md"], archive_dir=d, dry_run=dry_run)
        archive = d / "2026.md"
        return out, todo.read_text(), archive.read_text() if archive.exists() else ""

    def test_moves_the_whole_block_and_nothing_else(self):
        (closed, skipped, follow), todo, archive = self.run_it(rep("Label the mailbox", "Pack: Toiletries"))
        self.assertEqual((len(closed), skipped, follow), (2, [], []))
        self.assertNotIn("mailbox", todo)
        self.assertNotIn("toothbrush", todo)
        self.assertIn("## Today\n\n- **Report the contract**", todo)
        self.assertIn("## Urgent\n\n- **Stays open**", todo)
        self.assertIn("  Next: Put the name on the mailbox.\n  *Done 2026-12-07:* ticked in Google.\n", archive)
        self.assertIn("  - [ ] toothbrush\n  *Done 2026-12-07:*", archive)

    def test_project_and_recurring_tasks_come_back_as_follow_ups(self):
        (closed, _, follow), _, _ = self.run_it(rep("Report the contract"))
        self.assertEqual(len(closed), 1)
        self.assertEqual(len(follow), 2)
        self.assertIn("progress_example_project.md", follow[0])

    def test_dry_run_missing_and_already_archived(self):
        (closed, skipped, _), todo, archive = self.run_it(rep("Label the mailbox", "Not in the file"), dry_run=True)
        self.assertEqual((len(closed), len(skipped), todo, archive), (1, 1, TODO, ""))
        (closed, skipped, _), todo, _ = self.run_it(rep("Label the mailbox", local=()))
        self.assertEqual((closed, skipped, todo), ([], [], TODO))


class Captures(unittest.TestCase):
    NOW = gw.dt.datetime(2026, 12, 15, 18, 0, tzinfo=gw.dt.timezone.utc)

    def task(self, title, **over):
        return {"title": title, "list": "Today", "status": "needsAction", "due": None, "notes": "",
                "updated": "2026-12-15T10:00:00.000Z", "completed": None, "parent": None, **over}

    def test_unmapped_tasks_are_theirs_and_mapped_ones_are_not(self):
        google = {"a": self.task("feed the cat"), "b": self.task("Filed by an agent"),
                  "c": self.task("milk", parent="g", list="Checklist"), "g": self.task("Groceries", list="Checklist"),
                  "d": self.task("typed a minute ago", updated="2026-12-15T17:59:00.000Z"),
                  "e": self.task("done already", status="completed", completed="2026-12-14"),
                  "f": self.task("long gone", status="completed", completed="2026-10-01"),
                  "h": self.task("in the archive", status="completed", completed="2026-12-14"),
                  "i": self.task("Stays open", notes="call first")}
        state = {"tasks": {"Filed by an agent": {"google_id": "b"}, "Groceries": {"google_id": "g", "subtasks": {}}}}
        fresh, ticked = gw.captures(google, state, {"Urgent": ["Stays open"]}, now=self.NOW,
                                    archived="- **in the archive**")
        self.assertEqual([r["title"] for r in fresh], ["feed the cat", "milk", "Stays open"])
        self.assertEqual((fresh[0]["bare"], fresh[1]["under"], fresh[2]["local"], fresh[2]["bare"]),
                         (True, "Groceries", ["Urgent"], False))
        self.assertEqual([r["title"] for r in ticked], ["done already"])
        lines = gw.capture_lines(fresh, ticked)
        self.assertIn('Today · "feed the cat" · typed 2026-12-15 · no notes', lines[0])
        self.assertIn("same title is open locally in Urgent", lines[2])

    def test_subtask_ids_and_adoptable_ids_count_as_known(self):
        google = {"s": self.task("cucumbers", list="Checklist"), "t": self.task("same title, same list")}
        state = {"tasks": {"Groceries": {"google_id": "g", "subtasks": {"cucumbers": "s"}}}}
        self.assertEqual(gw.captures(google, state, {}, now=self.NOW, skip={"t"}), ([], []))


if __name__ == "__main__":
    unittest.main()
