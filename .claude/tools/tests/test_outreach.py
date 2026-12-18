#!/usr/bin/env python3
"""Tests for the outreach tool: the dials, the no-repeat rules, the ledger and the queue (no Telegram, no Claude)."""
import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import importlib.util
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import outreach as oc  # noqa: E402

DAY = dt.date(2026, 12, 3)
HAS_BOT = importlib.util.find_spec("telegram_daily") is not None
NIGHT = dt.datetime.combine(DAY, dt.time(3, 30)).astimezone()


def t(hour, minute=0):
    return dt.time(hour, minute)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / ".claude").mkdir()
        (self.root / "daily_logs").mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, at, key, voice="cronos", date=DAY, box=False, **kw):
        return oc.schedule(self.root, date, at, voice, key, kw.pop("what", "raise " + key), kw.pop("why", "it is time"),
                           moment=kw.pop("moment", NIGHT), box=box, **kw)

    def rows(self):
        return oc.read_ledger(self.root)[1]


class Dials(Base):
    def test_four_on_a_normal_day(self):
        for i, hour in enumerate((9, 11, 13, 15)):
            self.put(t(hour), f"topic: {i}")
        with self.assertRaisesRegex(oc.Refused, "cap is 4"):
            self.put(t(17), "topic: five")

    def test_six_when_something_is_urgent(self):
        for i, hour in enumerate((9, 11, 13, 15)):
            self.put(t(hour), f"topic: {i}")
        self.put(t(17), "topic: urgent", urgency="high")
        self.put(t(19), "topic: six")
        with self.assertRaisesRegex(oc.Refused, "cap is 6"):
            self.put(t(20, 45), "topic: seven")

    def test_ninety_minutes_apart(self):
        self.put(t(10), "topic: a")
        with self.assertRaisesRegex(oc.Refused, "90 minutes apart"):
            self.put(t(11, 15), "topic: b")
        self.put(t(11, 30), "topic: b")

    def test_hours(self):
        with self.assertRaisesRegex(oc.Refused, "outside the hours"):
            self.put(t(21, 30), "topic: late")
        with self.assertRaisesRegex(oc.Refused, "outside the hours"):
            self.put(t(7), "topic: early")

    def test_not_in_the_past(self):
        with self.assertRaisesRegex(oc.Refused, "in the past"):
            self.put(t(9), "topic: a", moment=NIGHT.replace(hour=12))

    def test_dials_file_overrides(self):
        (self.root / oc.DIALS).write_text(json.dumps({"max_normal": 1, "sources": {"questions": True}}))
        dials = oc.load_dials(self.root)
        self.assertEqual((dials["max_normal"], dials["max_dense"]), (1, 6))
        self.assertTrue(dials["sources"]["questions"] and dials["sources"]["tasks"])
        self.put(t(9), "topic: a")
        with self.assertRaisesRegex(oc.Refused, "cap is 1"):
            self.put(t(12), "topic: b")

    def test_unknown_voice(self):
        with self.assertRaisesRegex(oc.Refused, "voice"):
            self.put(t(9), "topic: a", voice="hermes")


class NoRepeat(Base):
    def answered(self, item, outcome=None):
        oc.update_row(self.root, item["id"], status="sent 10:01", answered="10:20")
        if outcome:
            oc.record_outcome(self.root, item["id"], outcome, "answered, daily_logs/2026-12-03.md")

    def test_an_answered_and_closed_item_is_not_raised_again(self):
        self.answered(self.put(t(10), "Q-111"), "closed")
        later = DAY + dt.timedelta(days=30)
        with self.assertRaisesRegex(oc.Refused, "ended closed"):
            self.put(t(10), "q-111", date=later, moment=NIGHT + dt.timedelta(days=30))
        item = self.put(t(10), "Q-111", date=later, moment=NIGHT + dt.timedelta(days=30), reopen="the results came")
        self.assertIn("again: the results came", self.rows()[-1]["what"])
        self.assertEqual(item["id"], "O-20270102-1")

    def test_dropped_stays_dropped(self):
        self.answered(self.put(t(10), "task: Call the dentist"), "dropped")
        with self.assertRaisesRegex(oc.Refused, "ended dropped"):
            self.put(t(10), "task:  call the DENTIST", date=DAY + dt.timedelta(days=9), moment=NIGHT)

    def test_answered_without_outcome_must_be_settled_first(self):
        item = self.put(t(10), "topic: listening")
        self.answered(item)
        with self.assertRaisesRegex(oc.Refused, f"outcome {item['id']}"):
            self.put(t(10), "topic: listening", date=DAY + dt.timedelta(days=5), moment=NIGHT)
        oc.record_outcome(self.root, item["id"], "open", "wants to come back to it")
        self.put(t(10), "topic: listening", date=DAY + dt.timedelta(days=5), moment=NIGHT)

    def test_same_key_within_three_days_needs_a_reason(self):
        self.put(t(10), "standing: volume check")
        with self.assertRaisesRegex(oc.Refused, "--again"):
            self.put(t(10), "standing: volume check", date=DAY + dt.timedelta(days=2), moment=NIGHT)
        self.put(t(10), "standing: volume check", date=DAY + dt.timedelta(days=2), moment=NIGHT, again="asked for it")
        self.put(t(14), "standing: volume check", date=DAY + dt.timedelta(days=6), moment=NIGHT)

    def test_a_skipped_message_does_not_count_as_raised(self):
        item = self.put(t(10), "topic: a")
        oc.update_row(self.root, item["id"], status="skipped: done this morning")
        self.put(t(10), "topic: a", date=DAY + dt.timedelta(days=1), moment=NIGHT)


class Day(Base):
    def test_schedule_writes_ledger_and_today(self):
        item = self.put(t(10, 30), "task: Pay the utility bills", voice="argus", what="The utility bills, due since 19 Nov",
                        why="thirteen days overdue", source="content/tasks/todo.md")
        self.assertEqual(item["id"], "O-20261203-1")
        row = self.rows()[0]
        self.assertEqual((row["at"], row["voice"], row["status"]), ("10:30", "argus", "scheduled"))
        today = oc.section_body(oc.read_queue(self.root), "Today")
        self.assertIn("2026-12-03", today.split("\n")[0])
        self.assertIn("**O-20261203-1** · 10:30 · Argus · normal", today)
        self.assertIn("Source: content/tasks/todo.md", today)
        self.assertIn("## Standing", oc.read_queue(self.root))

    def test_newday_closes_out_and_clears_today(self):
        a, b = self.put(t(9), "topic: a"), self.put(t(11), "topic: b")
        oc.update_row(self.root, a["id"], status="sent 09:01")
        notes = oc.newday(self.root, DAY + dt.timedelta(days=1), box=False)
        rows = {r["id"]: r for r in self.rows()}
        self.assertEqual(rows[a["id"]]["answered"], "no reply")
        self.assertEqual(rows[b["id"]]["status"], "not sent")
        self.assertEqual(len(notes), 2)
        today = oc.section_body(oc.read_queue(self.root), "Today")
        self.assertNotIn("O-20261203", today)
        self.assertIn("2026-12-04", today)

    def test_newday_twice_on_one_day_keeps_the_list(self):
        self.put(t(9), "topic: a")
        self.assertEqual(oc.newday(self.root, DAY, box=False), [])
        self.assertIn("O-20261203-1", oc.section_body(oc.read_queue(self.root), "Today"))

    def test_mute_blocks_scheduling_and_is_in_the_ledger(self):
        oc.set_mute(self.root, DAY, moment=NIGHT)
        self.assertTrue(oc.is_muted(self.root, DAY))
        with self.assertRaisesRegex(oc.Refused, "muted"):
            self.put(t(10), "topic: a")
        self.assertEqual(self.rows()[0]["id"], "M-20261203")
        oc.set_mute(self.root, DAY, on=False)
        self.assertFalse(oc.is_muted(self.root, DAY))
        self.assertEqual(self.rows(), [])

    def test_pipes_in_text_do_not_break_the_table(self):
        self.put(t(10), "topic: a|b", what="one | two\nthree")
        row = self.rows()[0]
        self.assertEqual((row["key"], row["what"], row["status"]), ("topic: a/b", "one / two three", "scheduled"))

    def test_ledger_keeps_a_short_form_and_today_the_full_text(self):
        long = "The tax registration has been open since 2026-11-17. " * 6
        self.put(t(10), "task: register", what=long)
        self.assertLessEqual(len(self.rows()[0]["what"]), 142)
        self.assertTrue(self.rows()[0]["what"].endswith("…"))
        self.assertIn(long.strip(), oc.section_body(oc.read_queue(self.root), "Today"))

    def test_candidate_and_standing_lines(self):
        oc.add_candidate(self.root, "Mentioned the dentist", why="keeps forgetting it", voice="argus", moment=NIGHT)
        oc.add_candidate(self.root, "Ask how the volume is", standing=True, moment=NIGHT)
        text = oc.read_queue(self.root)
        self.assertIn("(2026-12-03) Mentioned the dentist Why: keeps forgetting it Voice: Argus.",
                      oc.section_body(text, "Candidates"))
        self.assertIn("Ask how the volume is", oc.section_body(text, "Standing"))

    def test_report_counts(self):
        a, b, c = self.put(t(9), "topic: a"), self.put(t(11), "topic: b", voice="brutus"), self.put(t(13), "topic: c")
        oc.update_row(self.root, a["id"], status="sent 09:01", answered="09:30")
        oc.record_outcome(self.root, a["id"], "closed", "done")
        oc.update_row(self.root, b["id"], status="sent 11:00", answered="no reply")
        oc.update_row(self.root, c["id"], status="skipped: covered")
        text = oc.report(self.root, DAY)
        self.assertIn("2 sent, 1 answered, 0 answered later or in another chat, 1 without a reply, 1 skipped", text)
        self.assertIn("Brutus: 1 sent, 0 answered", text)
        self.assertIn("ended closed: 1", text)
        oc.record_outcome(self.root, b["id"], "open", "answered at the evening check-in")
        self.assertIn("1 answered later or in another chat, 0 without a reply", oc.report(self.root, DAY))


class Routing(Base):
    def test_voices_without_a_sender_go_to_cronos(self):
        self.assertEqual(oc.route({"voice": "cronos"}, ["cronos"]), ("cronos", "own"))
        self.assertEqual(oc.route({"voice": "brutus"}, ["cronos"]), ("cronos", "cronos"))
        self.assertEqual(oc.route({"voice": "argus"}, ["cronos"]), ("cronos", "cronos"))

    def test_senders_get_their_own_chat(self):
        senders = ["cronos", "brutus", "argus"]
        self.assertEqual(oc.route({"voice": "brutus"}, senders), ("brutus", "own"))
        self.assertEqual(oc.route({"voice": "argus"}, senders), ("argus", "own"))
        (self.root / oc.DIALS).write_text(json.dumps({"senders": ["Cronos", "Brutus"]}))
        self.assertEqual(oc.load_dials(self.root)["senders"], ["cronos", "brutus"])

    @unittest.skipUnless(HAS_BOT, "telegram_daily.py (the optional Telegram bots) is not installed")
    def test_schedule_puts_the_reminder_in_the_senders_file(self):
        import telegram_daily as td
        (self.root / oc.DIALS).write_text(json.dumps({"senders": ["cronos", "brutus", "argus"]}))
        self.put(t(10), "topic: a", voice="brutus", box=True)
        self.put(t(12), "topic: b", voice="argus", box=True)
        with td.Reminders(self.root, "brutus") as data:
            self.assertEqual([(r["outreach"]["voice"], r["outreach"]["via"]) for r in data["items"]], [("brutus", "own")])
        with td.Reminders(self.root, "argus") as data:
            self.assertEqual([(r["outreach"]["voice"], r["outreach"]["via"]) for r in data["items"]], [("argus", "own")])
        oc.newday(self.root, DAY + dt.timedelta(days=1), box=True)
        with td.Reminders(self.root, "brutus") as data:
            self.assertEqual(data["items"][0]["status"], "cancelled")

    def test_open_message_is_taken_once_and_marks_the_answer(self):
        item = self.put(t(10), "topic: a", voice="argus")
        sent = dt.datetime.combine(DAY, t(10)).astimezone()
        oc.set_open(self.root, "argus", item["id"], "argus", "topic: a", "The bills are late.", sent)
        self.assertEqual(oc.take_open(self.root, "cronos", sent), "")
        line = oc.take_open(self.root, "argus", sent + dt.timedelta(minutes=20))
        self.assertIn("The bills are late.", line)
        self.assertEqual(self.rows()[0]["answered"], "10:20")
        self.assertEqual(oc.take_open(self.root, "argus", sent + dt.timedelta(minutes=21)), "")


class Sources(Base):
    def test_dormant_tasks(self):
        tasks = self.root / "content" / "tasks"
        tasks.mkdir(parents=True)
        (tasks / "todo.md").write_text(
            "# Todo\n\n## Today\n\n- **Old one** *(new — 2026-11-01)*\n  due: 2026-11-04 | category: work\n  Next: x\n\n"
            "- **Fresh one** *(new — 2026-10-01)*\n  due: 2026-12-20 | urgency: low\n  *2026-12-01:* touched\n\n"
            "## Learning\n\n- **Not a task source** *(new — 2026-09-01)*\n\n## Format reference\n")
        (tasks / "todo_active.md").write_text("## Active\n\n- **Active old** *(new — 2026-11-10)*\n  Next: y\n\n## Blocked\n\n- **Blocked** *(new — 2026-09-01)*\n")
        found = oc.tasks_dormant(self.root, DAY, 14)
        self.assertEqual([f["title"] for f in found], ["Old one", "Active old"])
        self.assertEqual(found[0]["age"], 32)

    def test_questions_and_deep_items(self):
        (self.root / "content" / "synthesis").mkdir(parents=True)
        (self.root / "content" / "_questions_library.md").write_text(
            "### Q-043 ANSWERED — Done -> `x`\n\n### Q-111 OPEN — How does stress show up? -> `identity/psychology.md`\n")
        (self.root / oc.DEEP_QUEUE).write_text("## 2026-11-27\n\n### Plans that stall\n\n**Q1.** x\n\nA:\n\n## Retired\n\n### Old\n")
        self.assertEqual(oc.open_questions(self.root), [{"key": "Q-111", "title": "How does stress show up?",
                                                         "file": "content/_questions_library.md"}])
        self.assertEqual([d["key"] for d in oc.deep_items(self.root)], ["deep 2026-11-27: Plans that stall"])

    def test_trace_reads_the_flags(self):
        path = self.root / "content" / "tracking" / "daily"
        path.mkdir(parents=True)
        (path / "2026.md").write_text("## Metrics\n\n| date | mood | notes |\n|---|---|---|\n| 2026-12-02 | 3 | slow start; listen ~3h |\n\n## Flags\n\n"
                                      "| date | src | yoga | lift | binge |\n|---|---|---|---|---|\n"
                                      "| 2026-12-01 | txt | - | 1 | - |\n| 2026-12-02 | txt | - | - | 1 |\n")
        days = oc.trace(self.root, DAY, days=3)
        self.assertEqual(days, [("2026-12-02", "1", "-", "-", "~3h"), ("2026-12-01", "-", "1", "-", "-"),
                                ("2026-11-30", "no row", "no row", "no row", "-")])

    def test_screentime_rows_reach_the_sheet(self):
        path = self.root / "content" / "tracking"
        path.mkdir(parents=True)
        (path / "screentime_mac.md").write_text("| date | total |\n|---|---|\n| 2026-11-01 | 1h00 | a |\n"
                                                "| 2026-12-01 | 6h10 | b |\n| 2026-12-02 | 7h45 | c |\n")
        self.assertEqual([r[2:12] for r in oc.screentime(self.root, DAY)], ["2026-12-02", "2026-12-01"])
        (self.root / oc.DIALS).write_text(json.dumps({"sources": {"calendar": False}}))
        self.assertIn("| 2026-12-02 | 7h45 | c |", oc.candidates(self.root, DAY))

    def test_open_observations_reach_the_sheet(self):
        path = self.root / "content" / "synthesis"
        path.mkdir(parents=True)
        (path / "notebook_observations.md").write_text(
            "# N\n\n## Open\n\n### late starts (2026-12-02)\nSeen: x\n\n## Answered\n\n### old one (2026-11-30)\n")
        (self.root / oc.DIALS).write_text(json.dumps({"sources": {"calendar": False}}))
        sheet = oc.candidates(self.root, DAY)
        self.assertIn("### late starts (2026-12-02)", sheet)
        self.assertNotIn("old one", sheet)

    def test_mentions_since_last_raised(self):
        (self.root / "daily_logs" / "2026-12-01.md").write_text("old: the utility bills\n")
        (self.root / "daily_logs" / "2026-12-03.md").write_text("line\n> paid the utility  bills this morning\n")
        hits = oc.mentions(self.root, "task: The utility bills", DAY)
        self.assertEqual([(h[0], h[1]) for h in hits], [("daily_logs/2026-12-03.md", 2)])

    def test_old_topics_rotate_and_leave_out_what_was_settled(self):
        folder = self.root / "content" / "positions"
        folder.mkdir(parents=True)
        for name, last in (("a", "2026-09-01"), ("b", "2026-09-01"), ("c", "2026-12-01")):
            (folder / f"position_{name}.md").write_text(f"---\ntitle: Position — {name}\nlast_updated: {last}\n---\n")
        ideas = self.root / "content" / "wisdom" / "article_ideas"
        ideas.mkdir(parents=True)
        for name in ("_index.md", "article_idea_notes_on_practice.md"):
            (ideas / name).write_text("x")
        keys = lambda date: [i["key"] for i in oc.old_topics(self.root, date, self.rows(), each=1)]  # noqa: E731
        self.assertEqual({keys(DAY)[0], keys(DAY + dt.timedelta(days=1))[0]}, {"topic: a", "topic: b"})
        self.assertEqual(keys(DAY)[1:], ["article: notes on practice"])
        item = self.put(t(9), "topic: a")
        oc.record_outcome(self.root, item["id"], "dropped", "not now")
        self.assertEqual({keys(DAY)[0], keys(DAY + dt.timedelta(days=1))[0]}, {"topic: b"})

    def test_register_entries_join_the_old_topics_unless_in_motion(self):
        (self.root / "content").mkdir()
        (self.root / oc.REGISTER).write_text(
            "# Register\n\n## Skills\n\n"
            "- **Learn pottery** — a weekend course. [L · parked on purpose · said 2026-10-04] Notes: `x`. Live: Backlog.\n"
            "- **Touch typing** — speed. [XL · in motion · said 2026-09-19] Notes: `y`. Live: none.\n"
            "- a plain line that is not an entry\n")
        found = oc.ambitions(self.root)
        self.assertEqual([(i["key"], i["note"]) for i in found], [("ambition: Learn pottery", "Skills, parked on purpose")])
        self.assertIn("ambition: Learn pottery", [i["key"] for i in oc.old_topics(self.root, DAY, self.rows())])

    def test_daily_life_offers_overdue_facts_and_open_questions(self):
        (self.root / "content" / "identity").mkdir(parents=True)
        (self.root / oc.DAILY_LIFE).write_text(
            "## Standing facts\n\n| Fact | As last stated | Confirmed | Re-check (days) | Where |\n|---|---|---|---|---|\n"
            "| Bedtime | around midnight | 2026-09-07 | 60 | `content/identity/habits.md` |\n"
            "| Walk | one hour daily | 2026-11-20 | 90 | `content/identity/habits.md` |\n"
            "| Commute | by bike | 2026-06-01 | 90 | `content/identity/habits.md` |\n\n"
            "## Not known yet\n\n### L-01 OPEN — A typical weekday -> `identity/habits.md`\n\n**A:**\n\n"
            "### L-02 ANSWERED — Languages -> `identity/profile_identity.md`\n")
        facts, asks = oc.daily_life(self.root, DAY, self.rows())
        self.assertEqual([f["key"] for f in facts], ["fact: Commute", "fact: Bedtime"])  # most overdue first
        self.assertEqual([a["key"] for a in asks], ["L-01"])
        sheet = oc.candidates(self.root, DAY)
        self.assertIn("`fact: Commute` as last stated: by bike (confirmed 2026-06-01", sheet)
        self.assertIn("`L-01` A typical weekday", sheet)
        item = self.put(t(9), "fact: Commute")  # raised today: quiet for a month, whatever the outcome
        oc.record_outcome(self.root, item["id"], "open", "re-confirmed, daily_logs/2026-12-03.md")
        self.assertEqual([f["key"] for f in oc.daily_life(self.root, DAY, self.rows())[0]], ["fact: Bedtime"])
        (self.root / oc.DIALS).write_text(json.dumps({"sources": {"calendar": False, "daily_life": False}}))
        self.assertNotIn("fact: Bedtime", oc.candidates(self.root, DAY))

    def test_forum_posts_survive_a_dead_feed(self):
        def fetch(url, query):
            if "forum-b" in url:
                raise OSError("down")
            return {"data": {"posts": {"results": [{"title": "A | B", "pageUrl": "u", "baseScore": 50, "commentCount": None,
                                                    "postedAt": "2026-12-02T10:00:00Z", "user": None}]}}}
        feeds = [{"name": "Forum A", "url": "https://forum-a.example.com/graphql", "days": 3, "limit": 25},
                 {"name": "Forum B", "url": "https://forum-b.example.com/graphql", "days": 7, "limit": 8}]
        (a, posts), (b, none) = oc.forum_posts(DAY, fetch, feeds)
        self.assertEqual((a, posts[0]["karma"], posts[0]["comments"], posts[0]["date"]), ("Forum A", 50, 0, "2026-12-02"))
        self.assertEqual((b, none), ("Forum B", None))
        self.assertEqual(oc.forum_posts(DAY, fetch), [])

    def test_candidate_sheet_respects_the_source_switches(self):
        (self.root / "content").mkdir()
        (self.root / "content" / "_questions_library.md").write_text("### Q-111 OPEN — Stress -> `x`\n")
        (self.root / oc.DIALS).write_text(json.dumps({"sources": {"calendar": False}}))
        sheet = oc.candidates(self.root, DAY)
        self.assertNotIn("Q-111", sheet)
        self.assertIn("## Standing", sheet)
        (self.root / oc.DIALS).write_text(json.dumps({"sources": {"calendar": False, "questions": True}}))
        self.assertIn("`Q-111` Stress", oc.candidates(self.root, DAY))


if __name__ == "__main__":
    unittest.main()
