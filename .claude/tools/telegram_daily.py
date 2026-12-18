#!/usr/bin/env python3
"""The three Telegram bots: Argus, Cronos and Brutus. One program, started once per bot.

DAILY_PERSONA picks the bot (argus, cronos — the default — or brutus). Every message runs headless Claude
Code with full tools against the repo, resuming the chat's current session. Argus is the main chat and
works like the desk (CLAUDE.md's Operating Identity); Cronos and Brutus are second Argus chats whose persona
file (`_prompts/persona_<name>.md`) is appended to the system prompt. `new` starts a fresh session, a model
name or an effort phrase switches for the session, at the start or the end of a message. Text, voice
notes, photos and files. A message sent while a run goes is folded in: the run is stopped at its next
point between tool calls and the next run resumes the session with both messages. The answer comes with
one silent receipt line just above it (model, effort, time, files read, files written by tier), so each answer is one
notification.

The check-ins below are Cronos's only.

Twice a day the bot writes first. At DAILY_MORNING (07:00) and DAILY_EVENING (17:30) a fresh session
reads the last days, the calendar, the tasks and the tracking row and opens a conversation
(`_prompts/protocol_daily_checkin.md`); the user's replies continue that session and are logged, tracked
and routed the way /morning and /evening would.

The deadline is deterministic, no model in the path: a check-in still unanswered at
DAILY_MORNING_DEADLINE (12:00) or DAILY_EVENING_DEADLINE (01:00, the next day) is logged incomplete in the
daily log and in content/tracking/ledger_checkins.md, and said so in the chat. A later answer
still counts and is marked late.

Each bot also sends the outreach messages the nightly curation scheduled for its voice
(`outreach.py`, `_prompts/protocol_outreach.md`): each is a timed turn that checks the day's mute,
may decide the item is already dealt with, and otherwise writes the message; the bot records every
step in content/tracking/ledger_outreach.md.

Cronos also keeps standing timed turns scheduled (STANDING): at 22:00 the automatic timesheet
writes the work since the last logged session to the work calendar from the desk's work log and sends the user the result to check
(`/calendar` §Automatic timesheet). A run that answers one `SKIP:` line sends nothing.

    telegram_daily.py                    run a bot (systemd: ravensnest-argus, -daily, -chat.service)
    telegram_daily.py doctor             configuration check; never prints a secret
    telegram_daily.py compose morning    compose a message and print it, send nothing (box only:
                                         it runs Claude headless and may move tasks like /morning)
    telegram_daily.py remind ...         schedule, list or cancel a reminder a bot sends (box only;
                                         `remind --help`; `--bot argus|brutus` for those chats)

Configuration is environment only, in /root/claude-code-telegram/. The token is each bot's one value of its
own: TELEGRAM_BOT_TOKEN in .env for Argus, DAILY_TELEGRAM_BOT_TOKEN in daily.env for Cronos,
CHAT_TELEGRAM_BOT_TOKEN in chat.env for Brutus; ALLOWED_USERS and ASSEMBLYAI_API_KEY come from .env.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
import queue
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parent))
import local_conversation as lc  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hooks"))
import run_receipt as rr  # noqa: E402
import telegram_chat as tc  # noqa: E402
try:   # optional features: without them the bots still chat and run their check-ins
    import outreach as oc  # noqa: E402
except ImportError:
    oc = None
try:
    import steward as st  # noqa: E402
except ImportError:
    st = None
import tts_elevenlabs as tts  # noqa: E402
from telegram_chat import Telegram, TelegramError, Typing, env_file, log, now  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
BRIDGE = tc.BRIDGE
PROTOCOL = "_prompts/protocol_daily_checkin.md"
PERSONAS = {
    "argus": {"env": ".env", "token": "TELEGRAM_BOT_TOKEN", "state": "state_telegram_argus.json",
              "checkins": False, "model": "opus"},
    "cronos": {"env": "daily.env", "token": "DAILY_TELEGRAM_BOT_TOKEN", "state": "state_telegram_daily.json",
               "checkins": True, "model": "sonnet"},
    "brutus": {"env": "chat.env", "token": "CHAT_TELEGRAM_BOT_TOKEN", "state": "state_telegram_brutus.json",
               "checkins": False, "weekly": True, "model": "fable", "effort": "high"},
}
# Default model per voice: Argus Opus and Cronos Sonnet at medium effort; Brutus, the steward, Fable at high.
# DAILY_MODEL and DAILY_EFFORT override them per bot.
DEFAULT_EFFORT = "medium"
OUTREACH = "_prompts/protocol_outreach.md"
OUTREACH_LATE = dt.timedelta(hours=3)   # an outreach message this far past its time is not sent at all
LIVE_CHAT = dt.timedelta(minutes=30)    # a message from the user this recent means a conversation is going on
DEFER = dt.timedelta(hours=1)           # the weekly opener waits this long and looks again
LATE_ANSWER = dt.timedelta(hours=24)    # a check-in logged incomplete can still be answered late this long
OUTREACH_OPEN = dt.timedelta(hours=6)   # the user's next message within this window counts as the answer
LEDGER = "content/tracking/ledger_checkins.md"
TOOLS = "Read,Edit,Write,Glob,Grep,Bash,Skill,ToolSearch,WebFetch,WebSearch,Agent,mcp__workspace-mcp"
KINDS = ("morning", "evening", "weekly")
WEEKLY_SKILL = ".claude/skills/weekly-review/SKILL.md"
COMPOSE_TIMEOUT = 1200
REPLY_TIMEOUT = 1800
BATCH_SECONDS = 2.5   # messages sent together become one reply run
SPEAKABLE_MIN = 200   # characters: a sent message this long counts as an answer a bare "ElevenLabs" reads out
NOT_CONTENT = ("⚠️", "🎙", "⛔")   # warnings, transcript echoes and missed deadlines are never read out
MAX_SLEEP = 600       # the worker sleeps until the next due item, and never longer than this

# Standing timed turns the program keeps scheduled itself (Cronos only), as daily `--run` reminders
# carrying a `standing` key: deleting or cancelling one only lasts until the next wake re-seeds it.
# The time comes from DAILY_<KEY> (e.g. DAILY_TIMESHEET=22:00); "off" disables it.
STANDING = {
    "timesheet": ("22:00", "Automatic timesheet since the last logged session: read `.claude/skills/calendar/SKILL.md` "
                           "§Automatic timesheet and follow it. You run unattended: write the entries, then "
                           "your final message is the review sent to the user, or one `SKIP:` line."),
}

COMPOSE_PROMPT = """Daily check-in: open the {kind} conversation for {weekday} {date}.

Read `{protocol}` first and follow §The opener and its §{Kind} part. You run unattended: do the work,
do not ask for confirmation. Your final message is sent to the user on Telegram verbatim, so it is the
opener itself and nothing else.

Your last openers, newest first (do not reuse their shape or first words):
{openers}"""

OUTREACH_PROMPT = """[{name} · {stamp} · outreach message {id}, scheduled by the nightly curation{late}; write it now, to the user]

Read `{protocol}` §Sending first, then the source and today's daily log.

Voice: {voice}
What to raise: {what}
Why today: {why}
Source: {source}
Key: {key}

If the user has already dealt with this today, or it no longer holds, answer with one line starting `SKIP:` and the
reason; nothing is sent then. Otherwise your final message is sent to the user verbatim: the message itself and
nothing else."""

WEEKLY_PROMPT = """Weekly review: open it for the week ending {weekday} {date}.

Read `{skill}` and follow its section 'Started by Brutus on Sundays': collect silently, then write the
opener. You run unattended: do the work, do not ask for confirmation. Your final message is sent to
the user on Telegram verbatim, so it is the opener itself and nothing else.

Your last openers, newest first (do not reuse their shape or first words):
{openers}"""

WEEKLY_FRAME = ("On Sundays this chat opens the weekly review, with a deadline at midnight; when a message belongs to "
                "it (the bracketed line before it says so), run `{skill}` as the conversation, in the form its section "
                "'Started by Brutus on Sundays' gives. ")

BRUTUS_FRAME = """
# This seat: your Telegram chat with the user

The user writes from their phone, often by voice note. Your final message each turn goes to Telegram verbatim.
{weekly}Requests for reminders or timed messages follow `{protocol}` §Outside the check-ins (from this chat:
`telegram_daily.py remind --bot brutus`). Outreach messages you are asked to write, and the user's answers to them,
follow `{outreach}`. A message that starts with `/name` asks for that skill (`/world_model_test` is
`/world-model-test`): load it with the Skill tool and run it as the conversation.

The bot keeps this chat verbatim in `_steward/chat/` by itself. When a conversation produced something
for the library, file it at its end or when the user asks; the daily-log entry (source `telegram-brutus`) then
carries a short summary and the chat file's path in place of a second copy of the user's words. A write the user did
not ask for in this conversation that adds interpretation (identity, conditions, synthesis, wisdom,
positions, a Reading block) or changes how ravensnest acts from now on gets its own commit with a
plain-words subject and a `Review: yes` trailer: the evening check-in lists those for the user's veto.
"""

SYSTEM_FRAME = """
# This chat: {name}

You are in the {name} Telegram bot, a second chat with the same work and rules as the main Argus bot.
Here you speak as {name}, not Argus; the persona below replaces `_prompts/persona_argus.md` for
conversation, and plain file work stays plain. {checkins}Requests for reminders or timed messages follow
`{protocol}` §Outside the check-ins (from this chat: `telegram_daily.py remind --bot {persona_key}`).
Outreach messages you are asked to write, and the user's answers to them, follow `{outreach}`. A message
that starts with `/name` asks for that skill (`/world_model_test` is `/world-model-test`): load it with
the Skill tool and run it as the conversation. Log what the user says under the source `telegram-{persona_key}`.
A write the user did not ask for in this conversation that adds interpretation (identity, conditions, synthesis,
wisdom, positions, a Reading block) or changes how ravensnest acts from now on gets its own commit with a
plain-words subject and a `Review: yes` trailer: the evening check-in lists those for the user's veto.
Your final message each turn goes to Telegram verbatim.

{persona}
"""

CHECKIN_FRAME = ("Twice a day this chat opens a check-in; when a message belongs to one (the bracketed line "
                 "before it says so), follow `{protocol}` §The conversation, and read that file first if you have "
                 "not this session. Feedback on how a check-in went follows its §Outside the check-ins. ")

ARGUS_SYSTEM = """
# This chat: Argus

You are in the main Telegram bot, Argus. The repo's CLAUDE.md §Operating Identity applies as at the desk:
plain voice for file work, and `_prompts/persona_argus.md`, if it exists, once it turns into a conversation. Requests for
reminders or timed messages: `telegram_daily.py remind --bot argus`. Outreach messages you are asked to
write, and the user's answers to them, follow `{outreach}`. A message that starts with `/name` asks for that skill
(`/world_model_test` is `/world-model-test`): load it with the Skill tool and run it as the conversation. Log
what the user says under the source `telegram-argus`. A write the user did not ask for in this conversation that adds
interpretation (identity, conditions, synthesis, wisdom, positions, a Reading block) or changes how
ravensnest acts from now on gets its own commit with a plain-words subject and a `Review: yes` trailer: the
evening check-in lists those for the user's veto. Your final message each turn goes to Telegram verbatim.
"""


FALLBACK_WEEKLY = "The weekly review. The run that was meant to prepare it failed, so plainly: what mattered this week, and what shifted?"
FALLBACK = {
    "weekly": FALLBACK_WEEKLY,
    "morning": "Morning. The briefing run didn't work, so just this: how was the night?",
    "evening": "Evening. The run that was meant to write something clever failed, so plainly: how did today go?",
}

LEDGER_HEAD = """---
title: Check-in ledger
created: 2026-11-27
last_updated: {today}
tags: [tracking, checkins]
---

# Check-in ledger

Written by the daily bot (`.claude/tools/telegram_daily.py`), never by hand or by a model: whether each
morning and evening check-in, and each Sunday's weekly review in the Brutus chat, was answered. `answered HH:MM` = before the deadline, `late HH:MM` = after
it, `incomplete` = no answer by the deadline (morning 12:00, evening 01:00 the next day, weekly review midnight), `not sent` = the bot was down.
The protocol is `_prompts/protocol_daily_checkin.md`.

| date | morning | evening | weekly |
|---|---|---|---|
"""


def split_tail(text):
    """Settings at the end of a message: (found, speak, rest), or None.

    Trailing sentences count only when each is made of setting words alone: a model, an effort phrase (a
    bare level too), `new`, the ElevenLabs word. "… what now? Opus high effort. ElevenLabs." works;
    "Which is better, Fable or Opus?" and "I prefer Sonnet." stay as they are. A message with no sentence
    break has no tail; its settings go at the start.
    """
    found, speak, rest, hit = {"model": None, "effort": None, "control": None}, False, text or "", False
    while True:
        body = rest.rstrip().rstrip(".!?…").rstrip()
        breaks = list(re.finditer(r"[.!?…\n]", body))
        if not breaks:
            break
        cut = breaks[-1].end()
        tail, spoken = tts.SPOKEN_ANY.subn(" ", body[cut:])
        more, left = tc.peel(re.sub(r"[.,;:!?]", " ", tail), bare=True, controls=True)
        if left.strip() or not (spoken or any(more.values())) or more["control"] == "ingest":
            break
        for key, value in more.items():
            found[key] = found[key] or value   # the later sentence wins
        speak, rest, hit = speak or bool(spoken), rest[:cut].rstrip(), True
    return (found, speak, rest) if hit else None


STRANGER_QUIET = 600   # seconds: one alert per stranger in this window; the next one counts what was held back
MEDIA_KINDS = ("voice", "audio", "video", "video_note", "photo", "document", "sticker", "animation",
               "contact", "location", "poll")


def stranger_alert(msg, skipped=0):
    """The owner's warning about a message from someone not on the allowed list: who, where, and what.

    Sent as plain text, so nothing a stranger writes renders as formatting or a link preview.
    """
    who = msg.get("from") or {}
    name = " ".join(p for p in (who.get("first_name"), who.get("last_name")) if p) or "no name"
    handle = f" (@{who['username']})" if who.get("username") else ""
    source = f"{name}{handle}, user ID {who.get('id', 'unknown')}" + (" [a bot]" if who.get("is_bot") else "")
    chat = msg.get("chat") or {}
    if chat.get("type") and chat["type"] != "private":
        source += f", in the {chat['type']} \"{chat.get('title') or chat.get('id')}\""
    text = (msg.get("text") or msg.get("caption") or "").strip()
    kind = next((k.replace("_", " ") for k in MEDIA_KINDS if msg.get(k)), "")
    quote = (f"[{kind}] " if kind else "") + (f"\"{text[:1500]}{'…' if len(text) > 1500 else ''}\"" if text else "")
    lines = ["Hey, someone just tried to reach me.", "", f"From: {source}", f"Message: {quote.strip() or '[no text]'}"]
    if skipped:
        lines.append(f"(+{skipped} earlier message{'s' if skipped > 1 else ''} from them in the last "
                     f"{STRANGER_QUIET // 60} minutes, not forwarded)")
    return "\n".join(lines)


class Config:
    def __init__(self, environ=None):
        env = dict(os.environ if environ is None else environ)
        self.persona = (env.get("DAILY_PERSONA") or "cronos").lower()
        if self.persona not in PERSONAS:
            sys.exit(f"telegram_daily: unknown DAILY_PERSONA {self.persona!r} (one of {', '.join(PERSONAS)})")
        spec = PERSONAS[self.persona]
        self.name = self.persona.capitalize()
        self.persona_file = f"_prompts/persona_{self.persona}.md"
        self.state_file, self.checkins, self.weekly = spec["state"], spec["checkins"], bool(spec.get("weekly"))
        bridge = env_file(env.get("DAILY_BRIDGE_ENV", str(BRIDGE / ".env")))
        own = env_file(env.get("DAILY_ENV", str(BRIDGE / spec["env"])))
        get = lambda key, default="": env.get(key) or own.get(key) or default  # noqa: E731
        self.token = get("DAILY_TELEGRAM_BOT_TOKEN") or get(spec["token"])
        users = get("DAILY_ALLOWED_USERS") or get("CHAT_ALLOWED_USERS") or bridge.get("ALLOWED_USERS", "")
        self.allowed = {int(u) for u in re.findall(r"\d+", users)}
        self.owner = min(self.allowed) if self.allowed else None  # private chat id == user id
        self.assemblyai = get("ASSEMBLYAI_API_KEY") or bridge.get("ASSEMBLYAI_API_KEY", "")
        self.model, self.effort = get("DAILY_MODEL", spec["model"]), get("DAILY_EFFORT", spec.get("effort", DEFAULT_EFFORT))
        self.times = {
            "morning": (hhmm(get("DAILY_MORNING", "07:00")), hhmm(get("DAILY_MORNING_DEADLINE", "12:00"))),
            "evening": (hhmm(get("DAILY_EVENING", "17:30")), hhmm(get("DAILY_EVENING_DEADLINE", "01:00"))),
        } if self.checkins else {}
        self.weekdays = {}
        if self.weekly:   # the weekly review: one day a week (Monday is 0), deadline at midnight
            self.times["weekly"] = (hhmm(get("DAILY_WEEKLY", "11:00")), hhmm(get("DAILY_WEEKLY_DEADLINE", "00:00")))
            self.weekdays["weekly"] = int(get("DAILY_WEEKLY_DAY", "6"))
        self.standing = {}
        if self.checkins:   # Cronos keeps the standing turns
            for key, (default, _text) in STANDING.items():
                value = get(f"DAILY_{key.upper()}", default).strip().lower()
                if value != "off":
                    self.standing[key] = hhmm(value)
        self.mcp_config = get("DAILY_MCP_CONFIG", str(BRIDGE / "mcp-servers.json"))
        self.sync_script = get("DAILY_SYNC_SCRIPT", str(BRIDGE / "ravensnest-sync.sh"))


def hhmm(text):
    hour, minute = (int(x) for x in text.strip().split(":"))
    return dt.time(hour, minute)


def window(date, times):
    """(send, deadline) as aware datetimes for a check-in on `date`; the deadline may fall on the next day."""
    send_at, deadline = times
    start = dt.datetime.combine(date, send_at).astimezone()
    end = dt.datetime.combine(date + dt.timedelta(days=1 if deadline <= send_at else 0), deadline).astimezone()
    return start, end


def key_of(kind, date):
    return f"{date.isoformat()}/{kind}"


# --- Schedule (pure, tested) ------------------------------------------------------------------

def label(kind):
    return "weekly review" if kind == "weekly" else f"{kind} check-in"


def due_actions(checkins, moment, times, since=None, weekdays=None):
    """What the scheduler should do at `moment`: [("compose"|"deadline"|"missed", kind, date)].

    A check-in is composed once, on its own day, between its send time and its deadline (a box
    that comes back up at 09:30 still sends the morning; one that comes back after the deadline
    records it as not sent, unless the bot was first started after that send time: `since`). A
    deadline at or before the send time is on the next day (evening 17:30, deadline 01:00). Any
    check-in still waiting for an answer past its deadline is due for the deadline action.
    """
    actions = []
    today = moment.date()
    for kind in (k for k in KINDS if k in times):
        send_at, deadline = times[kind]
        # yesterday matters only for a check-in whose deadline rolls past midnight
        dates = (today - dt.timedelta(days=1), today) if deadline <= send_at else (today,)
        for date in dates:
            if key_of(kind, date) in checkins or date.weekday() != (weekdays or {}).get(kind, date.weekday()):
                continue
            start, end = window(date, times[kind])
            if date == today and start <= moment < end:
                actions.append(("compose", kind, date))
            elif moment >= end and (since is None or since <= start):
                actions.append(("missed", kind, date))
    for key, ck in sorted(checkins.items()):
        if ck.get("status") == "sent" and moment >= dt.datetime.fromisoformat(ck["deadline"]):
            date, kind = key.split("/")
            actions.append(("deadline", kind, dt.date.fromisoformat(date)))
    return actions


def next_due(checkins, reminders, moment, times, weekdays=None):
    """The earliest moment something is due: a check-in to send, a deadline, a reminder. None if nothing.

    Everything due is compared with <=, so waking late (a slow run, a long sleep) still fires it:
    a reminder due five seconds or five minutes ago goes out on the next wake, marked late after 15.
    """
    times_due = []
    for kind in (k for k in KINDS if k in times):
        for date in (moment.date(), moment.date() + dt.timedelta(days=1)):
            if key_of(kind, date) not in checkins and date.weekday() == (weekdays or {}).get(kind, date.weekday()):
                times_due.append(window(date, times[kind])[0])
    times_due += [dt.datetime.fromisoformat(ck["deadline"]) for ck in checkins.values() if ck.get("status") == "sent"]
    times_due += [dt.datetime.fromisoformat(ck["until"]) for ck in checkins.values() if ck.get("status") == "deferred"]
    times_due += [dt.datetime.fromisoformat(r["at"]) for r in reminders if r.get("status") == "pending"]
    return min(times_due) if times_due else None


def sleep_for(due, moment):
    """Seconds to sleep: up to the next due item plus a second of slack, between 1 and MAX_SLEEP."""
    if due is None:
        return MAX_SLEEP
    return max(1.0, min(MAX_SLEEP, (due - moment).total_seconds() + 1))


# --- Ledger and daily log (deterministic writes) ----------------------------------------------

def set_ledger(root, date, kind, value):
    path = root / LEDGER
    today = dt.date.today().isoformat()
    text = path.read_text() if path.exists() else LEDGER_HEAD.format(today=today)
    col = KINDS.index(kind)
    text = text.replace("| date | morning | evening |\n|---|---|---|\n", "| date | morning | evening | weekly |\n|---|---|---|---|\n")
    lines = text.rstrip("\n").split("\n")
    prefix = f"| {date.isoformat()} |"
    for i, line in enumerate(lines):
        if line.startswith(prefix):
            cells = [c.strip() for c in line.strip("|").split("|")]
            cells += [""] * (1 + len(KINDS) - len(cells))
            cells[1 + col] = value
            lines[i] = "| " + " | ".join(cells) + " |"
            break
    else:
        cells = [date.isoformat()] + [""] * len(KINDS)
        cells[1 + col] = value
        row = "| " + " | ".join(cells) + " |"
        # keep rows in date order: insert before the first later date
        at = len(lines)
        for i, line in enumerate(lines):
            m = re.match(r"^\| (\d{4}-\d{2}-\d{2}) \|", line)
            if m and m[1] > date.isoformat():
                at = i
                break
        lines.insert(at, row)
    text = "\n".join(lines) + "\n"
    text = re.sub(r"^last_updated: .*$", f"last_updated: {today}", text, count=1, flags=re.M)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def append_daily_log(root, moment, title, body, routing, day=None, source="telegram-daily", tags="checkin, tracking"):
    date = (day or moment.date()).isoformat()
    path = root / "daily_logs" / f"{date}.md"
    if path.exists():
        text = path.read_text()
        text = re.sub(r"^last_updated: .*$", f"last_updated: {date}", text, count=1, flags=re.M)
    else:
        text = f"---\ntitle: Daily Log - {date}\ncreated: {date}\nlast_updated: {date}\n---\n\n# Daily Log - {date}\n"
    stamp = moment.strftime("%H:%M %z")
    text = (text.rstrip("\n") + f"\n\n## {stamp} - {source} - {title}\n\n"
            f"Tags: {tags}\nRouting: {routing}\n\n{body}\n")
    path.write_text(text)


# --- Bot writes the user may veto, listed under the evening opener --------------------------------

BOT_EMAIL = "vps-bot@ravensnest.local"   # every commit made on the droplet (bots, nightly, sync)
HARNESS_PATHS = (".claude/skills", ".claude/hooks", ".claude/tools", ".claude/vps", ".claude/settings.json",
                 "_prompts", ":(glob)**/CLAUDE.md", "AGENTS.md",
                 # generated by mirror_repo_context.py on every sync, and a friction queue: not behaviour
                 ":(exclude,glob)repos/*/CLAUDE.md", ":(exclude)_prompts/_harness_feedback.md")
# The interpretation and wisdom layers, the user's positions, and the content files that decide what a routine does.
# The deep-integration queues hold questions for them, not interpretation.
REVIEW_PATHS = HARNESS_PATHS + (
    "content/identity", "content/conditions", "content/synthesis", "content/wisdom", "content/positions",
    "content/tracking/tracking_schema.md", "content/tasks/calendar_rhythm.md", "content/tasks/recurring_tasks.md",
    ":(exclude,glob)content/synthesis/queue_deep_integration*.md")


# A `Review: yes` line anywhere in a commit message puts it in the evening veto list. Read from the body, not
# with %(trailers): the box's prepare-commit-msg hook appends Run-Model/Run-Tier as a paragraph of their own,
# after which git no longer parses the line above them as a trailer.
REVIEW_LINE = re.compile(r"(?mi)^Review:\s*yes\b")


def bot_edits(root, since):
    """Droplet commits since `since` flagged `Review: yes` that touched a REVIEW_PATHS file: [(hash, subject, [files])].

    Only flagged commits are listed: most bot commits are internal upkeep that needs no review. The flag goes
    on a write the user did not ask for in that conversation: interpretation, or a change to how ravensnest
    acts from now on.
    """
    proc = subprocess.run(["git", "log", f"--author={BOT_EMAIL}", f"--since={since.isoformat()}", "--no-merges",
                           "--format=%x1e%h%x1f%s%x1f%B%x1d", "--name-only", "--", *REVIEW_PATHS],
                          cwd=root, capture_output=True, text=True)
    edits = []
    for block in proc.stdout.split("\x1e")[1:]:
        head, _, names = block.partition("\x1d")
        commit, _, rest = head.partition("\x1f")
        subject, _, body = rest.partition("\x1f")
        files = [n for n in names.split("\n") if n.strip()]
        if files and REVIEW_LINE.search(body):
            edits.append((commit, subject, files))
    return edits


def edits_digest(edits):
    if not edits:
        return ""
    lines = ["Written for you since yesterday evening without your asking, readings and changes to how ravensnest works:"]
    for commit, subject, files in reversed(edits):  # oldest first
        shown = ", ".join(f"`{f}`" for f in files[:4]) + (f" +{len(files) - 4} more" if len(files) > 4 else "")
        lines.append(f"• {subject} ({commit}): {shown}")
    lines.append("No reply needed. Say if one should be undone or changed.")
    return "\n".join(lines)


# --- Reminders (written by the CLI, fired by the bot) -------------------------------------------

REPEATS = ("daily", "weekdays", "weekly")


def reminders_path(root, bot="cronos"):
    return root / ".local_conversations" / "telegram" / f"reminders_{bot}.json"


class Reminders:
    """The reminder file, locked for the length of a `with` block. Both the CLI and the bot write it."""

    def __init__(self, root, bot="cronos"):
        self.path = reminders_path(root, bot)

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.handle = open(self.path.with_suffix(".lock"), "w")
        fcntl.flock(self.handle, fcntl.LOCK_EX)
        try:
            self.data = json.loads(self.path.read_text())
        except (OSError, ValueError):
            self.data = {"next_id": 1, "items": []}
        return self.data

    def __exit__(self, *exc):
        if exc[0] is None:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, indent=1))
            tmp.replace(self.path)
        fcntl.flock(self.handle, fcntl.LOCK_UN)
        self.handle.close()


def parse_when(text, moment):
    """'YYYY-MM-DD HH:MM', 'YYYY-MM-DDTHH:MM' or 'HH:MM' (today, or tomorrow once passed), local time."""
    text = text.strip().replace("T", " ")
    if re.fullmatch(r"\d{1,2}:\d{2}", text):
        at = dt.datetime.combine(moment.date(), hhmm(text)).astimezone()
        return at if at > moment else at + dt.timedelta(days=1)
    return dt.datetime.strptime(text, "%Y-%m-%d %H:%M").astimezone()


def next_time(at, repeat, moment):
    """The next firing of a repeating reminder after `moment` (skipped occurrences are not caught up)."""
    step = dt.timedelta(days=7 if repeat == "weekly" else 1)
    while at <= moment or (repeat == "weekdays" and at.weekday() >= 5):
        at = (dt.datetime.combine(at.date() + step, at.timetz().replace(tzinfo=None))).astimezone()
    return at


def seed_standing(data, standing, moment):
    """Add a pending daily `--run` reminder for each standing turn that has none. Returns the keys added."""
    added = []
    for key, at_time in standing.items():
        if any(r.get("standing") == key and r.get("status") in ("pending", "firing") for r in data["items"]):
            continue
        at = dt.datetime.combine(moment.date(), at_time).astimezone()
        if at <= moment:
            at += dt.timedelta(days=1)
        data["items"].append({"id": data["next_id"], "at": at.isoformat(timespec="minutes"),
                              "text": STANDING[key][1], "run": True, "repeat": "daily", "standing": key,
                              "created": moment.isoformat(timespec="minutes"), "status": "pending"})
        data["next_id"] += 1
        added.append(key)
    return added


def skip_reason(text):
    """A run's answer of one `SKIP:` line means nothing is sent; returns the reason, or None to send."""
    if text and re.match(r"\s*SKIP\b", text):
        return re.sub(r"^\s*SKIP\s*:?\s*", "", text).split("\n")[0].strip()
    return None


def due_reminders(items, moment):
    return [r for r in items if r.get("status") == "pending" and dt.datetime.fromisoformat(r["at"]) <= moment]


def remind_cli(argv, root=ROOT):
    parser = argparse.ArgumentParser(prog="telegram_daily.py remind", description=(
        "Schedule a message Cronos (or, with --bot brutus, Brutus) sends on Telegram. Times are local (the host's time zone)."))
    parser.add_argument("when", nargs="?", help="'YYYY-MM-DD HH:MM', or 'HH:MM' for the next such time")
    parser.add_argument("text", nargs="*", help="the reminder; with --run, the instruction for that turn")
    parser.add_argument("--run", action="store_true",
                        help="at that time, run a turn of that bot with full tools on TEXT and send its answer")
    parser.add_argument("--bot", choices=sorted(PERSONAS), default="cronos", help="whose chat it is sent in")
    parser.add_argument("--repeat", choices=REPEATS, help="fire again every day, weekday or week")
    parser.add_argument("--list", action="store_true", help="list pending reminders")
    parser.add_argument("--cancel", type=int, metavar="ID", help="cancel a reminder")
    args = parser.parse_intermixed_args(argv)  # flags may sit anywhere, even after the text
    if not BRIDGE.exists():
        sys.exit("Reminders fire only on the droplet, where the bots run: run this there "
                 "(ssh root@<server>, cd /root/projects/ravensnest).")
    moment = now()
    with Reminders(root, args.bot) as data:
        if args.cancel:
            for r in data["items"]:
                if r["id"] == args.cancel and r["status"] == "pending":
                    r["status"] = "cancelled"
                    print(f"cancelled #{r['id']}: {r['text'][:80]}")
                    return
            sys.exit(f"no pending reminder #{args.cancel}")
        if args.list or not args.when:
            pending = [r for r in data["items"] if r["status"] == "pending"]
            for r in sorted(pending, key=lambda r: r["at"]):
                extra = (f" ({r['repeat']})" if r.get("repeat") else "") + (" [run]" if r.get("run") else "")
                print(f"#{r['id']} {r['at'][:16].replace('T', ' ')}{extra}: {r['text'][:120]}")
            if not pending:
                print("no pending reminders")
            return
        if not args.text:
            parser.error("give the reminder text")
        try:
            at = parse_when(args.when, moment)
        except ValueError:
            parser.error(f"cannot read the time {args.when!r}: use 'YYYY-MM-DD HH:MM' or 'HH:MM'")
        if args.repeat == "weekdays" and at.weekday() >= 5:
            at = next_time(at, "weekdays", at)
        if at <= moment:
            parser.error(f"{at:%Y-%m-%d %H:%M} is in the past")
        item = {"id": data["next_id"], "at": at.isoformat(timespec="minutes"), "text": " ".join(args.text),
                "run": args.run, "repeat": args.repeat, "created": moment.isoformat(timespec="minutes"),
                "status": "pending"}
        data["next_id"] += 1
        # drop finished entries older than 30 days so the file stays small
        cutoff = (moment - dt.timedelta(days=30)).isoformat()
        data["items"] = [r for r in data["items"] if r["status"] == "pending" or r["at"] >= cutoff] + [item]
    print(f"#{item['id']} set for {at:%a %Y-%m-%d %H:%M}" + (f", repeating {args.repeat}" if args.repeat else ""))


# --- Outreach (pure parts, tested) -----------------------------------------------------------

def outreach_gate(root, moment, due):
    """Why a due outreach item is not sent at all, as its ledger status; '' when it may go ahead."""
    if oc.is_muted(root, moment.date()):
        return "muted"
    if moment - due > OUTREACH_LATE:
        return "not sent"
    return ""


def voice_line(voice, own="cronos"):
    if voice == own:
        return f"{voice.capitalize()} (yours)"
    return (f"{voice.capitalize()}. This one is {voice.capitalize()}'s, sent in your chat because that bot cannot "
            f"send it now: read `_prompts/persona_{voice}.md` and write it in that voice, not yours.")


def outreach_verdict(voice, text, detail="", own="cronos"):
    """(ledger status, text to send or None) from what the composing run returned.

    A message sent in another bot's chat gets the voice's name in front; in its own chat it does not.
    """
    if text is None:
        return f"failed: {detail or 'no result'}"[:120], None
    if re.match(r"\s*SKIP\b", text):
        reason = re.sub(r"^\s*SKIP\s*:?\s*", "", text).split("\n")[0].strip()
        return f"skipped: {reason or 'no reason given'}"[:200], None
    name = voice.capitalize()
    if voice != own and not text.lstrip().lower().startswith(name.lower()):
        text = f"{name}: {text.lstrip()}"
    return "", text


# --- Claude runs ------------------------------------------------------------------------------

def model_label(model, effort):
    """`Opus · medium effort`: the line every bot shows when a message has arrived and which model answers it."""
    name = model.capitalize() if model.lower() in ("fable", "opus", "sonnet", "haiku") else model
    effort = tc.effort_for(model, effort)
    return f"{name} · {effort} effort" if effort else name


def receipt(shown, seconds, stats=None, failed=False):
    """`Opus · medium effort · 72s`, then one line each for files read and files written per tier: sent
    silently just above the answer (one notification per answer, so the line comes with it, not when
    the run starts). `stats` is the reply's ledger total from the run_receipt hook (`rr.merge`)."""
    return rr.line(stats or {}, [shown], seconds, failed)


def stewarded(root, cfg):
    """Brutus is the steward once its memory folder is there: its own system prompt in place of Claude
    Code's default, and a chat log kept across seats (`steward.py`, `_steward/CLAUDE.md`)."""
    return st is not None and cfg.persona == "brutus" and (Path(root) / st.FOLDER / "prompt_steward.md").is_file()


def system_frame(root, cfg):
    if cfg.persona == "argus":
        return ARGUS_SYSTEM.format(outreach=OUTREACH)
    if stewarded(root, cfg):   # the whole system prompt, not an addition to Claude Code's
        return st.build_prompt(root, "telegram", BRUTUS_FRAME.format(
            protocol=PROTOCOL, outreach=OUTREACH, weekly=WEEKLY_FRAME.format(skill=WEEKLY_SKILL)))
    try:
        text = (root / cfg.persona_file).read_text()
    except OSError:
        text = ""
    persona = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S).strip()
    return SYSTEM_FRAME.format(name=cfg.name, persona_key=cfg.persona, protocol=PROTOCOL, outreach=OUTREACH,
                               checkins=(CHECKIN_FRAME.format(protocol=PROTOCOL) if cfg.checkins else "")
                               + (WEEKLY_FRAME.format(skill=WEEKLY_SKILL) if cfg.weekly else ""),
                               persona=persona)


FOLD_GRACE = 300   # seconds a fold-in waits for a running tool to finish before the run is cut anyway


def claude_run(cfg, root, prompt, resume=None, timeout=REPLY_TIMEOUT, model=None, effort=None, frame=None,
               tools=TOOLS, stats=None, stop=None):
    """One headless Claude Code run as this bot's persona. Returns (text or None, session_id, detail).

    `frame` replaces the persona frame and `tools` the tool list. `stats`, a dict, collects what the run
    read, wrote and changed, from the ledger the run_receipt hook keeps for the session (`rr.merge`).
    `stop`, a threading.Event: once set, the run is ended at the next
    point where no tool is running (or after FOLD_GRACE) and returns (None, session_id, "folded"). Claude
    Code saves each finished step to the session as it goes, so a resume keeps all of it but the step in
    flight.
    """
    model, effort = model or cfg.model, effort or cfg.effort
    own = frame is None and stewarded(root, cfg)   # the steward's prompt replaces Claude Code's default
    system, system_path = frame or system_frame(root, cfg), None
    if own:
        with tempfile.NamedTemporaryFile("w", suffix=".md", prefix="brutus_telegram_", delete=False) as handle:
            handle.write(system)
        system_path = handle.name
    cmd = ["claude", "-p", "--model", model, "--max-turns", "200", "--output-format", "stream-json", "--verbose",
           "--allowedTools", tools] + (["--system-prompt-file", system_path] if own
                                       else ["--append-system-prompt", system])
    if tc.effort_for(model, effort):
        cmd += ["--effort", effort]
    if cfg.mcp_config and Path(cfg.mcp_config).is_file() and tools == TOOLS:
        cmd += ["--mcp-config", cfg.mcp_config]
    if resume:
        cmd += ["--resume", resume]
    env = {**lc.subscription_env("claude"), "RAVENSNEST_RUN_MODEL": model,
           "RAVENSNEST_RUN_EFFORT": effort or "", "RAVENSNEST_DAILY": "1", "RAVENSNEST_BOT": cfg.persona,
           **({"RAVENSNEST_STEWARD_SEAT": "telegram"} if own else {})}
    run_started = time.time()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, cwd=root, env=env, start_new_session=True)
    events, errors = queue.Queue(), []
    threading.Thread(target=lambda: [events.put(line) for line in proc.stdout] + [events.put(None)],
                     daemon=True).start()
    threading.Thread(target=lambda: errors.extend(proc.stderr), daemon=True).start()
    try:
        proc.stdin.write(prompt)
        proc.stdin.close()
    except OSError:
        pass
    data, session, tools_open, ended = {}, resume, set(), ""
    started, stop_seen = time.monotonic(), None
    while True:
        if time.monotonic() - started > timeout:
            ended = "timed out"
        elif stop is not None and stop.is_set():
            stop_seen = stop_seen or time.monotonic()
            if not tools_open or time.monotonic() - stop_seen > FOLD_GRACE:
                ended = "folded"
        if ended:
            end_group(proc)
            break
        try:
            line = events.get(timeout=0.5)
        except queue.Empty:
            continue
        if line is None:
            break
        try:
            event = json.loads(line)
        except ValueError:
            continue
        session = event.get("session_id") or session
        kind, content = event.get("type"), (event.get("message") or {}).get("content")
        blocks = [c for c in content if isinstance(c, dict)] if isinstance(content, list) else []
        if kind == "result":
            data = event
        elif kind == "assistant":
            calls = [c for c in blocks if c.get("type") == "tool_use"]
            tools_open.update(c.get("id") for c in calls)
        elif kind == "user":
            tools_open.difference_update(c.get("tool_use_id") for c in blocks if c.get("type") == "tool_result")
    proc.wait()
    if system_path:
        try:
            os.unlink(system_path)
        except OSError:
            pass
    if stats is not None and session:
        led = rr.ledger(session, root / ".local_conversations" / "receipts")
        if led["started"] >= run_started - 5:   # this run's ledger, not one a hook failed to reset
            rr.merge(stats, led)
    if ended:
        return None, session, ended
    text = (data.get("result") or "").strip()
    if proc.returncode or data.get("is_error") or not text:
        detail = " ".join(str(data.get("subtype") or "".join(errors) or "no result").split())[-300:]
        return None, session, detail
    return text, session, ""


def end_group(proc):
    """End a run this program started: its whole process group (the claude process, its tools and MCP servers)."""
    for sig, wait in ((signal.SIGTERM, 10), (signal.SIGKILL, 5)):
        try:
            os.killpg(proc.pid, sig)
            proc.wait(timeout=wait)
            return
        except ProcessLookupError:
            return
        except subprocess.TimeoutExpired:
            continue


# --- The bot ----------------------------------------------------------------------------------

class Bot:
    def __init__(self, cfg, root=ROOT):
        self.cfg, self.root = cfg, root
        self.tg = Telegram(cfg.token)
        folder = root / ".local_conversations" / "telegram"
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.state_path = folder / cfg.state_file
        self.lock = threading.Lock()
        try:
            self.state = json.loads(self.state_path.read_text())
        except (OSError, ValueError):
            self.state = {}
        self.state.setdefault("offset", 0)
        self.state.setdefault("checkins", {})
        self.state.setdefault("since", now().isoformat(timespec="seconds"))  # first start, for "not sent"
        self.pending, self.pending_dirs, self.last_msg = [], [], 0.0
        self.speak = False             # an ElevenLabs word came in: the answer still owed goes out as audio too
        self.reminders = []          # pending reminders as of the last schedule(), for the sleep length
        self.wake = threading.Event()  # set by a new message or command, so a sleeping worker answers at once
        self.jobs = []
        self.strangers = {}            # user id -> [last alert time, messages held back since]
        self.running = False           # a reply run is in flight; a new message stops it (`reply`)
        self.under_steward()
        self.stop = threading.Event()
        self.carry = None              # what a folded run was answering, for the next one

    def warn_owner(self, msg):
        """Tell the owner a stranger wrote to this bot: at once, then at most once per sender per quiet window."""
        sender = (msg.get("from") or {}).get("id")
        if self.cfg.owner is None or sender is None:
            return
        log(f"ignored a message from unauthorised user {sender}")
        last, skipped = self.strangers.get(sender, (0.0, 0))
        if time.monotonic() - last < STRANGER_QUIET:
            self.strangers[sender] = [last, skipped + 1]
            return
        self.strangers[sender] = [time.monotonic(), 0]
        try:
            self.tg.call("sendMessage", chat_id=self.cfg.owner, text=stranger_alert(msg, skipped)[:4000],
                         link_preview_options={"is_disabled": True})
        except TelegramError as exc:
            log(f"stranger alert failed: {exc}")

    # state
    def save(self):
        with self.lock:
            tmp = self.state_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.state, indent=1))
            tmp.replace(self.state_path)

    def sync(self):
        script = self.cfg.sync_script
        if script and Path(script).is_file():
            subprocess.run(["bash", script], capture_output=True, timeout=1200)

    def send(self, text, silent=False, content=True):
        try:
            self.tg.send(self.cfg.owner, text, silent=silent)
        except TelegramError as exc:
            log(f"send failed: {exc}")
            return
        if content and not silent and len(text) >= SPEAKABLE_MIN and not text.startswith(NOT_CONTENT):
            self.state["last_content"] = text   # what a bare "ElevenLabs" reads out (`read_out`)
            self.save()

    def latest(self):
        sent = [(ck.get("sent_at", ""), key) for key, ck in self.state["checkins"].items() if ck.get("sent_at")]
        return max(sent)[1] if sent else None

    # scheduled work
    def schedule(self):
        moment = now()
        since = dt.datetime.fromisoformat(self.state["since"])
        for key, ck in list(self.state["checkins"].items()):   # a deferred opener whose hour is up is due again
            if ck.get("status") == "deferred" and dt.datetime.fromisoformat(ck["until"]) <= moment:
                del self.state["checkins"][key]
        for action, kind, date in due_actions(self.state["checkins"], moment, self.cfg.times, since,
                                              self.cfg.weekdays):
            key = key_of(kind, date)
            if action == "missed":
                self.state["checkins"][key] = {"status": "not sent"}
                set_ledger(self.root, date, kind, "not sent")
                log(f"{key}: deadline passed before it could be sent")
            elif action == "compose" and kind == "weekly" and self.live(moment):
                # the user is mid-conversation here and the opener would start a fresh chat: look again in an hour
                self.state["checkins"][key] = {"status": "deferred", "until": (moment + DEFER).isoformat(timespec="seconds")}
                log(f"{key}: a conversation is going on; deferred to {moment + DEFER:%H:%M}")
            elif action == "compose":
                self.state["checkins"][key] = {"status": "composing"}
                self.jobs.append(("compose", kind, date))
            elif action == "deadline":
                self.state["checkins"][key]["status"] = "closing"
                self.jobs.append(("deadline", kind, date))
            self.save()
        self.reminders = []
        if self.cfg.standing:
            with Reminders(self.root, self.cfg.persona) as data:
                for key in seed_standing(data, self.cfg.standing, moment):
                    log(f"standing turn {key} scheduled")
        if reminders_path(self.root, self.cfg.persona).exists():
            with Reminders(self.root, self.cfg.persona) as data:
                for r in due_reminders(data["items"], moment):
                    r["status"] = "firing"
                    self.jobs.append(("remind", r["id"], None))
                self.reminders = [dict(r) for r in data["items"] if r["status"] == "pending"]

    def live(self, moment):
        last = self.state.get("last_message_at")
        return bool(last) and moment - dt.datetime.fromisoformat(last) < LIVE_CHAT

    def fire(self, rid):
        with Reminders(self.root, self.cfg.persona) as data:
            r = next((x for x in data["items"] if x["id"] == rid), None)
        if not r or r["status"] != "firing":
            return
        moment = now()
        due = dt.datetime.fromisoformat(r["at"])
        late = f" (due {due:%H:%M}, sent late)" if moment - due > dt.timedelta(minutes=15) else ""
        if r.get("outreach"):
            self.outreach(r["outreach"], moment, due, late)
        elif r.get("run"):
            self.sync()   # the turn reads what the desk pushed today
            chat = self.chat()
            prompt = (f"[{self.cfg.name} · {moment:%a %d %b %H:%M} · a timed message scheduled {r['created'][:16]}"
                      f"{late}; write it now, to the user]\n\n{STANDING[r['standing']][1] if r.get('standing') in STANDING else r['text']}")
            with Typing(self.tg, self.cfg.owner):
                text, session, detail = claude_run(self.cfg, self.root, prompt, resume=chat.get("session"),
                                                   model=chat.get("model"), effort=chat.get("effort"))
            if session:
                chat["session"] = session
                self.save()
            reason = skip_reason(text)
            if reason is not None:
                log(f"reminder #{rid}: skipped ({reason[:120]})")
            else:
                self.send(text or f"⏰ {r['text']}{late}\n(The run meant to write this failed: {detail}.)")
            self.sync()
        else:
            self.send(f"⏰ {r['text']}{late}")
        with Reminders(self.root, self.cfg.persona) as data:
            for x in data["items"]:
                if x["id"] == rid:
                    if x.get("repeat"):
                        x["at"] = next_time(due, x["repeat"], moment).isoformat(timespec="minutes")
                        x["status"] = "pending"
                    else:
                        x["status"] = "done"
        log(f"reminder #{rid} fired")

    def outreach(self, item, moment, due, late):
        """Send one scheduled outreach item, or record why not. The ledger row is written here, not by the model."""
        if oc is None:
            log(f"outreach {item.get('id')}: outreach.py is not installed, not sent")
            return
        status = outreach_gate(self.root, moment, due)
        if status:
            oc.update_row(self.root, item["id"], status=status)
            log(f"outreach {item['id']}: {status}")
            self.sync()
            return
        own = self.cfg.persona
        prompt = OUTREACH_PROMPT.format(name=self.cfg.name, stamp=f"{moment:%a %d %b %H:%M}",
                                        id=item["id"], late=late, protocol=OUTREACH, voice=voice_line(item["voice"], own),
                                        what=item["what"], why=item["why"],
                                        source=item.get("source") or "(none given)", key=item["key"])
        chat = self.chat()
        with Typing(self.tg, self.cfg.owner):
            text, session, detail = claude_run(self.cfg, self.root, prompt, resume=chat.get("session"),
                                               model=chat.get("model"), effort=chat.get("effort"))
            if text is None and chat.get("session"):
                log(f"outreach {item['id']}: resume of {chat['session']} failed ({detail}); retrying fresh")
                text, session, detail = claude_run(self.cfg, self.root, prompt,
                                                   model=chat.get("model"), effort=chat.get("effort"))
        if session:
            chat["session"] = session
        verdict, text = outreach_verdict(item["voice"], text, detail, own)
        if text:
            try:
                self.send(text)
                self.chatlog("brutus", text)
            except TelegramError as exc:
                verdict = f"failed: could not send ({exc})"[:120]
            else:
                sent = now()
                verdict = f"sent {sent:%H:%M}"
                oc.set_open(self.root, own, item["id"], item["voice"], item["key"], text, sent)
        self.save()
        oc.update_row(self.root, item["id"], status=verdict)
        log(f"outreach {item['id']}: {verdict}")
        self.sync()

    def chat(self):
        return self.state.setdefault("chat", {"session": None, "model": None, "effort": None})

    def steward(self):
        return stewarded(self.root, self.cfg)

    def under_steward(self):
        """Once, when Brutus first runs as the steward: the session that began under the old appended
        prompt is not resumed, because a resumed session keeps the prompt of its first turn."""
        if self.steward() and not self.state.get("steward"):
            self.chat()["session"] = None
            self.state["steward"] = True
            self.save()

    def chatlog(self, speaker, text, moment=None):
        """Brutus's chat with the user is kept verbatim in `_steward/chat/`, whichever seat it happens at."""
        if text and self.steward():
            try:
                st.append(self.root, speaker, "telegram", text, moment)
            except OSError as exc:
                log(f"chat log failed: {exc}")

    def digest(self):
        """After `new`: Brutus writes a few lines on the conversation that just ended into its memory."""
        try:
            asked, text = st.digest(self.root, latest=True)
            log(f"digest of {asked} conversation(s): {text[:200]}")
        except Exception as exc:  # noqa: BLE001  a failed digest is caught up by the night run
            log(f"digest failed: {exc}")
        self.sync()

    def compose(self, kind, date, manual=False):
        key = key_of(kind, date)
        openers = "\n".join(f"- {o['at'][:16]} ({o['kind']}): {o['text'][:400]}"
                             for o in self.state.get("openers", [])) or "(none yet)"
        prompt = (WEEKLY_PROMPT.format(weekday=date.strftime("%A"), date=date.isoformat(), skill=WEEKLY_SKILL,
                                       openers=openers) if kind == "weekly" else
                  COMPOSE_PROMPT.format(kind=kind, Kind=kind.capitalize(), weekday=date.strftime("%A"),
                                        date=date.isoformat(), protocol=PROTOCOL, openers=openers))
        log(f"{key}: composing ({self.cfg.model} {self.cfg.effort})")
        with Typing(self.tg, self.cfg.owner):
            text, session, detail = claude_run(self.cfg, self.root, prompt, timeout=COMPOSE_TIMEOUT)
        if text is None:
            log(f"{key}: compose failed ({detail}); sending the plain fallback")
            text, session = FALLBACK[kind], None
        deadline = window(date, self.cfg.times[kind])[1]
        if manual and deadline <= now():
            deadline = now() + dt.timedelta(hours=4)
        if kind == "evening":
            # Deterministic, not left to the model: every write a bot flagged for review since the last
            # evening is listed under the opener, so the user gets the chance to veto it; no reply is needed.
            since = self.state.get("edits_since") or (now() - dt.timedelta(days=1)).isoformat(timespec="seconds")
            digest = edits_digest(bot_edits(self.root, dt.datetime.fromisoformat(since)))
            if digest:
                text += "\n\n" + digest
        self.send(text)
        self.chatlog("brutus", text)
        sent = now().isoformat(timespec="seconds")
        self.state["checkins"][key] = {"status": "sent", "sent_at": sent,
                                       "deadline": deadline.isoformat(timespec="seconds")}
        # each check-in starts a fresh chat history; the default model and effort come back with it
        self.state["chat"] = {"session": session, "model": None, "effort": None}
        self.state["openers"] = ([{"at": sent, "kind": kind, "text": text}] + self.state.get("openers", []))[:6]
        if kind == "evening":
            self.state["edits_since"] = sent
        self.save()
        self.sync()

    def close(self, kind, date):
        key = key_of(kind, date)
        ck = self.state["checkins"][key]
        if ck.get("status") != "closing":
            return
        sent = dt.datetime.fromisoformat(ck["sent_at"])
        deadline = dt.datetime.fromisoformat(ck["deadline"])
        set_ledger(self.root, date, kind, "incomplete")
        append_daily_log(self.root, now(), f"{label(kind).capitalize()}: no answer, logged incomplete",
                         f"The {label(kind)} sent at {sent:%H:%M} had no reply by {deadline:%H:%M}. "
                         "Nothing was tracked from it.", f"`{LEDGER}`", day=date)
        ck["status"] = "incomplete"
        self.save()
        self.send(f"⛔ {label(kind).capitalize()} {date:%a %d %b}: no answer by {deadline:%H:%M}. "
                  "Logged as incomplete. A late answer still counts.")
        self.sync()

    # replies
    def context_line(self, moment):
        """The bracketed line before the user's message: the time and, if any, the check-in it belongs to."""
        key = self.latest()
        ck = self.state["checkins"].get(key) if key else None
        head = f"[{self.cfg.name} · {moment:%a %d %b %H:%M}"
        if not ck or ck.get("status") == "not sent":
            return head + "]"
        date, kind = key.split("/")
        deadline = dt.datetime.fromisoformat(ck["deadline"]) if ck.get("deadline") else moment
        if ck.get("status") == "incomplete" and moment - deadline > LATE_ANSWER:
            return head + "]"   # long past: this message is not an answer to it, and the ledger keeps `incomplete`
        if ck.get("status") in ("sent", "closing", "incomplete"):
            late = ck["status"] == "incomplete" or moment >= deadline
            set_ledger(self.root, dt.date.fromisoformat(date), kind,
                       f"{'late' if late else 'answered'} {moment:%H:%M}")
            ck["status"], ck["answered_at"] = "answered", moment.isoformat(timespec="seconds")
            self.save()
            return head + f" · answering the {label(kind)} of {date}" + (", after its deadline]" if late else "]")
        answered = dt.datetime.fromisoformat(ck.get("answered_at") or ck["sent_at"])
        if moment - answered < dt.timedelta(hours=3):
            return head + f" · the {label(kind)} conversation continues]"
        return head + "]"

    def reply(self, items, dirs):
        """Answer the user's batch of messages. A message that arrives while the run goes stops it at the next point
        where no tool is running, and the next run resumes the session and answers everything together
        (`claude_run`'s `stop`). The receipt counts from the first message and across folded runs."""
        moment = now()
        chat = self.chat()
        carry, self.carry = self.carry, None
        said = "\n\n".join(items).strip()
        opened = oc.take_open(self.root, self.cfg.persona, moment, OUTREACH_OPEN) if oc else ""
        body = opened + "\n\n" + said
        if self.steward():
            self.under_steward()
            if chat.get("session"):      # a fresh session gets the open conversation in its prompt instead
                elsewhere, _ = st.unseen(self.root, chat.get("cursor"), "telegram")
                if elsewhere:
                    body = elsewhere + "\n\n" + body.strip()
        if carry:
            body = (f"[Your run on the user's message below was cut off before you answered, because the user sent more. The "
                    f"session may already hold part of that work; carry on from it and answer both together.]\n\n"
                    f"{carry['body'].strip()}\n\n[Then the user added:]\n\n{body.strip()}")
            stats, started, dirs = carry["stats"], carry["started"], carry["dirs"] + dirs
        else:
            stats, started = {}, time.monotonic()
        text = self.context_line(moment) + "\n\n" + body.strip()
        model, effort = chat.get("model"), chat.get("effort")
        speak, self.speak = self.speak or bool(carry and carry["speak"]), False
        if speak:
            text += "\n\n" + tts.FOR_THE_EAR
        shown = model_label(model or self.cfg.model, effort or self.cfg.effort)
        self.stop = threading.Event()
        self.running = True
        folded = False
        try:
            with Typing(self.tg, self.cfg.owner):
                answer, session, detail = claude_run(self.cfg, self.root, text, resume=chat.get("session"),
                                                     model=model, effort=effort, stats=stats, stop=self.stop)
                if answer is None and chat.get("session") and detail not in ("folded", "timed out"):
                    log(f"resume of {chat['session']} failed ({detail}); retrying fresh")
                    answer, session, detail = claude_run(
                        self.cfg, self.root, text + "\n\n(The previous session could not be resumed; this is a "
                        "fresh one. Today's daily log has what was said earlier.)", model=model, effort=effort,
                        stats=stats, stop=self.stop)
            folded = detail == "folded"
        finally:
            self.chatlog("user", said, moment)   # after the run, so a fresh session's prompt does not hold it twice
            if not folded:
                for folder in dirs:
                    subprocess.run(["rm", "-rf", folder])
        if session:
            chat["session"] = session
            self.save()
        if folded:
            log(f"run folded into the next one ({time.monotonic() - started:.0f}s so far)")
            self.carry = {"body": body, "stats": stats, "started": started, "dirs": dirs, "speak": speak}
            return
        # The receipt goes out silently right before the answer, so the answer is the one notification.
        self.send(receipt(shown, time.monotonic() - started, stats, failed=not answer), silent=True)
        self.send(answer or f"⚠️ The run failed ({detail}). Your message is not filed yet; send it again, "
                            "or it waits for the desk.")
        if answer and self.steward():
            self.chatlog("brutus", answer)
            chat["cursor"] = st.count(self.root)
            self.save()
        # Answered: a bare "ElevenLabs" from here on reads this answer out (`read_out`); one sent while
        # the run went makes it spoken now.
        self.running = False
        speak, self.speak = speak or self.speak, False
        if answer and speak:
            self.say(answer)
        self.sync()

    def say(self, text):
        """The answer once more, spoken in this bot's ElevenLabs voice."""
        with tempfile.TemporaryDirectory() as folder:
            try:
                with Typing(self.tg, self.cfg.owner):
                    files = tts.synthesize(text, self.cfg.persona, folder)
                for path, kind in files:
                    self.tg.send_media(self.cfg.owner, path, kind)
            except (RuntimeError, TelegramError, OSError) as exc:
                self.send(f"⚠️ No audio: {exc}")

    def directives(self, text, first=True):
        """`new`, model, effort and ElevenLabs words at the start or the end of a message, as on the main
        bot. Returns the rest of the text. A later message of the same batch, or one that folds into a
        run, takes them too, except a leading `new`, which there is more likely just a word."""
        speak, text = tts.peel_trigger(text)
        head = text.split(None, 1)
        reset = first and bool(head) and head[0].lower().strip(".,:;!?") == "new"
        if reset:
            text = head[1] if len(head) > 1 else ""
        if not speak:   # `New. ElevenLabs. Opus. …` and `Opus. ElevenLabs. …` work too
            speak, text = tts.peel_trigger(text)
        found, rest = tc.peel(text)
        if not speak:
            speak, rest = tts.peel_trigger(rest)
        tail = split_tail(rest)   # `… what do you think? Opus high effort. ElevenLabs.`
        if tail:
            more, said, rest = tail
            reset = reset or more["control"] == "new"
            speak = speak or said
            found = {k: more[k] or found[k] for k in ("model", "effort")}
        chat = self.chat()
        if reset:
            self.state["chat"] = chat = {"session": None, "model": None, "effort": None}
            if self.steward() and st.close(self.root, "telegram"):
                self.jobs.append(("digest", None, None))   # the ended conversation's few lines, after the answer
        self.speak = self.speak or speak
        if found["model"]:
            chat["model"] = found["model"]
        if found["effort"]:
            chat["effort"] = found["effort"]
        if reset or found["model"] or found["effort"]:
            self.save()
            if not rest.strip():
                bits = (["New chat"] if reset else []) + [model_label(chat.get("model") or self.cfg.model,
                                                                      chat.get("effort") or self.cfg.effort)]
                self.send(" · ".join(bits) + ". What's up?")
        return rest

    def read_out(self, msg):
        """A message that is only the ElevenLabs word. As a reply to one of this bot's
        messages it reads that message out. Sent while an answer is still owed (a run going, messages
        waiting, a folded run), it makes that answer spoken, so the word can come a little after the
        question. Otherwise it reads out the last real answer this bot sent."""
        replied = msg.get("reply_to_message") or {}
        quoted = replied.get("text") or replied.get("caption") or ""
        if (replied.get("from") or {}).get("is_bot") and quoted.strip():
            self.jobs.append(("say", quoted, None))
        elif self.running or self.pending or self.carry:
            self.speak = True
            return
        elif self.state.get("last_content"):
            self.jobs.append(("say", self.state["last_content"], None))
        else:
            self.send("Nothing of mine to read out yet.", content=False)
            return
        self.wake.set()

    def take(self, msg):
        chat = msg.get("chat", {})
        if (msg.get("from") or {}).get("id") not in self.cfg.allowed:
            if msg:
                self.warn_owner(msg)
            return
        if chat.get("type") != "private":   # the owner in a group: answered only in the private chat
            return
        text = (msg.get("text") or msg.get("caption") or "").strip()
        command = text.split()[0].split("@")[0].lower() if text.startswith("/") else ""
        if command[1:] in self.cfg.times:   # /morning, /evening in the Cronos chat; /weekly in Brutus's
            self.jobs.append(("compose_now", command[1:], now().date()))
            self.wake.set()
            return
        if command == "/new":
            text = "new " + text.split(None, 1)[1] if len(text.split(None, 1)) > 1 else "new"
        elif command == "/status":
            self.send(self.status())
            return
        elif command in ("/start", "/help"):
            checkins = ("I also open a check-in at {} (answer by {}) and at {} (answer by {}), each in a fresh chat; "
                        "/morning or /evening opens one now. "
                        .format(*(f"{t:%H:%M}" for k in ("morning", "evening") for t in self.cfg.times[k])) if self.cfg.checkins else "")
            if self.cfg.weekly:
                checkins += ("On Sundays at {:%H:%M} I open the weekly review, to be answered by midnight; /weekly opens "
                             "it now. ".format(self.cfg.times["weekly"][0]))
            self.send(f"I'm {self.cfg.name}. Talk to me any time. {checkins}Voice notes and photos "
                      "work. `new` starts a fresh chat; a model or effort word switches; a message that starts or "
                      "ends with ElevenLabs gets its answer spoken too, and ElevenLabs on its own reads out my last "
                      "answer (or the one you reply to); /status shows where things stand.", content=False)
            return
        audio = msg.get("voice") or msg.get("audio") or tc.audio_document(msg.get("document"))
        if tts.only_trigger(text) and not audio:
            self.read_out(msg)
            return
        first = not (self.pending or self.running or self.carry)
        if text:
            text = self.directives(text, first)
        if audio:
            try:
                spoken = self.transcribe(audio)
            except (ValueError, TelegramError, OSError) as exc:
                self.send(f"⚠️ {exc}")
                return
            if not text and tts.only_trigger(spoken):
                self.read_out(msg)
                return
            if not text:   # leading words work when spoken, as on the main bot
                spoken = self.directives(spoken, first)
            text = (text + "\n\n" if text else "") + spoken
        doc = msg.get("document") or {}
        image = (msg.get("photo") or [None])[-1] or (doc if (doc.get("mime_type") or "").startswith("image/") else None)
        if image:
            try:
                folder = tempfile.mkdtemp(prefix=f"{self.cfg.persona}-img-")
                path = self.tg.download(image["file_id"], folder)
                self.pending_dirs.append(folder)
                text = f"[Image: {path} — open it with the Read tool]" + (f"\n{text}" if text else "")
            except (TelegramError, OSError) as exc:
                self.send(f"⚠️ Couldn't fetch the image: {exc}")
        elif doc and not audio:   # any other file: saved for the run to read
            try:
                folder = tempfile.mkdtemp(prefix=f"{self.cfg.persona}-file-")
                path = self.tg.download(doc["file_id"], folder)
                self.pending_dirs.append(folder)
                text = f"[File: {path} — open it with the Read tool]" + (f"\n{text}" if text else "")
            except (TelegramError, OSError) as exc:
                self.send(f"⚠️ Couldn't fetch the file: {exc}")
        if text:
            self.pending.append(text)
            self.state["last_message_at"] = now().isoformat(timespec="seconds")
            self.last_msg = time.monotonic()
            if self.running:   # fold it into the run that is going: stop that at its next safe point
                self.stop.set()
            self.wake.set()

    def transcribe(self, audio):
        if not self.cfg.assemblyai:
            raise ValueError("No ASSEMBLYAI_API_KEY, so voice notes cannot be transcribed.")
        with tempfile.TemporaryDirectory() as folder:
            path = self.tg.download(audio["file_id"], folder)
            text = tc.transcribe(self.root, path, False, self.cfg.assemblyai)
        self.send(f"🎙 {text[:3500]}", content=False)
        return text

    def status(self):
        today = now().date()
        lines = []
        for kind in (k for k in KINDS if k in self.cfg.times):
            ck = self.state["checkins"].get(key_of(kind, today))
            send_at, deadline = self.cfg.times[kind]
            lines.append(f"{kind}: {ck['status'] if ck else f'not yet (sends {send_at:%H:%M})'}"
                         f" · deadline {deadline:%H:%M}")
        chat = self.chat()
        lines.append(f"chat: {model_label(chat.get('model') or self.cfg.model, chat.get('effort') or self.cfg.effort)}, "
                     + ("session open" if chat.get("session") else "fresh next message"))
        return "\n".join(lines)

    # loops
    def worker(self):
        # Event-driven: sleep until the next check-in, deadline or reminder (at most MAX_SLEEP), and
        # wake at once for the user's messages. A reminder set from elsewhere is seen on the next wake.
        while True:
            try:
                self.wake.clear()
                if self.pending or self.carry:
                    quiet = BATCH_SECONDS - (time.monotonic() - self.last_msg)
                    if quiet > 0:
                        self.wake.wait(quiet)
                        continue
                    self.running = True   # from here an ElevenLabs word belongs to this answer (`read_out`)
                    items, dirs, self.pending, self.pending_dirs = self.pending, self.pending_dirs, [], []
                    try:
                        self.reply(items, dirs)
                    finally:   # only once the answer (and its audio) is out
                        self.running = False
                elif self.jobs:
                    job, kind, date = self.jobs.pop(0)
                    if job == "compose":
                        self.compose(kind, date)
                    elif job == "compose_now":
                        self.compose(kind, date, manual=True)
                    elif job == "deadline":
                        self.close(kind, date)
                    elif job == "remind":
                        self.fire(kind)
                    elif job == "say":
                        self.say(kind)
                    elif job == "digest":
                        self.digest()
                else:
                    self.schedule()
                    if not self.jobs:
                        moment = now()
                        self.wake.wait(sleep_for(next_due(self.state["checkins"], self.reminders, moment,
                                                          self.cfg.times, self.cfg.weekdays), moment))
            except Exception:  # noqa: BLE001 - the loop must survive one bad job
                log("worker error:\n" + traceback.format_exc())
                time.sleep(5)

    def recover(self):
        # A restart mid-run leaves "composing"/"closing" behind: let the schedule pick them up again.
        for ck in self.state["checkins"].values():
            if ck.get("status") == "composing":
                ck.clear()
            elif ck.get("status") == "closing":
                ck["status"] = "sent"
        self.state["checkins"] = {k: v for k, v in self.state["checkins"].items() if v}
        if reminders_path(self.root, self.cfg.persona).exists():
            with Reminders(self.root, self.cfg.persona) as data:
                for r in data["items"]:
                    if r["status"] == "firing":
                        r["status"] = "pending"
        cutoff = (now().date() - dt.timedelta(days=14)).isoformat()
        self.state["checkins"] = {k: v for k, v in self.state["checkins"].items() if k[:10] >= cutoff}
        self.save()

    def run(self):
        self.recover()
        try:
            checkins = [{"command": "morning", "description": "send the morning check-in now"},
                        {"command": "evening", "description": "send the evening check-in now"}]
            weekly = [{"command": "weekly", "description": "open the weekly review now"}]
            self.tg.call("setMyCommands", commands=(checkins if self.cfg.checkins else []) + (weekly if self.cfg.weekly else []) + [
                {"command": "new", "description": "start a fresh chat"},
                {"command": "status", "description": "the chat's model, and today's check-ins"}])
        except TelegramError as exc:
            log(f"setMyCommands failed: {exc}")
        threading.Thread(target=self.worker, daemon=True).start()
        log(f"{self.cfg.persona} running")
        while True:
            try:
                updates = self.tg.call("getUpdates", _timeout=60, offset=self.state["offset"], timeout=45,
                                       allowed_updates=["message"])
            except TelegramError as exc:
                log(f"getUpdates: {exc}")
                time.sleep(10)
                continue
            for update in updates:
                self.state["offset"] = update["update_id"] + 1
                try:
                    self.take(update.get("message") or {})
                except Exception:  # noqa: BLE001
                    log("message error:\n" + traceback.format_exc())
            if updates:
                self.save()


def doctor(cfg):
    report = {"persona": cfg.persona, "token": bool(cfg.token), "allowed_users": len(cfg.allowed), "assemblyai": bool(cfg.assemblyai),
              "model": f"{cfg.model} {cfg.effort}",
              "times": {k: [f"{t:%H:%M}" for t in v] for k, v in cfg.times.items()},
              "mcp_config": Path(cfg.mcp_config).is_file(), "sync_script": Path(cfg.sync_script).is_file(),
              "protocol": (ROOT / PROTOCOL).is_file(), "persona_file": (ROOT / cfg.persona_file).is_file(), "claude": lc.probe("claude")}
    if cfg.token:
        try:
            report["bot"] = "@" + Telegram(cfg.token).call("getMe")["username"]
        except TelegramError as exc:
            report["bot"] = f"getMe failed: {exc}"
    return report


def main():
    cfg = Config()
    args = sys.argv[1:]
    if args[:1] == ["doctor"]:
        print(json.dumps(doctor(cfg), indent=2))
        return
    if args[:1] == ["remind"]:
        remind_cli(args[1:])
        return
    if args[:1] == ["compose"] and len(args) == 2 and args[1] in cfg.times:
        date = now().date()
        prompt = (WEEKLY_PROMPT.format(weekday=date.strftime("%A"), date=date.isoformat(), skill=WEEKLY_SKILL,
                                       openers="(not shown in a dry run)") if args[1] == "weekly" else
                  COMPOSE_PROMPT.format(kind=args[1], Kind=args[1].capitalize(), weekday=date.strftime("%A"),
                                        date=date.isoformat(), protocol=PROTOCOL, openers="(not shown in a dry run)"))
        text, _, detail = claude_run(cfg, ROOT, prompt, timeout=COMPOSE_TIMEOUT)
        print(text or f"(compose failed: {detail})")
        return
    if not cfg.token:
        sys.exit(f"telegram_daily: no bot token for {cfg.persona} ({PERSONAS[cfg.persona]['token']} in "
                 f"{PERSONAS[cfg.persona]['env']}).")
    if not cfg.allowed:
        sys.exit("telegram_daily: no allowed users (DAILY_ALLOWED_USERS, or ALLOWED_USERS in .env).")
    Bot(cfg).run()


if __name__ == "__main__":
    main()
