#!/usr/bin/env python3
"""Tests for the project ledger (.claude/tools/ledger.py)."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ledger as lg  # noqa: E402

LOG = """## 17:18 +0100 - chat - framework

Raw user note:

> An agent is defined by its inputs, its outputs and its action space. Maybe the action space
> should be tightly scoped, so that we can look at it as a mathematical object.
"""


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        (self.repo / ".claude").mkdir()
        (self.repo / "content/projects/demo/code").mkdir(parents=True)
        (self.repo / "daily_logs").mkdir()
        (self.repo / "daily_logs/2026-12-13.md").write_text(LOG)
        self.run_ok("init", "demo", "--dir", "content/projects/demo", "--title", "Demo", "--tags", "ai")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cmd(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = lg.main(list(argv), repo=self.repo)
        return code, out.getvalue() + err.getvalue()

    def run_ok(self, *argv):
        code, text = self.run_cmd(*argv)
        self.assertEqual(code, 0, text)
        return text

    def run_fail(self, *argv):
        code, text = self.run_cmd(*argv)
        self.assertNotEqual(code, 0, text)
        return text

    def new(self, kind="decision", title="A", **extra):
        argv = ["new", "demo", kind, "--title", title, "--statement", f"{title} holds.", "--reason", "Because."]
        for key, value in extra.items():
            argv += ["--" + key.replace("_", "-")] + ([] if value is True else [value])
        code, text = self.run_cmd(*argv)
        self.assertIn("proposed", text, text)
        return text.split()[0]

    def ledger(self):
        return lg.Ledger(self.repo, "demo")

    def test_entry_roundtrip_and_one_line_paragraphs(self):
        eid = self.new(title="Agent definition", origin="stated", source="daily_logs/2026-12-13.md#17:18",
                       quote="An agent is defined by its inputs, its outputs and its action space.",
                       area="definition", paths="code/*.py")
        entry = self.ledger().get(eid)
        self.assertEqual((entry["status"], entry["origin"], entry["areas"], entry["affected_paths"]),
                         ("proposed", "stated", ["definition"], ["code/*.py"]))
        self.assertIn("inputs, its outputs", entry["quote"])
        text = self.ledger().files[eid].read_text()
        self.assertNotIn("holds.\nBecause", text)

    def test_stated_entry_needs_his_words_in_the_source(self):
        code, text = self.run_cmd("new", "demo", "fact", "--title", "T", "--statement", "S", "--reason", "R", "--origin", "stated")
        self.assertEqual(code, 1)
        self.new(title="Invented", origin="stated", source="daily_logs/2026-12-13.md#17:18",
                 quote="The action space must always be tightly scoped.")
        code, text = self.run_cmd("validate", "demo")
        self.assertEqual(code, 1)
        self.assertIn("not in daily_logs/2026-12-13.md", text)

    def test_quote_with_ellipsis_and_wrapped_lines_is_found(self):
        self.new(title="Scoped", origin="stated", source="daily_logs/2026-12-13.md#17:18",
                 quote="Maybe the action space should be tightly scoped … as a mathematical object.")
        self.assertEqual(self.run_cmd("validate", "demo")[0], 0)

    def test_only_his_word_ratifies(self):
        eid = self.new()
        code, text = self.run_cmd("ratify", "demo", eid)
        self.assertEqual(code, 1)
        self.assertIn("The user's call", text)
        self.run_ok("ratify", "demo", eid, "--their-word", "accept all")
        entry = self.ledger().get(eid)
        self.assertEqual((entry["status"], entry["his_word"]), ("active", "accept all"))

    def test_holds_files_a_plain_statement_as_active(self):
        stated = ["--origin", "stated", "--source", "daily_logs/2026-12-13.md#17:18",
                  "--quote", "An agent is defined by its inputs, its outputs and its action space."]
        code, text = self.run_cmd("new", "demo", "decision", "--title", "Def", "--statement", "S.", "--reason", "R.",
                                  "--holds", *stated)
        self.assertEqual(code, 0, text)
        eid = text.split()[0]
        entry = self.ledger().get(eid)
        self.assertEqual(entry["status"], "active")
        self.assertIn("action space", entry["his_word"])
        code, text = self.run_cmd("new", "demo", "decision", "--title", "Agent", "--statement", "S.", "--reason", "R.", "--holds")
        self.assertEqual(code, 1)
        self.assertIn("--origin stated", text)
        base = self.new(title="Base")
        code, text = self.run_cmd("new", "demo", "decision", "--title", "On proposed", "--statement", "S.", "--reason", "R.",
                                  "--holds", "--depends-on", base, *stated)
        self.assertIn("filed as proposed", text)
        held = [e for e in self.ledger().entries.values() if e["title"] == "On proposed"]
        self.assertEqual(held[0]["status"], "proposed")

    def test_active_entry_is_not_reworked(self):
        eid = self.new()
        self.run_ok("rework", "demo", eid, "--statement", "Changed while proposed.")
        self.run_ok("ratify", "demo", eid, "--their-word", "ok")
        code, text = self.run_cmd("rework", "demo", eid, "--statement", "Changed after.")
        self.assertEqual(code, 1)
        self.assertIn("supersedes", text)
        self.assertEqual(self.ledger().get(eid)["statement"], "Changed while proposed.")

    def test_supersession_needs_dependents_settled(self):
        base = self.new(title="Base")
        child = self.new(title="Child", depends_on=base)
        self.run_ok("ratify", "demo", "--all", "--their-word", "ok")
        newer = self.new(title="Base v2", supersedes=base)
        code, text = self.run_cmd("ratify", "demo", newer, "--their-word", "yes")
        self.assertEqual(code, 1)
        self.assertIn(child, text)
        self.assertEqual(self.ledger().get(base)["status"], "active")
        self.run_ok("rewire", "demo", base, "--to", newer)
        self.run_ok("ratify", "demo", newer, "--their-word", "yes")
        ledger = self.ledger()
        self.assertEqual((ledger.get(base)["status"], ledger.get(base)["superseded_by"]), ("superseded", newer))
        self.assertEqual(ledger.get(child)["depends_on"], [newer])
        self.assertEqual(self.run_cmd("validate", "demo")[0], 0)

    def test_contradiction_blocks_ratification(self):
        first = self.new(title="X")
        self.run_ok("ratify", "demo", first, "--their-word", "ok")
        second = self.new(title="Not X", contradicts=first)
        code, text = self.run_cmd("ratify", "demo", second, "--their-word", "ok")
        self.assertEqual(code, 1)
        self.assertIn("contradicting", text)

    def test_cannot_ratify_on_proposed_ground(self):
        base = self.new(title="Base")
        child = self.new(title="Child", depends_on=base)
        code, text = self.run_cmd("ratify", "demo", child, "--their-word", "ok")
        self.assertEqual(code, 1)
        self.run_ok("ratify", "demo", child, base, "--their-word", "ok")

    def test_validate_finds_cycle_and_dangling(self):
        a = self.new(title="A")
        b = self.new(title="B", depends_on=a)
        ledger = self.ledger()
        entry = ledger.get(a)
        entry["depends_on"] = [b, "D-ZZZZ"]
        ledger.save(entry)
        code, text = self.run_cmd("validate", "demo")
        self.assertEqual(code, 1)
        self.assertIn("cycle", text)
        self.assertIn("D-ZZZZ, which does not exist", text)

    def test_retire_and_decline(self):
        a = self.new(title="A")
        b = self.new(title="B", depends_on=a)
        c = self.new(title="C")
        self.run_ok("decline", "demo", c, "--their-word", "no, drop it")
        self.run_ok("ratify", "demo", "--all", "--their-word", "ok")
        self.assertEqual(self.run_cmd("retire", "demo", a, "--their-word", "gone")[0], 1)
        self.run_ok("rewire", "demo", a, "--drop")
        self.run_ok("retire", "demo", a, "--their-word", "gone")
        ledger = self.ledger()
        self.assertEqual([ledger.get(x)["status"] for x in (a, b, c)], ["retired", "active", "declined"])

    def test_review_file_keeps_what_he_typed(self):
        a = self.new(title="A")
        b = self.new(title="B")
        review = self.repo / "content/projects/demo/ledger/review_demo.md"
        text = review.read_text()
        self.assertIn(lg.SENTINEL, text)
        head, tail = text.split(f"### {a} ", 1)
        tail = tail.replace("A:\n", "accept, but call it Alpha\n", 1)   # the user typed over the marker
        review.write_text(head + f"### {a} " + tail)
        self.new(title="C")                                             # re-renders the file
        self.assertIn("accept, but call it Alpha", review.read_text())
        answers = self.run_ok("answers", "demo")
        self.assertIn(a, answers)
        self.assertNotIn(f"{b} [", answers)
        self.run_ok("ratify", "demo", a, "--their-word", "accept, but call it Alpha")
        self.assertNotIn(f"### {a} ", review.read_text())

    def test_views_and_impact(self):
        a = self.new(title="Base", area="core", kernel=True)
        b = self.new(title="Child", depends_on=a, area="core")
        self.run_ok("ratify", "demo", "--all", "--their-word", "ok")
        view = (self.repo / "content/projects/demo/ledger/ledger_demo.md").read_text()
        self.assertIn("2 entries hold, 0 wait", view)
        self.assertIn(f"### {b} · Child", view)
        self.assertIn(b, self.run_ok("impact", "demo", a))
        self.assertIn(a, self.run_ok("deps", "demo", b))
        self.assertIn("Child", self.run_ok("find", "demo", "child"))

    def test_for_files_matches_paths_under_the_root(self):
        a = self.new(title="Py rule", paths="code/*.py")
        self.run_ok("ratify", "demo", a, "--their-word", "ok")
        hit = self.run_ok("for-files", str(self.repo / "content/projects/demo/code/x.py"))
        self.assertIn("Py rule", hit)
        self.assertIn("0 entries apply", self.run_ok("for-files", "content/projects/demo/notes.md"))
        self.assertEqual(self.run_ok("for-files", "content/other/x.py"), "")

    def test_hook_hands_over_kernel_and_entries_once(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hooks"))
        import ledger_context as hook
        k = self.new(title="Kernel rule", kernel=True)
        r = self.new(title="Py rule", paths="code/*.py", depends_on=k)
        self.run_ok("ratify", "demo", "--all", "--their-word", "ok")
        state = self.repo / "state"
        target = str(self.repo / "content/projects/demo/code/x.py")
        payload = {"session_id": "s1", "tool_name": "Read", "tool_input": {"file_path": target}}
        first = hook.context(payload, state)
        self.assertIn("project with a ledger (demo)", first)
        self.assertIn("Kernel rule", first)
        self.assertIn(f"- {r} (decision) Py rule", first)
        self.assertIn(f"rests on {k}", first)
        self.assertEqual(hook.context(payload, state), "")
        other = {"session_id": "s1", "tool_name": "Read", "tool_input": {"file_path": str(self.repo / "daily_logs/2026-12-13.md")}}
        self.assertEqual(hook.context(other, state), "")
        entry_file = str(self.ledger().files[r])
        edit = {"session_id": "s2", "tool_name": "Edit", "tool_input": {"file_path": entry_file}}
        self.assertIn("not by hand", hook.context(edit, state))

    def test_retype_and_withdraw_only_while_proposed(self):
        base = self.new(title="Base")
        top = self.new(title="Top", depends_on=base)
        self.run_ok("retype", "demo", base, "assumption")
        ledger = self.ledger()
        moved = "A-" + base[2:]
        self.assertIn(moved, ledger.entries)
        self.assertEqual(ledger.entries[top]["depends_on"], [moved])
        self.assertIn("refer to", self.run_fail("withdraw", "demo", moved, "--why", "dup"))
        self.run_ok("withdraw", "demo", top, "--why", "duplicate of Base")
        self.assertNotIn(top, self.ledger().entries)
        self.run_ok("ratify", "demo", moved, "--their-word", "ok")
        self.assertIn("only a proposed", self.run_fail("retype", "demo", moved, "decision"))
        self.assertIn("only a proposed", self.run_fail("withdraw", "demo", moved, "--why", "x"))

    def test_registry_and_second_init(self):
        data = json.loads((self.repo / ".claude/ledgers.json").read_text())
        self.assertEqual(data["ledgers"][0]["dir"], "content/projects/demo/ledger")
        self.assertEqual(self.run_cmd("init", "demo", "--dir", "content/projects/demo")[0], 1)


if __name__ == "__main__":
    unittest.main()
