#!/usr/bin/env python3
"""Tests for the daily bot's schedule, ledger and daily-log writes (no Telegram, no Claude)."""
import datetime as dt
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import telegram_daily as td  # noqa: E402

TIMES = {"morning": (dt.time(7), dt.time(12)), "evening": (dt.time(17, 30), dt.time(1))}
DAY = dt.date(2026, 11, 28)


def at(hour, minute=0, day=DAY):
    return dt.datetime.combine(day, dt.time(hour, minute)).astimezone()


def due(checkins, moment, times, since=None):
    # the bot started today unless a test says otherwise, so yesterday's absent evening is not "missed"
    return td.due_actions(checkins, moment, times, since or at(0))


class Schedule(unittest.TestCase):
    def test_nothing_before_seven(self):
        self.assertEqual(due({}, at(6, 59), TIMES), [])

    def test_morning_composed_once(self):
        self.assertEqual(due({}, at(7), TIMES), [("compose", "morning", DAY)])
        sent = {"2026-11-28/morning": {"status": "sent", "deadline": at(12).isoformat()}}
        self.assertEqual(due(sent, at(9), TIMES), [])

    def test_deadline_fires_at_noon(self):
        sent = {"2026-11-28/morning": {"status": "sent", "deadline": at(12).isoformat()}}
        self.assertEqual(due(sent, at(12), TIMES), [("deadline", "morning", DAY)])

    def test_answered_never_closes(self):
        done = {"2026-11-28/morning": {"status": "answered", "deadline": at(12).isoformat()}}
        self.assertEqual(due(done, at(13), TIMES), [])

    def test_box_down_through_the_window_is_missed(self):
        done = {"2026-11-27/evening": {"status": "answered"}}
        self.assertEqual(due(done, at(12, 30), TIMES, since=at(6, day=DAY - dt.timedelta(days=3))),
                         [("missed", "morning", DAY)])

    def test_first_start_after_send_time_is_not_missed(self):
        self.assertEqual(due({}, at(15), TIMES, since=at(14, 50)), [])

    def test_evening_deadline_is_one_am_next_day(self):
        self.assertEqual(td.window(DAY, TIMES["evening"])[1], at(1, day=DAY + dt.timedelta(days=1)))
        done = {"2026-11-28/morning": {"status": "answered"}}
        self.assertEqual(due(done, at(23, 30), TIMES), [("compose", "evening", DAY)])

    def test_evening_closes_at_one_not_before(self):
        nxt = DAY + dt.timedelta(days=1)
        ck = {"2026-11-28/morning": {"status": "answered"},
              "2026-11-28/evening": {"status": "sent", "deadline": at(1, day=nxt).isoformat()}}
        self.assertEqual(due(ck, at(0, 30, day=nxt), TIMES), [])
        self.assertEqual(due(ck, at(1, day=nxt), TIMES), [("deadline", "evening", DAY)])

    def test_no_compose_after_midnight_then_missed_at_one(self):
        nxt = DAY + dt.timedelta(days=1)
        ck = {"2026-11-28/morning": {"status": "answered"}}
        since = at(6, day=DAY - dt.timedelta(days=3))
        self.assertEqual(due(ck, at(0, 30, day=nxt), TIMES, since), [])
        self.assertEqual(due(ck, at(1, 30, day=nxt), TIMES, since), [("missed", "evening", DAY)])


class Sleep(unittest.TestCase):
    def test_sleeps_until_the_next_send_time(self):
        due = td.next_due({}, [], at(6, 50), TIMES)
        self.assertEqual(due, at(7))
        self.assertEqual(td.sleep_for(due, at(6, 50)), 600)  # capped at ten minutes
        self.assertEqual(td.sleep_for(due, at(6, 58)), 121)

    def test_deadline_and_reminder_count(self):
        ck = {"2026-11-28/morning": {"status": "sent", "deadline": at(12).isoformat()},
              "2026-11-28/evening": {"status": "answered"}}
        rem = [{"at": at(11, 55).isoformat(), "status": "pending"}, {"at": at(9).isoformat(), "status": "done"}]
        self.assertEqual(td.next_due(ck, rem, at(11, 50), TIMES), at(11, 55))
        self.assertEqual(td.next_due(ck, [], at(11, 50), TIMES), at(12))

    def test_overdue_wakes_almost_at_once(self):
        self.assertEqual(td.sleep_for(at(9), at(9, 0) + dt.timedelta(seconds=5)), 1.0)


class Writes(unittest.TestCase):
    def test_ledger_rows_in_order_and_updated(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "content/tracking").mkdir(parents=True)
            td.set_ledger(root, DAY, "morning", "answered 07:40")
            td.set_ledger(root, DAY - dt.timedelta(days=1), "evening", "incomplete")
            td.set_ledger(root, DAY, "evening", "late 22:15")
            rows = [l for l in (root / td.LEDGER).read_text().splitlines() if l.startswith("| 2026")]
            self.assertEqual(rows, ["| 2026-11-27 |  | incomplete |  |", "| 2026-11-28 | answered 07:40 | late 22:15 |  |"])

    def test_daily_log_created_then_appended(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "daily_logs").mkdir()
            td.append_daily_log(root, at(12), "Morning check-in: no answer", "Body.", "`x`")
            td.append_daily_log(root, at(22), "Evening check-in: no answer", "Body.", "`x`")
            text = (root / "daily_logs/2026-11-28.md").read_text()
            self.assertTrue(text.startswith("---\ntitle: Daily Log - 2026-11-28"))
            self.assertEqual(text.count("- telegram-daily - "), 2)


class ChatSession(unittest.TestCase):
    def bot(self, root):
        cfg = td.Config({"DAILY_TELEGRAM_BOT_TOKEN": "x", "DAILY_ALLOWED_USERS": "1",
                         "DAILY_BRIDGE_ENV": "/nonexistent", "DAILY_ENV": "/nonexistent"})
        bot = td.Bot(cfg, root)
        bot.sent = []
        bot.send = lambda text, silent=False: None if silent else bot.sent.append(text)
        return bot

    def test_new_and_model_words(self):
        with tempfile.TemporaryDirectory() as d:
            bot = self.bot(Path(d))
            bot.state["chat"] = {"session": "abc", "model": None, "effort": None}
            self.assertEqual(bot.directives("New. Sonnet. what's on today"), "what's on today")
            self.assertEqual(bot.state["chat"], {"session": None, "model": "sonnet", "effort": None})
            self.assertEqual(bot.directives("high effort"), "")
            self.assertEqual(bot.state["chat"]["effort"], "high")
            self.assertTrue(bot.sent and "high effort" in bot.sent[-1])
            self.assertEqual(bot.directives("Newer thoughts on X"), "Newer thoughts on X")

    def test_reply_marks_checkin_answered_once(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "content/tracking").mkdir(parents=True)
            bot = self.bot(root)
            bot.state["checkins"] = {"2026-11-28/evening": {"status": "sent", "sent_at": at(17, 30).isoformat(),
                                                            "deadline": at(1, day=DAY + dt.timedelta(days=1)).isoformat()}}
            first = bot.context_line(at(18))
            self.assertIn("answering the evening check-in of 2026-11-28]", first)
            self.assertIn("continues]", bot.context_line(at(18, 5)))
            self.assertEqual(bot.context_line(at(23)), "[Cronos · Sat 28 Nov 23:00]")
            self.assertIn("| 2026-11-28 |  | answered 18:00 |", (root / td.LEDGER).read_text())


class ReminderTimes(unittest.TestCase):
    def test_parse_when(self):
        self.assertEqual(td.parse_when("15:00", at(14)), at(15))
        self.assertEqual(td.parse_when("09:00", at(14)), at(9, day=DAY + dt.timedelta(days=1)))
        self.assertEqual(td.parse_when("2026-11-30 08:15", at(14)), at(8, 15, day=dt.date(2026, 11, 30)))
        with self.assertRaises(ValueError):
            td.parse_when("tomorrow", at(14))

    def test_repeats(self):
        fri = dt.date(2026, 11, 27)
        self.assertEqual(td.next_time(at(9, day=fri), "weekdays", at(9, 1, day=fri)), at(9, day=dt.date(2026, 11, 30)))
        self.assertEqual(td.next_time(at(9, day=fri), "daily", at(9, 1, day=fri)), at(9))
        # a box that was down three days skips to the next one ahead, no catch-up burst
        self.assertEqual(td.next_time(at(9, day=fri), "daily", at(12, day=dt.date(2026, 11, 30))),
                         at(9, day=dt.date(2026, 12, 1)))

    def test_due(self):
        items = [{"id": 1, "at": at(9).isoformat(), "status": "pending"},
                 {"id": 2, "at": at(11).isoformat(), "status": "pending"},
                 {"id": 3, "at": at(8).isoformat(), "status": "done"}]
        self.assertEqual([r["id"] for r in td.due_reminders(items, at(10))], [1])

    def test_cli_add_list_cancel(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            root, out = Path(d), io.StringIO()
            old, td.BRIDGE = td.BRIDGE, root  # pretend this is the box
            try:
                with contextlib.redirect_stdout(out):
                    td.remind_cli(["2099-01-01 10:00", "call", "the", "dentist"], root)
                    td.remind_cli(["2099-01-02 09:00", "--run", "--repeat", "weekdays", "check", "the", "plan"], root)
                    td.remind_cli(["--cancel", "1"], root)
                    td.remind_cli(["--list"], root)
            finally:
                td.BRIDGE = old
            text = out.getvalue()
            self.assertIn("cancelled #1: call the dentist", text)
            self.assertIn("#2 2099-01-02 09:00 (weekdays) [run]: check the plan", text)


class Standing(unittest.TestCase):
    def test_seed_once_at_the_next_time(self):
        data = {"next_id": 5, "items": []}
        self.assertEqual(td.seed_standing(data, {"timesheet": dt.time(22)}, at(14)), ["timesheet"])
        item = data["items"][0]
        self.assertEqual((item["id"], item["at"], item["run"], item["repeat"]), (5, at(22).isoformat(timespec="minutes"), True, "daily"))
        self.assertEqual(td.seed_standing(data, {"timesheet": dt.time(22)}, at(15)), [])   # no duplicate
        item["status"] = "firing"
        self.assertEqual(td.seed_standing(data, {"timesheet": dt.time(22)}, at(22, 1)), [])  # mid-run counts
        item["status"] = "cancelled"   # cancelling only lasts until the next wake; past 22:00 it goes to tomorrow
        td.seed_standing(data, {"timesheet": dt.time(22)}, at(22, 30))
        self.assertEqual(data["items"][-1]["at"], at(22, day=DAY + dt.timedelta(days=1)).isoformat(timespec="minutes"))

    def test_config(self):
        cronos = td.Config({"DAILY_PERSONA": "cronos", "DAILY_BRIDGE_ENV": "/nonexistent", "DAILY_ENV": "/nonexistent"})
        self.assertEqual(cronos.standing, {"timesheet": dt.time(22)})
        off = td.Config({"DAILY_PERSONA": "cronos", "DAILY_TIMESHEET": "off", "DAILY_BRIDGE_ENV": "/nonexistent",
                         "DAILY_ENV": "/nonexistent"})
        self.assertEqual(off.standing, {})
        brutus = td.Config({"DAILY_PERSONA": "brutus", "DAILY_BRIDGE_ENV": "/nonexistent", "DAILY_ENV": "/nonexistent"})
        self.assertEqual(brutus.standing, {})

    def test_skip_reason(self):
        self.assertEqual(td.skip_reason("SKIP: no work today"), "no work today")
        self.assertIsNone(td.skip_reason("Today's work: 6 h ..."))
        self.assertIsNone(td.skip_reason(None))


class BotEdits(unittest.TestCase):
    def test_lists_only_flagged_droplet_commits_to_review_paths(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            git = lambda *a, email="desk@x": subprocess.run(  # noqa: E731
                ["git", "-c", f"user.email={email}", "-c", "user.name=n", *a], cwd=root, check=True, capture_output=True)
            git("init", "-q")
            for path, email, msg in ((".claude/skills/calendar/SKILL.md", td.BOT_EMAIL, "feat(calendar): name blocks\n\nReview: yes"),
                                     (".claude/tools/outreach.py", td.BOT_EMAIL, "fix(outreach): internal tweak"),
                                     ("daily_logs/2026-12-01.md", td.BOT_EMAIL, "docs(daily): log\n\nReview: yes"),
                                     ("_prompts/persona_cronos.md", "desk@x", "desk edit\n\nReview: yes"),
                                     ("content/x/CLAUDE.md", td.BOT_EMAIL, "docs: module rule\n\nReview: yes"),
                                     ("repos/client_work/CLAUDE.md", td.BOT_EMAIL, "vps sync: mirror\n\nReview: yes"),
                                     # the box hook appends the tier as its own paragraph, below the flag
                                     ("content/identity/psychology.md", td.BOT_EMAIL,
                                      "docs(identity): a reading\n\nReview: yes\nCo-Authored-By: x\n\nRun-Model: opus/xhigh\nRun-Tier: deep"),
                                     ("content/identity/habits.md", td.BOT_EMAIL, "docs(habits): asked for"),
                                     ("content/synthesis/queue_deep_integration.md", td.BOT_EMAIL, "docs: queued\n\nReview: yes")):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text("x")
                git("add", "-A")
                git("commit", "-qm", msg, email=email)
            edits = td.bot_edits(root, at(0, day=dt.date(2000, 1, 1)))
            self.assertEqual([e[1] for e in edits],
                             ["docs(identity): a reading", "docs: module rule", "feat(calendar): name blocks"])
            digest = td.edits_digest(edits)
            self.assertIn("• feat(calendar): name blocks", digest.splitlines()[1])
            self.assertEqual(td.edits_digest([]), "")


class Outreach(unittest.TestCase):
    """A scheduled outreach item fired by the bot: mute, skip, send, and the answer mark (Claude and Telegram faked)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "_prompts").mkdir()
        cfg = td.Config({"DAILY_TELEGRAM_BOT_TOKEN": "x", "DAILY_ALLOWED_USERS": "1",
                         "DAILY_BRIDGE_ENV": "/nonexistent", "DAILY_ENV": "/nonexistent"})
        cfg.sync_script = ""
        self.bot = td.Bot(cfg, self.root)
        self.sent = []
        self.bot.send = lambda text, silent=False: None if silent else self.sent.append(text)
        self.prompts = []
        self.answer = "Three hours of audio yesterday. Was that the plan?"
        self._run, self._typing = td.claude_run, td.Typing
        td.claude_run = lambda cfg, root, prompt, **kw: (self.prompts.append(prompt) or (self.answer, "sess-1", ""))
        td.Typing = lambda *a, **kw: __import__("contextlib").nullcontext()
        self.day = td.now().date() + dt.timedelta(days=1)
        self.item = td.oc.schedule(self.root, self.day, dt.time(10), "cronos", "topic: listening", "the listening figure",
                                   "three days in a row", source="content/tracking/daily/2026.md", box=False)

    def tearDown(self):
        td.claude_run, td.Typing = self._run, self._typing
        self.tmp.cleanup()

    def row(self):
        return td.oc.read_ledger(self.root)[1][0]

    def fire(self, minutes_late=0):
        due = td.now() - dt.timedelta(minutes=minutes_late)
        self.bot.outreach(self.item, td.now(), due, "")

    def test_sent_and_recorded(self):
        self.fire()
        self.assertEqual(self.sent, [self.answer])
        self.assertRegex(self.row()["status"], r"^sent \d\d:\d\d$")
        self.assertIn("Key: topic: listening", self.prompts[0])
        self.assertIn("protocol_outreach.md", self.prompts[0])
        self.assertEqual(self.bot.chat()["session"], "sess-1")
        self.assertTrue(td.oc.open_path(self.root, "cronos").exists())

    def test_the_next_message_marks_it_answered_once(self):
        self.fire()
        line = td.oc.take_open(self.root, "cronos", td.now())
        self.assertIn(self.item["id"], line)
        self.assertIn("§When the user answers", line)
        self.assertRegex(self.row()["answered"], r"^\d\d:\d\d$")
        self.assertEqual(td.oc.take_open(self.root, "cronos", td.now()), "")

    def test_a_message_many_hours_later_is_not_the_answer(self):
        self.fire()
        self.assertEqual(td.oc.take_open(self.root, "cronos", td.now() + dt.timedelta(hours=7)), "")
        self.assertEqual(self.row()["answered"], "")

    def test_skip_sends_nothing(self):
        self.answer = "SKIP: the user already logged the listening this morning"
        self.fire()
        self.assertEqual(self.sent, [])
        self.assertEqual(self.row()["status"], "skipped: the user already logged the listening this morning")
        self.assertFalse(td.oc.open_path(self.root, "cronos").exists())

    def test_muted_day_runs_nothing(self):
        td.oc.set_mute(self.root, td.now().date())
        self.fire()
        self.assertEqual((self.sent, self.prompts), ([], []))
        self.assertEqual([r["status"] for r in td.oc.read_ledger(self.root)[1] if r["id"] == self.item["id"]], ["muted"])

    def test_three_hours_late_is_not_sent(self):
        self.fire(minutes_late=181)
        self.assertEqual((self.sent, self.prompts), ([], []))
        self.assertEqual(self.row()["status"], "not sent")

    def test_failed_run_sends_nothing_and_says_so_in_the_ledger(self):
        td.claude_run = lambda *a, **kw: (None, None, "timed out")
        self.fire()
        self.assertEqual(self.sent, [])
        self.assertEqual(self.row()["status"], "failed: timed out")

    def test_another_voice_is_named_and_briefed(self):
        self.item["voice"] = "argus"
        self.fire()
        self.assertTrue(self.sent[0].startswith("Argus: Three hours"))
        self.assertIn("persona_argus.md", self.prompts[0])
        self.assertEqual(td.outreach_verdict("brutus", "Brutus here. A question."), ("", "Brutus here. A question."))

    def test_the_argus_bot_sends_argus_items_in_its_own_chat(self):
        self.item["voice"] = "argus"
        self.bot.cfg.persona, self.bot.cfg.name = "argus", "Argus"
        self.fire()
        self.assertEqual(self.sent, [self.answer])   # no name in front: their own chat
        self.assertIn(self.item["id"], td.oc.take_open(self.root, "argus", td.now()))


class AckAndVoice(unittest.TestCase):
    """The receipt line, the default model per bot and the ElevenLabs word."""

    class FakeTg:
        def __init__(self):
            self.calls, self.media = [], []

        def call(self, method, **params):
            self.calls.append((method, params))
            return {"message_id": 7}

        def send_media(self, chat, path, kind):
            self.media.append(kind)

    def bot(self, root, persona="cronos"):
        cfg = td.Config({"DAILY_PERSONA": persona, "DAILY_TELEGRAM_BOT_TOKEN": "x", "DAILY_ALLOWED_USERS": "1",
                         "DAILY_BRIDGE_ENV": "/nonexistent", "DAILY_ENV": "/nonexistent"})
        bot = td.Bot(cfg, root)
        bot.sent, bot.tg = [], self.FakeTg()
        bot.receipts = []
        bot.send = lambda text, silent=False, content=True: (bot.receipts if silent else bot.sent).append(text)
        bot.sync = lambda: None
        return bot

    def test_default_models(self):
        cfg = lambda p, **e: td.Config({"DAILY_PERSONA": p, "DAILY_TELEGRAM_BOT_TOKEN": "x",  # noqa: E731
                                        "DAILY_BRIDGE_ENV": "/nonexistent", "DAILY_ENV": "/nonexistent", **e})
        self.assertEqual((cfg("cronos").model, cfg("cronos").effort), ("sonnet", "medium"))
        self.assertEqual((cfg("brutus").model, cfg("brutus").effort), ("fable", "high"))
        self.assertEqual(cfg("cronos", DAILY_MODEL="opus").model, "opus")
        self.assertEqual(td.model_label("opus", "medium"), "Opus · medium effort")
        self.assertEqual(td.model_label("haiku", "high"), "Haiku")

    def test_elevenlabs_word(self):
        self.assertEqual(td.tts.peel_trigger("ElevenLabs. how was today"), (True, "how was today"))
        self.assertEqual(td.tts.peel_trigger("Eleven Labs, hi"), (True, "hi"))
        self.assertEqual(td.tts.peel_trigger("Elevenlabsy"), (False, "Elevenlabsy"))
        with tempfile.TemporaryDirectory() as d:
            bot = self.bot(Path(d))
            self.assertEqual(bot.directives("New. ElevenLabs. Opus. what now"), "what now")
            self.assertTrue(bot.speak)
            self.assertEqual(bot.state["chat"]["model"], "opus")

    def test_settings_at_the_end(self):
        tail = td.split_tail
        self.assertEqual(tail("What now? Opus high effort. ElevenLabs."),
                         ({"model": "opus", "effort": "high", "control": None}, True, "What now?"))
        self.assertEqual(tail("Plan my evening.\nEleven Labs")[1:], (True, "Plan my evening."))
        self.assertEqual(tail("Plan my evening. 11Labs")[1:], (True, "Plan my evening."))
        self.assertEqual(tail("Think about it. Fable, extra high.")[0]["effort"], "xhigh")
        self.assertEqual(tail("Start over. New.")[0]["control"], "new")
        for keep in ("Which is better, Fable or Opus?", "I prefer Sonnet.", "Opus", "Call the eleven labs people.",
                     "Done. Ingest.", "Thanks. High time we left."):
            self.assertIsNone(tail(keep), keep)
        with tempfile.TemporaryDirectory() as d:
            bot = self.bot(Path(d))
            self.assertEqual(bot.directives("How was the day? Fable. High effort. ElevenLabs."), "How was the day?")
            self.assertTrue(bot.speak)
            self.assertEqual((bot.state["chat"]["model"], bot.state["chat"]["effort"]), ("fable", "high"))
            bot.state["chat"]["session"] = "s1"
            self.assertEqual(bot.directives("Fresh start please. New. Sonnet."), "Fresh start please.")
            self.assertEqual((bot.state["chat"]["session"], bot.state["chat"]["model"]), (None, "sonnet"))

    def test_reply_sends_a_silent_receipt_just_before_the_answer(self):
        with tempfile.TemporaryDirectory() as d:
            bot = self.bot(Path(d), "brutus")
            bot.speak = True
            spoken = []
            real_run, real_synth = td.claude_run, td.tts.synthesize

            def run(*a, stats=None, **k):
                td.rr.merge(stats, {"read": ["a.md", "b.md", "c.md"], "wrote": ["c.md", "daily_logs/x.md"],
                                    "google": 1})
                return "The answer.", "s1", ""
            try:
                td.claude_run = run
                td.tts.synthesize = lambda text, bot_name, folder: spoken.append((text, bot_name)) or [("f", "voice")]
                bot.reply(["hello"], [])
            finally:
                td.claude_run, td.tts.synthesize = real_run, real_synth
            self.assertEqual([m for m, _ in bot.tg.calls if m in ("sendMessage", "editMessageText")], [])
            self.assertEqual(len(bot.receipts), 1)
            self.assertRegex(bot.receipts[0], r"^Fable · high effort · \d+s\nread 3 files\nwrote 1 log file\nwrote 1 working file\n1 Google edit$")
            self.assertEqual(bot.sent, ["The answer."])
            self.assertEqual((spoken, bot.tg.media, bot.speak), ([("The answer.", "brutus")], ["voice"], False))

    def test_bare_elevenlabs_reads_out(self):
        """ElevenLabs on its own: as a reply it reads that message out; with an answer
        still owed it makes that answer spoken; otherwise it reads out the last real answer."""
        me = {"from": {"id": 1}, "chat": {"id": 1, "type": "private"}}
        long_answer = "A real answer. " * 20
        self.assertTrue(td.tts.only_trigger("11 laps."))
        self.assertTrue(td.tts.only_trigger(" Eleven Labs! "))
        self.assertFalse(td.tts.only_trigger("11 laps around the lake"))
        self.assertEqual(td.split_tail("What now? 11 laps.")[1:], (True, "What now?"))
        with tempfile.TemporaryDirectory() as d:
            bot = self.bot(Path(d))
            bot.take(dict(me, text="11Labs"))
            self.assertEqual((bot.jobs, bot.sent), ([], ["Nothing of mine to read out yet."]))
            bot.state["last_content"] = long_answer
            bot.take(dict(me, text="ElevenLabs."))
            self.assertEqual(bot.jobs.pop(), ("say", long_answer, None))
            bot.take(dict(me, text="11 laps", reply_to_message={"from": {"id": 5, "is_bot": True}, "text": "That one."}))
            self.assertEqual(bot.jobs.pop(), ("say", "That one.", None))
            self.assertEqual(bot.pending, [])
            # a question, a pause, then the word: the next answer is spoken, nothing is read out now
            bot.running = True
            bot.take(dict(me, text="Eleven labs"))
            self.assertEqual((bot.jobs, bot.pending, bot.speak), ([], [], True))
            self.assertFalse(bot.stop.is_set())   # the run in flight is not cut for it

    def test_elevenlabs_in_a_later_message_of_the_batch(self):
        """The word at the end of a message that folds into a run, or joins a batch, still counts."""
        me = {"from": {"id": 1}, "chat": {"id": 1, "type": "private"}}
        with tempfile.TemporaryDirectory() as d:
            bot = self.bot(Path(d))
            bot.take(dict(me, text="First thought."))
            bot.take(dict(me, text="New idea, and one more thing. 11 laps."))
            self.assertEqual(bot.pending, ["First thought.", "New idea, and one more thing."])
            self.assertTrue(bot.speak)
            self.assertIsNone(bot.state.get("chat", {}).get("session", None))

    def test_word_during_the_run_makes_its_answer_spoken(self):
        with tempfile.TemporaryDirectory() as d:
            bot = self.bot(Path(d))
            spoken = []
            real_run, real_synth = td.claude_run, td.tts.synthesize

            def run(*a, **k):
                bot.take({"from": {"id": 1}, "chat": {"id": 1, "type": "private"}, "text": "11 laps"})
                return "The answer.", "s1", ""
            try:
                td.claude_run = run
                td.tts.synthesize = lambda text, bot_name, folder: spoken.append(text) or [("f", "voice")]
                bot.reply(["hello"], [])
            finally:
                td.claude_run, td.tts.synthesize = real_run, real_synth
            self.assertEqual((spoken, bot.speak, bot.running), (["The answer."], False, False))

    def test_send_remembers_the_last_real_answer(self):
        with tempfile.TemporaryDirectory() as d:
            bot = self.bot(Path(d))
            del bot.send
            bot.tg.send = lambda chat, text, silent=False: None
            bot.send("x" * 300)
            bot.send("short")
            bot.send("⚠️ " + "y" * 300)
            bot.send("z" * 300, silent=True)
            bot.send("w" * 300, content=False)
            self.assertEqual(bot.state["last_content"], "x" * 300)

    def test_stranger_alert(self):
        """A message from anyone off the allowed list warns the owner, throttled per sender."""
        stranger = {"from": {"id": 99, "first_name": "Eve", "username": "eve"}, "chat": {"id": 99, "type": "private"},
                    "text": "let me in <b>now</b>"}
        with tempfile.TemporaryDirectory() as d:
            bot = self.bot(Path(d))
            bot.take(stranger)
            bot.take(dict(stranger, text="second"))
            bot.take({"from": {"id": 98, "first_name": "Mal"}, "chat": {"id": -5, "type": "group", "title": "G"},
                      "voice": {"file_id": "v"}})
            alerts = [p for m, p in bot.tg.calls if m == "sendMessage"]
            self.assertEqual(len(alerts), 2)   # the second message from 99 is held back
            self.assertEqual(alerts[0]["chat_id"], 1)
            self.assertNotIn("parse_mode", alerts[0])
            self.assertEqual(alerts[0]["text"], 'Hey, someone just tried to reach me.\n\nFrom: Eve (@eve), user ID 99\n'
                                                'Message: "let me in <b>now</b>"')
            self.assertIn('Mal, user ID 98, in the group "G"', alerts[1]["text"])
            self.assertTrue(alerts[1]["text"].endswith("Message: [voice]"))
            bot.strangers[99][0] -= td.STRANGER_QUIET
            bot.take(dict(stranger, text="third"))
            self.assertIn("(+1 earlier message from them", bot.tg.calls[-1][1]["text"])
            bot.take({"from": {"id": 1}, "chat": {"id": -5, "type": "group"}, "text": "me, in a group"})
            self.assertEqual(len([m for m, _ in bot.tg.calls if m == "sendMessage"]), 3)
            self.assertEqual(bot.sent, [])

    def test_speakable_and_chunks(self):
        text = td.tts.speakable("## Head\n- **bold** [link](http://x.y)\n```\ncode\n```\nEnd.")
        self.assertEqual(text, "Head\nbold link\n \nEnd.".replace("\n \n", "\n \n"))
        parts = td.tts.chunks("A. " * 3000)
        self.assertTrue(all(len(p) <= td.tts.CHUNK for p in parts) and len(parts) >= 2)


class Personas(unittest.TestCase):
    def cfg(self, persona, **extra):
        return td.Config({"DAILY_PERSONA": persona, "DAILY_TELEGRAM_BOT_TOKEN": "x", "DAILY_ALLOWED_USERS": "1",
                          "DAILY_BRIDGE_ENV": "/nonexistent", "DAILY_ENV": "/nonexistent", **extra})

    def test_brutus_has_only_the_sunday_weekly_review(self):
        cfg = self.cfg("brutus")
        self.assertEqual((cfg.name, sorted(cfg.times), cfg.weekdays, cfg.state_file),
                         ("Brutus", ["weekly"], {"weekly": 6}, "state_telegram_brutus.json"))
        sunday, saturday, monday = dt.date(2026, 12, 6), dt.date(2026, 12, 5), dt.date(2026, 12, 7)
        due = lambda moment, ck=None: td.due_actions(ck or {}, moment, cfg.times, at(0, day=saturday), cfg.weekdays)  # noqa: E731
        self.assertEqual(due(at(12, day=saturday)), [])
        self.assertEqual(due(at(10, 59, day=sunday)), [])
        self.assertEqual(due(at(11, day=sunday)), [("compose", "weekly", sunday)])
        self.assertEqual(td.window(sunday, cfg.times["weekly"])[1], at(0, day=monday))
        sent = {"2026-12-06/weekly": {"status": "sent", "deadline": at(0, day=monday).isoformat()}}
        self.assertEqual(due(at(23, 59, day=sunday), sent), [])
        self.assertEqual(due(at(0, day=monday), sent), [("deadline", "weekly", sunday)])
        self.assertEqual(due(at(0, 30, day=monday)), [("missed", "weekly", sunday)])
        self.assertEqual(td.next_due({}, [], at(12, day=saturday), cfg.times, cfg.weekdays), at(11, day=sunday))
        self.assertIsNone(td.next_due({}, [], at(12, day=monday), cfg.times, cfg.weekdays))

    def test_a_message_days_later_does_not_answer_an_incomplete_review(self):
        with tempfile.TemporaryDirectory() as d:
            bot = td.Bot(self.cfg("brutus"), Path(d))
            sunday, monday = dt.date(2026, 12, 6), dt.date(2026, 12, 7)
            ck = {"status": "incomplete", "sent_at": at(11, day=sunday).isoformat(), "deadline": at(0, day=monday).isoformat()}
            bot.state["checkins"] = {"2026-12-06/weekly": dict(ck)}
            self.assertEqual(bot.context_line(at(15, day=dt.date(2026, 12, 9))), "[Brutus · Wed 09 Dec 15:00]")
            self.assertEqual(bot.state["checkins"]["2026-12-06/weekly"]["status"], "incomplete")
            line = bot.context_line(at(9, day=monday))
            self.assertIn("answering the weekly review of 2026-12-06, after its deadline", line)
            self.assertIn("late 09:00", (Path(d) / td.LEDGER).read_text())

    def test_weekly_opener_waits_for_a_live_conversation(self):
        with tempfile.TemporaryDirectory() as d:
            bot = td.Bot(self.cfg("brutus"), Path(d))
            sunday = dt.date(2026, 12, 6)
            bot.state["since"] = at(0, day=sunday).isoformat()
            real = td.now
            try:
                td.now = lambda: at(11, day=sunday)
                bot.state["last_message_at"] = at(10, 45, day=sunday).isoformat()
                bot.schedule()
                self.assertEqual(bot.jobs, [])
                self.assertEqual(bot.state["checkins"]["2026-12-06/weekly"]["status"], "deferred")
                self.assertEqual(td.next_due(bot.state["checkins"], [], at(11, 1, day=sunday), bot.cfg.times, bot.cfg.weekdays),
                                 at(12, day=sunday))
                td.now = lambda: at(11, 30, day=sunday)
                bot.schedule()
                self.assertEqual(bot.jobs, [])                       # the hour is not up
                td.now = lambda: at(12, day=sunday)
                bot.state["last_message_at"] = at(11, 50, day=sunday).isoformat()
                bot.schedule()                                       # still talking: another hour
                self.assertEqual((bot.jobs, bot.state["checkins"]["2026-12-06/weekly"]["until"][11:16]), ([], "13:00"))
                td.now = lambda: at(13, day=sunday)
                bot.schedule()                                       # quiet for more than 30 minutes: it goes out
                self.assertEqual(bot.jobs, [("compose", "weekly", sunday)])
            finally:
                td.now = real

    def test_weekly_column_joins_an_older_ledger(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / td.LEDGER
            path.parent.mkdir(parents=True)
            path.write_text("---\nlast_updated: 2026-11-27\n---\n\n| date | morning | evening |\n|---|---|---|\n"
                            "| 2026-12-06 | answered 08:00 | |\n")
            td.set_ledger(root, dt.date(2026, 12, 6), "weekly", "incomplete")
            td.set_ledger(root, dt.date(2026, 12, 13), "weekly", "answered 12:10")
            text = path.read_text()
            self.assertIn("| date | morning | evening | weekly |\n|---|---|---|---|", text)
            self.assertIn("| 2026-12-06 | answered 08:00 |  | incomplete |", text)
            self.assertIn("| 2026-12-13 |  |  | answered 12:10 |", text)
        self.assertEqual(sorted(self.cfg("cronos").times), ["evening", "morning"])

    def test_frame_names_the_persona(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "_prompts").mkdir()
            (root / "_prompts" / "persona_brutus.md").write_text("---\ntitle: x\n---\n\nYou are Brutus.\n")
            frame = td.system_frame(root, self.cfg("brutus"))
            self.assertIn("# This chat: Brutus", frame)
            self.assertIn("remind --bot brutus", frame)
            self.assertNotIn("check-in;", frame)
            self.assertIn("weekly review", frame)
            self.assertTrue(frame.rstrip().endswith("You are Brutus."))
            self.assertIn("opens a check-in", td.system_frame(root, self.cfg("cronos")))

    def steward_root(self, d):
        root = Path(d)
        (root / "_prompts").mkdir()
        (root / "_prompts" / "persona_brutus.md").write_text("---\ntitle: x\n---\n\nBlunt before gentle.\n")
        (root / "_steward").mkdir()
        (root / "_steward" / "prompt_steward.md").write_text("---\ntitle: p\n---\n\nYou are Brutus, the steward.\n")
        (root / "_steward" / "soul_steward.md").write_text("I am Brutus.\n")
        return root

    def test_brutus_with_a_memory_folder_gets_its_own_whole_prompt(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.steward_root(d)
            frame = td.system_frame(root, self.cfg("brutus"))
            self.assertTrue(frame.startswith("You are Brutus, the steward."))
            for piece in ("This seat: your Telegram chat", "remind --bot brutus", "weekly review", "I am Brutus.",
                          "Blunt before gentle."):
                self.assertIn(piece, frame)
            self.assertNotIn("second chat with the same work", frame)
            self.assertIn("# This chat: Cronos", td.system_frame(root, self.cfg("cronos")))   # the others keep theirs

    def test_brutus_chat_is_logged_and_new_ends_the_conversation(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.steward_root(d)
            cfg = self.cfg("brutus")
            cfg.sync_script = ""
            state = root / ".local_conversations" / "telegram"
            state.mkdir(parents=True)   # the bot's state from before it ran as the steward
            (state / cfg.state_file).write_text('{"chat": {"session": "old-session", "model": null, "effort": null}}')
            bot, sent, prompts = td.Bot(cfg, root), [], []
            bot.send = lambda text, silent=False, content=True: None if silent else sent.append(text)
            self.assertIsNone(bot.chat()["session"])   # a session begun under the old prompt is not resumed
            real_run, real_typing, real_digest = td.claude_run, td.Typing, td.st.digest
            resumed = []
            td.claude_run = lambda cfg, root, prompt, **kw: (prompts.append(prompt) or resumed.append(kw.get("resume"))
                                                             or ("I heard you.", "sess-2", ""))
            td.Typing = lambda *a, **kw: __import__("contextlib").nullcontext()
            td.st.digest = lambda root, **kw: (1, "wrote one digest")
            try:
                bot.reply(["Is a promise to myself a promise?"], [])
                self.assertEqual(resumed, [None])   # the old session is not resumed under the new prompt
                td.st.append(root, "user", "desk", "a word at the desk")
                bot.reply(["Back on the phone."], [])
                self.assertEqual(resumed[-1], "sess-2")
                self.assertIn("a word at the desk", prompts[-1])
                self.assertNotIn("Is a promise to myself", prompts[-1])
                entries = td.st.open_conversation(root)["entries"]
                self.assertEqual([(e["speaker"], e["seat"]) for e in entries],
                                 [("User", "telegram"), ("Brutus", "telegram"), ("User", "desk"),
                                  ("User", "telegram"), ("Brutus", "telegram")])
                rest = bot.directives("new What about the oath?")
                self.assertEqual(rest.strip(), "What about the oath?")
                self.assertEqual(bot.chat()["session"], None)
                self.assertEqual(bot.jobs[-1][0], "digest")
                self.assertEqual(td.st.open_conversation(root)["entries"], [])
                self.assertEqual(len(td.st.pending(root)), 1)
            finally:
                td.claude_run, td.Typing, td.st.digest = real_run, real_typing, real_digest

    def test_other_bots_keep_no_chat_log(self):
        with tempfile.TemporaryDirectory() as d:
            root = self.steward_root(d)
            cfg = self.cfg("cronos")
            cfg.sync_script = ""
            bot = td.Bot(cfg, root)
            bot.chatlog("user", "not the steward's chat")
            self.assertEqual(td.st.count(root), 0)

    def test_each_bot_has_its_own_reminder_file(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(td.reminders_path(Path(d)).name, "reminders_cronos.json")
            self.assertEqual(td.reminders_path(Path(d), "brutus").name, "reminders_brutus.json")


FAKE_CLAUDE = r"""#!/usr/bin/env python3
import json, sys, time
sys.stdin.read()
def say(event):
    print(json.dumps(event), flush=True)
say({"type": "system", "subtype": "init", "session_id": "fake-sess"})
import os, pathlib   # what the run_receipt hooks would have written for the Read below
os.makedirs(".local_conversations/receipts", exist_ok=True)
pathlib.Path(".local_conversations/receipts/fake-sess.json").write_text(
    json.dumps({"started": time.time(), "read": ["a.md"]}))
say({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": "Read",
                                                   "input": {"file_path": "a.md"}}]}})
time.sleep(float(sys.argv[sys.argv.index("--tool-seconds") + 1]) if "--tool-seconds" in sys.argv else 1.5)
say({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1"}]}})
time.sleep(30)   # the model thinking towards its next step
say({"type": "result", "result": "done", "session_id": "fake-sess"})
"""


class FoldIn(unittest.TestCase):
    """A message during a run stops it between tool calls; the next run answers both."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        (bin_dir / "claude").write_text(FAKE_CLAUDE)
        (bin_dir / "claude").chmod(0o755)
        self.path = td.os.environ["PATH"]
        td.os.environ["PATH"] = f"{bin_dir}:{self.path}"
        self.cfg = td.Config({"DAILY_PERSONA": "argus", "TELEGRAM_BOT_TOKEN": "x", "DAILY_ALLOWED_USERS": "1",
                              "DAILY_BRIDGE_ENV": "/nonexistent", "DAILY_ENV": "/nonexistent"})

    def tearDown(self):
        td.os.environ["PATH"] = self.path
        self.tmp.cleanup()

    def test_stop_waits_for_the_running_tool_then_ends_the_run(self):
        stop, stats = td.threading.Event(), {}
        td.threading.Timer(0.7, stop.set).start()   # while the Read is still running
        started = td.time.monotonic()
        text, session, detail = td.claude_run(self.cfg, self.root, "hi", stats=stats, stop=stop)
        took = td.time.monotonic() - started
        self.assertEqual((text, session, detail), (None, "fake-sess", "folded"))
        self.assertGreater(took, 1.2)    # not before the tool finished
        self.assertLess(took, 10)        # not after the 30 s of "thinking"
        self.assertEqual(stats["read"], ["a.md"])   # from the hook's ledger, also for a cut-off run

    def test_reply_folds_and_the_next_run_answers_both(self):
        bot = td.Bot(self.cfg, self.root)
        bot.sync, receipts, sent, prompts = (lambda: None), [], [], []
        bot.send = lambda text, silent=False: (receipts if silent else sent).append(text)
        real_run, real_typing = td.claude_run, td.Typing
        td.Typing = lambda *a, **kw: __import__("contextlib").nullcontext()

        def first(cfg, root, prompt, stop=None, stats=None, **kw):
            prompts.append(prompt)
            td.rr.merge(stats, {"read": ["a.md"]})
            bot.take({"from": {"id": 1}, "chat": {"type": "private"}, "text": "and also this"})
            self.assertTrue(stop.is_set())
            return None, "s1", "folded"

        def second(cfg, root, prompt, stop=None, stats=None, **kw):
            prompts.append(prompt)
            self.assertEqual(kw.get("resume"), "s1")
            return "Both answered.", "s1", ""
        try:
            td.claude_run = first
            bot.reply(["the first thing"], [])
            self.assertEqual((sent, receipts), ([], []))   # nothing sent for a folded run
            items, bot.pending = bot.pending, []
            td.claude_run = second
            bot.reply(items, [])
        finally:
            td.claude_run, td.Typing = real_run, real_typing
        self.assertIn("cut off before you answered", prompts[1])
        self.assertIn("the first thing", prompts[1])
        self.assertIn("and also this", prompts[1])
        self.assertEqual(sent, ["Both answered."])
        self.assertEqual(len(receipts), 1)
        self.assertIn("\nread 1 file\n", receipts[0])   # counted across both runs


if __name__ == "__main__":
    unittest.main()
