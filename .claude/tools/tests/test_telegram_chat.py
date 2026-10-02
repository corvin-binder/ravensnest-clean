"""Behavioral checks for the chat bot: modes, logging, ingestion handoff, and Telegram plumbing."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
SPEC = importlib.util.spec_from_file_location("telegram_chat", TOOLS / "telegram_chat.py")
bot_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bot_module)
lc = bot_module.lc

ENV = {"CHAT_TELEGRAM_BOT_TOKEN": "test-token", "CHAT_ALLOWED_USERS": "1", "CHAT_BRIDGE_ENV": "/nonexistent",
       "CHAT_SYNC_SCRIPT": "/nonexistent", "CHAT_ENV": "/nonexistent", "CHAT_MCP_CONFIG": "/nonexistent", "CHAT_NO_BRIDGE_WAIT": "1",
       "ASSEMBLYAI_API_KEY": "test-key", "CHAT_QUIET_HOURS": "00:00-00:00",
       "CHAT_PUSH_MIN_GAP_MINUTES": "0", "CHAT_UNFILED_REMINDER": "23:59"}


class FakeTelegram:
    def __init__(self):
        self.sent, self.documents = [], []

    def call(self, method, _timeout=30, **params):
        return True

    def send(self, chat, text, markup=None):
        self.sent.append(text)
        self.markup = markup

    def send_document(self, chat, name, data, caption=""):
        self.documents.append((name, data))


def make_root(folder):
    root = Path(folder)
    (root / bot_module.PERSONA).parent.mkdir(parents=True, exist_ok=True)
    (root / bot_module.PERSONA).write_text("---\ntitle: persona\n---\n\nBrutus, patient.\n")
    for name, spec in bot_module.MODES.items():
        skill = root / ".claude/skills" / spec["skill"]
        skill.mkdir(parents=True, exist_ok=True)
        (skill / "SKILL.md").write_text(f"---\nname: {spec['skill']}\nmodel: opus\neffort: high\n---\n\n{name} method.\n")
        if spec.get("prompt"):
            (root / spec["prompt"]).parent.mkdir(parents=True, exist_ok=True)
            (root / spec["prompt"]).write_text("Tester brief.")
    (root / "content").mkdir(exist_ok=True)
    (root / "content/_questions_library.md").write_text(
        "# Running Questions\n\n## Open\n\n### Q-066 OPEN — Values hierarchy -> `content/identity/values_and_goals.md`\n"
        "Where does honesty sit?\n\n**A:** _[write here]_\n\n### Q-067 OPEN — Other -> `now.md`\nBody.\n\n"
        "**A:** Partly: it depends.\n\n## Archive\n")
    (root / "content/tasks").mkdir(parents=True, exist_ok=True)
    (root / "content/tasks/todo.md").write_text(
        "# Todo\n\n## Backlog\n\n## Learning\n\nIntro.\n\n"
        "- **Blood flow model check** *(new — 2026-08-01)*\n  category: personal | source: self | urgency: low\n"
        "  Next: Run `/world-model-test` on circulation.\n\n"
        "- **Q-066 values hierarchy model check** *(new — 2026-09-27)*\n  category: personal | source: questions | urgency: medium\n"
        "  Next: In Brutus: `/world_model_test Q-066`.\n\n---\n\n## Blocked\n")
    return root


class ChatBotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = make_root(self.temp.name)
        self.tg = FakeTelegram()
        self.bot = bot_module.Bot(bot_module.Config(ENV), root=self.root, tg=self.tg)

    def tearDown(self):
        self.temp.cleanup()

    def active(self):
        return self.bot.store.active(1)

    def test_directives_peel_model_and_effort_but_keep_ordinary_words(self):
        self.assertEqual(bot_module.directives("sonnet high effort I keep avoiding it"),
                         ("sonnet", "high", "I keep avoiding it"))
        self.assertEqual(bot_module.directives("extra high effort fable\nline two"), ("fable", "xhigh", "line two"))
        self.assertEqual(bot_module.directives("high school chemistry"), (None, None, "high school chemistry"))
        self.assertEqual(bot_module.directives("gpt-6-astra low", bare=True), ("gpt-6-astra", "low", ""))
        self.assertEqual(bot_module.provider_of("claude-fable-5-1"), "claude")
        self.assertIsNone(bot_module.provider_of("llama"))

    def test_every_mode_loads_from_the_real_repo(self):
        for name in bot_module.MODES:
            mode = bot_module.load_mode(name)
            self.assertTrue(mode["text"].strip(), name)
            self.assertIn(bot_module.provider_of(mode["model"] or "opus"), ("claude", "codex"), name)
        self.assertTrue(bot_module.persona().startswith("You are Brutus."))

    def test_persona_is_optional(self):
        self.assertIn("Brutus, patient.", bot_module.system_prompt({"mode": None}, self.root))
        (self.root / bot_module.PERSONA).unlink()
        self.assertNotIn("Who you are here", bot_module.system_prompt({"mode": None}, self.root))

    def test_turn_then_new_logs_the_transcript_with_one_daily_reference(self):
        with patch.object(lc, "call_cli", return_value="Tell me more.") as call:
            self.bot.job_text(1, "Hello there, about my week")
        system, prompt = call.call_args.args[3], call.call_args.args[4]
        self.assertIn("Brutus, patient.", system)
        self.assertNotIn("title: persona", system)
        self.assertEqual(json.loads(prompt)["conversation"][0]["content"], "Hello there, about my week")
        first = self.active()["id"]
        self.bot.job_command(1, "new", "")
        logs = list((self.root / "daily_logs/chats").glob("*.md"))
        self.assertEqual(len(logs), 1)
        text = logs[0].read_text()
        self.assertIn("### User", text)
        self.assertIn("### Assistant (claude opus)", text)
        self.assertIn("**Calibration.**", text)
        daily = next((self.root / "daily_logs").glob("*.md")).read_text()
        self.assertEqual(daily.count(f"telegram-chat:{first}"), 1)
        self.assertIn("logged only", daily)
        self.assertEqual(self.bot.store.load(first)["status"], "ended")
        self.assertNotEqual(self.active()["id"], first)

    def test_mode_on_empty_chat_keeps_library_context_and_takes_skill_model(self):
        with patch.object(bot_module, "search_library", return_value=("Dump text", ["now.md"])):
            self.bot.job_command(1, "search", "my week")
        sid = self.active()["id"]
        self.bot.job_command(1, "therapy", "")
        session = self.active()
        self.assertEqual(session["id"], sid)
        self.assertEqual((session["mode"], session["model"], session["effort"]), ("therapy", "opus", "high"))
        with patch.object(lc, "call_cli", return_value="Okay.") as call:
            self.bot.job_text(1, "It started on Monday")
        payload = json.loads(call.call_args.args[4])
        self.assertEqual(payload["library_context"][0]["text"], "Dump text")
        self.assertEqual([m["role"] for m in payload["conversation"]], ["user"])
        self.assertIn("## Mode: /therapy", call.call_args.args[3])

    def test_mode_on_busy_chat_logs_it_and_honours_leading_words(self):
        with patch.object(lc, "call_cli", return_value="Sure."):
            self.bot.job_text(1, "First chat")
            old = self.active()["id"]
            self.bot.job_command(1, "cmv", "sonnet low effort Remote work is better")
        session = self.active()
        self.assertNotEqual(session["id"], old)
        self.assertEqual((session["mode"], session["model"], session["effort"]), ("cmv", "sonnet", "low"))
        self.assertEqual(bot_module.talk(session)[0]["content"], "Remote work is better")
        self.assertEqual(len(list((self.root / "daily_logs/chats").glob("*.md"))), 1)

    def test_ingest_moves_the_log_and_reports_the_filed_source(self):
        with patch.object(lc, "call_cli", return_value="Noted."):
            self.bot.job_text(1, "I decided to leave the job")
        session = self.active()
        self.bot.export(session)
        self.bot.store.save(session)
        with patch.object(bot_module.threading, "Thread") as thread:
            self.bot.job_command(1, "ingest", "fable high effort focus on the decision")
        chat, sid, model, effort = thread.call_args.kwargs["args"]
        self.assertEqual((model, effort), ("fable", "high"))
        self.assertIsNone(self.active())
        self.assertEqual(list((self.root / "daily_logs/chats").glob("*.md")), [])
        source = self.root / self.bot.store.load(sid)["source"]
        self.assertTrue(source.is_file())

        def run(cmd, **kwargs):
            if cmd[0] != "claude":
                return subprocess.CompletedProcess(cmd, 1, "", "")
            self.assertIn("focus on the decision", kwargs["input"])
            self.assertTrue(kwargs["input"].startswith("/ingest @content/zources/"))
            self.assertNotIn("ANTHROPIC_API_KEY", kwargs["env"])
            (self.root / "content/zources/processed").mkdir(parents=True)
            source.rename(self.root / "content/zources/processed" / source.name)
            return subprocess.CompletedProcess(cmd, 0, json.dumps({"result": "Filed to values.", "subtype": "success"}), "")
        with patch.object(bot_module.subprocess, "run", side_effect=run):
            self.bot.ingest(chat, sid, model, effort)
        done = self.bot.store.load(sid)
        self.assertEqual(done["status"], "ingested")
        self.assertTrue(done["source"].startswith("content/zources/processed/"))
        self.assertIn("Filed to values.", self.tg.sent[-1])
        daily = next((self.root / "daily_logs").glob("*.md")).read_text()
        self.assertEqual(daily.count(f"telegram-chat:{sid}"), 1)
        self.assertIn("sent to /ingest", daily)
        self.assertNotIn("logged only", daily)

    def test_failed_reply_keeps_one_user_message_and_retry_answers_it(self):
        with patch.object(lc, "call_cli", side_effect=[ValueError("claude declined this turn"), "Second try."]):
            self.bot.job_text(1, "A hard question")
            self.assertTrue(self.active()["awaiting_reply"])
            self.assertIn("/retry", self.tg.sent[-1])
            self.bot.job_command(1, "retry", "")
        self.assertEqual([m["role"] for m in bot_module.talk(self.active())], ["user", "assistant"])
        self.assertEqual(self.tg.sent[-1], "Second try.")

    def test_voice_note_is_transcribed_echoed_and_answered(self):
        def download(file_id, folder):
            path = Path(folder) / "voice.oga"
            path.write_bytes(b"audio")
            return path
        self.tg.download = download
        with patch.object(bot_module, "transcribe", return_value="spoken words") as tr, \
                patch.object(lc, "call_cli", return_value="Heard you."):
            self.bot.job_audio(1, {"file_id": "f", "file_size": 10}, "voice", "")
        self.assertFalse(tr.call_args.kwargs["speakers"])
        self.assertEqual(self.tg.sent[:2], ["🎙 spoken words", "Heard you."])
        self.assertEqual(bot_module.talk(self.active())[0]["via"], "voice note")

    def test_unauthorised_users_are_ignored_and_split_messages_are_rejoined(self):
        self.bot.handle({"from": {"id": 999}, "chat": {"id": 999}, "text": "hi"})
        self.assertTrue(self.bot.jobs.empty())
        self.bot.handle({"from": {"id": 1}, "chat": {"id": 1}, "text": "a" * 4000})
        self.bot.handle({"from": {"id": 1}, "chat": {"id": 1}, "text": "tail"})
        self.assertTrue(self.bot.jobs.empty())
        self.bot.buffers[1]["deadline"] = time.monotonic() - 1
        self.bot.flush()
        self.assertEqual(self.bot.jobs.get_nowait(), ("text", 1, "a" * 4000 + "\ntail"))

    def test_message_directives_match_the_main_bot_leading_words(self):
        md = bot_module.message_directives
        self.assertEqual(md("Opus. High effort. What about Tuesday?"), (None, "opus", "high", "What about Tuesday?"))
        self.assertEqual(md("very high effort sonnet do x"), (None, "sonnet", "xhigh", "do x"))
        self.assertEqual(md("Opus extra high"), (None, "opus", "xhigh", ""))
        self.assertEqual(md("New. Sonnet."), ("new", "sonnet", None, ""))
        self.assertEqual(md("Ingest"), ("ingest", None, None, ""))
        self.assertEqual(md("New idea: build x"), (None, None, None, "New idea: build x"))
        self.assertEqual(md("high school chemistry is hard"), (None, None, None, "high school chemistry is hard"))
        self.assertEqual(md("Ingest this thought"), (None, None, None, "Ingest this thought"))

    def test_plain_message_switches_model_mid_chat_and_it_sticks(self):
        with patch.object(lc, "call_cli", return_value="Fine.") as call:
            self.bot.job_text(1, "First thought")
            self.bot.job_text(1, "Sonnet. Low effort. Second thought")
            self.bot.job_text(1, "Third thought")
        self.assertEqual([c.args[1:3] for c in call.call_args_list],
                         [("opus", "medium"), ("sonnet", "low"), ("sonnet", "low")])
        self.assertEqual(json.loads(call.call_args.args[4])["conversation"][2]["content"], "Second thought")
        with patch.object(lc, "call_cli") as call:
            self.bot.job_text(1, "Opus extra high")
            call.assert_not_called()
        self.assertEqual(self.tg.sent[-1], "Model: claude opus · xhigh effort.")
        models = [m["model"] for m in self.active()["messages"] if m["role"] == "assistant"]
        self.assertEqual(models, ["claude opus", "claude sonnet", "claude sonnet"])

    def test_bare_new_and_ingest_words_act_like_the_commands(self):
        with patch.object(lc, "call_cli", return_value="Okay."):
            self.bot.job_text(1, "Something worth keeping")
        first = self.active()["id"]
        with patch.object(bot_module.threading, "Thread") as thread:
            self.bot.job_text(1, "Ingest. Fable high effort.")
        self.assertEqual(thread.call_args.kwargs["args"][1:], (first, "fable", "high"))
        self.assertIsNone(self.active())
        with patch.object(lc, "call_cli", return_value="Hi."):
            self.bot.job_text(1, "Another chat")
        self.bot.job_text(1, "New.")
        self.assertEqual(bot_module.talk(self.active()), [])

    def test_a_closed_chat_can_be_listed_and_ingested_later(self):
        with patch.object(lc, "call_cli", return_value="Noted."):
            self.bot.job_text(1, "Blood vessels branch everywhere")
            closed = self.active()["id"]
            self.bot.job_command(1, "new", "")
            self.bot.job_text(1, "An open chat")
        open_id = self.active()["id"]
        self.bot.job_command(1, "chats", "")
        self.assertIn("1.", self.tg.sent[-1])
        self.assertIn("Blood vessels branch everywhere", self.tg.sent[-1])
        with patch.object(bot_module.threading, "Thread") as thread:
            self.bot.job_command(1, "ingest", "1 the circulation part")
        self.assertEqual(thread.call_args.kwargs["args"][1:], (closed, "opus", "high"))
        self.assertEqual(self.active()["id"], open_id)
        done = self.bot.store.load(closed)
        self.assertEqual(done["ingest"]["note"], "the circulation part")
        self.assertTrue((self.root / done["source"]).is_file())
        self.assertEqual(list((self.root / "daily_logs/chats").glob(f"*{closed[-4:]}.md")), [])

    def test_ingest_prompt_asks_for_full_coverage_learning_detours_and_a_commit(self):
        with patch.object(lc, "call_cli", return_value="Noted."):
            self.bot.job_text(1, "A thought with a detour")
        with patch.object(bot_module.threading, "Thread") as thread:
            self.bot.job_command(1, "ingest", "")
        chat, sid, model, effort = thread.call_args.kwargs["args"]
        seen = {}

        def run(cmd, **kwargs):
            seen["prompt"] = kwargs.get("input", "")
            return subprocess.CompletedProcess(cmd, 0, json.dumps({"result": "Filed.", "subtype": "success"}), "")
        with patch.object(bot_module.subprocess, "run", side_effect=run), \
                patch.object(self.bot, "commits_since", return_value=[]):
            self.bot.ingest(chat, sid, model, effort)
        for phrase in ("**Learning** section", "psychology.md", "revealed_values.md", "Never write agent text",
                       "conventional commit", "Re-read the transcript", "Push every `todo.md` change"):
            self.assertIn(phrase, seen["prompt"])
        self.assertIn("No commit found", self.tg.sent[-1])

    def test_question_session_loads_the_question_and_the_record_and_resolves_on_ingest(self):
        self.assertEqual(bot_module.find_question(self.root, "Q-067")["answer"], "Partly: it depends.")
        with patch.object(bot_module, "search_library", return_value=("Honesty record", ["now.md"])) as search:
            self.bot.job_command(1, "world_model_test", "q-66")
        self.assertIn("Where does honesty sit?", search.call_args.args[2])
        session = self.active()
        self.assertEqual(session["question"]["id"], "Q-066")
        self.assertEqual(session["question"]["answer"], "")
        self.assertIn("**Q-066** — Values hierarchy\n", self.tg.sent[0])
        with patch.object(lc, "call_cli", return_value="So you mean honesty first?") as call:
            self.bot.job_text(1, "Honesty sits above everything")
        system = call.call_args.args[3]
        self.assertIn("## This session: answering Q-066", system)
        self.assertIn("Where does honesty sit?", system)
        self.assertEqual(json.loads(call.call_args.args[4])["library_context"][0]["text"], "Honesty record")
        with patch.object(bot_module.threading, "Thread") as thread:
            self.bot.job_command(1, "ingest", "")
        sid = thread.call_args.kwargs["args"][1]
        source = (self.root / self.bot.store.load(sid)["source"]).read_text()
        self.assertIn("Question answered in this chat: **Q-066**", source)
        seen = {}

        def run(cmd, **kwargs):
            seen["prompt"] = kwargs.get("input", "")
            return subprocess.CompletedProcess(cmd, 0, "{}", "")
        with patch.object(bot_module.subprocess, "run", side_effect=run), \
                patch.object(self.bot, "commits_since", return_value=[]):
            self.bot.ingest(1, sid, "opus", "high")
        self.assertIn("This chat answered Q-066", seen["prompt"])
        self.assertIn("content/positions/position_<topic>.md", seen["prompt"])
        self.assertIn("tensions_positions.md", seen["prompt"])

    def test_unknown_question_is_reported(self):
        self.bot.job_command(1, "world_model_test", "Q-999")
        self.assertEqual(self.tg.sent[-1], "No Q-999 in the questions library.")

    def test_learning_ranking_order_sessions_and_hidden_triggers(self):
        today = time.strftime("%Y-%m-%d")
        (self.root / "content/tasks/todo.md").write_text(
            "## Learning\n\n"
            "- **Old thing model check** *(new — 2026-01-01)*\n  category: personal | source: self | urgency: low\n  Next: later.\n\n"
            f"- **Fresh detour model check** *(new — {today})*\n  category: personal | source: chat | urgency: low\n  Next: `/cmv fresh detour`.\n\n"
            "- **Tension model check** *(new — 2026-09-27)*\n  category: personal | source: questions | urgency: low\n  Notes: T-001.\n  Next: x.\n\n"
            "- **Decision model check** *(new — 2026-09-27)*\n  category: personal | source: questions | urgency: medium\n  Next: `/decide the offer`.\n\n"
            "- **Later model check** *(new — 2026-09-27)*\n  category: personal | source: self | urgency: low | trigger: 2999-01-01\n  Next: x.\n\n"
            "- **Pinned model check** *(new — 2026-01-02)*\n  category: personal | source: self | urgency: low | session: /therapy stress\n  Next: x.\n\n## Blocked\n")
        ranked = bot_module.ln.rank(self.root)
        self.assertEqual([t["title"] for t in ranked], ["Decision model check", "Tension model check",
                         "Fresh detour model check", "Old thing model check", "Pinned model check"])
        self.assertEqual([t["session"] for t in ranked], ["/decide the offer", "/world_model_test Tension",
                         "/cmv fresh detour", "/world_model_test Old thing", "/therapy stress"])

    def test_next_shows_buttons_and_a_tap_starts_the_session(self):
        self.bot.job_command(1, "next", "")
        self.assertIn("1. Q-066 values hierarchy model check", self.tg.sent[-1])
        buttons = self.tg.markup["inline_keyboard"]
        self.assertEqual(len(buttons), 2)
        topic = [b[0]["callback_data"] for b in buttons if "Blood" in b[0]["text"]][0]
        self.bot.handle_button({"id": "q", "from": {"id": 1}, "message": {"chat": {"id": 1}}, "data": topic})
        job = self.bot.jobs.get_nowait()
        with patch.object(lc, "call_cli", return_value="Explain circulation as you see it.") as call:
            self.bot.job_command(*job[1:])
        history = json.loads(call.call_args.args[4])["conversation"]
        self.assertEqual(history[0]["author"], "main-agent")
        self.assertIn("Blood flow model check", history[0]["content"])
        self.assertEqual(self.active()["learning_task"], "Blood flow model check")
        self.assertEqual(bot_module.said(self.active()), [])
        with patch.object(bot_module, "search_library", return_value=("Record", [])):
            self.bot.job_command(1, "next", "1")
        self.assertEqual(self.active()["question"]["id"], "Q-066")

    def block(self, minutes_from_start=1, length=30, task="Blood flow model check"):
        start = bot_module.now() - bot_module.dt.timedelta(minutes=minutes_from_start)
        end = start + bot_module.dt.timedelta(minutes=length)
        return {"id": "ev1", "summary": "Learning: blood flow", "start": {"dateTime": start.isoformat()},
                "end": {"dateTime": end.isoformat()},
                "description": f"Model check.\n\nravensnest: learning/{task} {start.date()}"}

    def test_a_calendar_block_opens_its_session_once(self):
        with patch.object(self.bot, "calendar_today", return_value=[self.block()]), \
                patch.object(lc, "call_cli", return_value="Tell me how blood gets around.") as call:
            self.bot.job_agenda()
            self.bot.job_agenda()
        self.assertEqual(call.call_count, 1)
        self.assertIn("⏰ Your block “Learning: blood flow” starts now.", "\n".join(self.tg.sent))
        self.assertEqual(self.tg.sent[-1], "Tell me how blood gets around.")
        record = next(iter(self.bot.agenda["blocks"].values()))
        self.assertEqual((record["status"], record["session"]), ("started", self.active()["id"]))

    def test_a_block_waits_while_he_is_mid_chat_and_block_starts_it(self):
        with patch.object(lc, "call_cli", return_value="Sure."):
            self.bot.job_text(1, "Talking about something else")
        with patch.object(self.bot, "calendar_today", return_value=[self.block()]):
            self.bot.job_agenda()
        self.assertIn("/block", self.tg.sent[-1])
        with patch.object(lc, "call_cli", return_value="Opening.") as call:
            self.bot.job_command(1, "block", "")
        self.assertEqual(call.call_count, 1)
        self.assertEqual(self.active()["learning_task"], "Blood flow model check")
        self.assertEqual(len(list((self.root / "daily_logs/chats").glob("*.md"))), 1)

    def test_an_unused_block_gets_one_follow_up_and_quiet_hours_hold_it(self):
        with patch.object(self.bot, "calendar_today", return_value=[self.block()]), \
                patch.object(lc, "call_cli", return_value="Opening."):
            self.bot.job_agenda()
        past = self.block(minutes_from_start=90, length=30)
        record = next(iter(self.bot.agenda["blocks"].values()))
        self.bot.agenda["blocks"][bot_module.block_of(past)["key"]] = {**record, "block": bot_module.block_of(past)}
        self.bot.cfg.quiet = "00:00-23:59"
        self.bot.handle_block(1, bot_module.block_of(past))
        self.assertNotIn("came and went", self.tg.sent[-1])
        self.bot.cfg.quiet = "00:00-00:00"
        self.bot.agenda["blocks"][bot_module.block_of(past)["key"]]["checked"] = False
        self.bot.handle_block(1, bot_module.block_of(past))
        self.assertIn("came and went without a conversation", self.tg.sent[-1])
        before = len(self.tg.sent)
        self.bot.handle_block(1, bot_module.block_of(past))
        self.assertEqual(len(self.tg.sent), before)

    def test_evening_reminder_lists_todays_unfiled_chats_once(self):
        with patch.object(lc, "call_cli", return_value="Okay."):
            self.bot.job_text(1, "First point")
            self.bot.job_text(1, "Second point")
            self.bot.job_command(1, "new", "")
        self.bot.cfg.reminder_at = "00:00"
        with patch.object(self.bot, "calendar_today", return_value=[]):
            self.bot.job_agenda()
            self.bot.job_agenda()
        reminders = [m for m in self.tg.sent if m.startswith("Chats from today")]
        self.assertEqual(len(reminders), 1)
        self.assertIn("`/ingest 1`", reminders[0])

    def test_quiet_hours_spec(self):
        at = lambda hm: bot_module.dt.datetime.strptime(hm, "%H:%M")  # noqa: E731
        self.assertTrue(bot_module.in_quiet(at("23:30"), "23:00-08:00"))
        self.assertTrue(bot_module.in_quiet(at("07:59"), "23:00-08:00"))
        self.assertFalse(bot_module.in_quiet(at("12:00"), "23:00-08:00"))

    def test_telegram_html_and_chunking(self):
        self.assertEqual(bot_module.to_html("**Bold** and *it* <x> `a<b`"),
                         "<b>Bold</b> and <i>it</i> &lt;x&gt; <code>a&lt;b</code>")
        self.assertEqual(bot_module.to_html("```\nx < 1\n```"), "<pre>x &lt; 1</pre>")
        self.assertEqual(bot_module.to_html("daily_logs/chats and snake_case"), "daily_logs/chats and snake_case")
        parts = list(bot_module.chunks(("word " * 1000 + "\n\n") * 3))
        self.assertTrue(all(len(p) <= bot_module.TG_CHUNK for p in parts))


if __name__ == "__main__":
    unittest.main()
