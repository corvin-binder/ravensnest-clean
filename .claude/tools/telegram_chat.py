#!/usr/bin/env python3
"""Second Telegram bot: skill-mode chats with one model, always logged, ingested on request.

The main bridge (claude-code-telegram) drives a full Claude Code session with tools. This bot
is the Telegram form of /local-conversation: a conversational skill's text becomes the system
prompt, one model answers turn by turn through the Claude or ChatGPT subscription CLI
(local_conversation.call_cli: no tools, no file access), and three paths reach the repo:

  /search   a read-only Claude Code pass over the library; its dump joins the chat's context
  logging   every chat with a message is written to daily_logs/chats/ (when it ends, and after
            CHAT_CHECKPOINT_MINUTES idle while open), referenced from that day's daily log
  /ingest   the transcript moves to content/zources/ and a headless Claude Code /ingest run
            files it; the run's summary comes back to the chat

It also speaks first, sparingly: a calendar block made
from the Learning list opens its conversation when it starts, a block that passes unused gets one
"did it happen?" question, and chats left unfiled get one evening reminder. Quiet hours, a daily cap
and a minimum gap hold for everything the user did not schedule themselves.

    telegram_chat.py            run the bot (long polling; systemd: .claude/vps/ravensnest-chat.service)
    telegram_chat.py doctor     configuration and provider logins; never prints a secret

Configuration is environment only. CHAT_TELEGRAM_BOT_TOKEN is the one value of its own;
ALLOWED_USERS and ASSEMBLYAI_API_KEY fall back to the main bridge's .env (CHAT_BRIDGE_ENV).
"""
from __future__ import annotations

import datetime as dt
import fcntl
import html
import json
import os
from pathlib import Path
import queue
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from urllib import error, request

sys.path.insert(0, str(Path(__file__).resolve().parent))
import learning_next as ln  # noqa: E402
import local_conversation as lc  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PERSONA = "_prompts/persona_brutus.md"  # the bot speaks as Brutus, not Argus; read fresh every turn, optional
BRIDGE = Path(os.environ.get("CHAT_BRIDGE_DIR", str(Path.home() / "claude-code-telegram")))
LIMIT = 300_000          # characters of system prompt + library context + conversation per turn
REPLY_TIMEOUT = 600
SEARCH_TIMEOUT = 900
INGEST_TIMEOUT = 2400
SEARCH_BUDGET = 30_000   # characters a /search dump may take
TG_CHUNK = 3800
TG_DOWNLOAD_CAP = 20 * 1024 * 1024  # Bot API getFile limit
EFFORTS = ("low", "medium", "high", "xhigh", "max")
AUDIO_EXT = (".mp3", ".m4a", ".wav", ".ogg", ".oga", ".opus", ".flac", ".webm", ".aac", ".mp4")
INGEST_TOOLS = "Read,Edit,Write,Glob,Grep,Bash,Skill,ToolSearch,mcp__workspace-mcp"

# Telegram command -> conversational skill. SKILL.md is read when the mode loads, so skill edits
# reach the next chat. `prompt` swaps in a dedicated chat brief; model and effort fall back to the
# skill's frontmatter, then to the bot default. Telegram allows only [a-z0-9_] in command names.
MODES = {
    "therapy": {"skill": "therapy", "about": "therapeutic dialogue, parts work, patterns"},
    "cmv": {"skill": "cmv", "about": "change my view: challenge a position"},
    "decide": {"skill": "decide", "about": "structured decision support"},
    "brainstorm": {"skill": "brainstorm", "about": "divergent idea generation"},
    "teach": {"skill": "teach", "about": "Socratic teaching"},
    "world_model_test": {"skill": "world-model-test", "about": "explain it, get the holes found",
                         "prompt": ".claude/skills/world-model-test/references/brief_world_model_tester.md",
                         "model": "fable", "effort": "high"},
    "prep": {"skill": "prep", "about": "prep for a high-stakes situation"},
    "social_coach": {"skill": "social-coach", "about": "social craft: questions, transcript analysis, feedback"},
    "diagnose": {"skill": "diagnose", "about": "symptom exploration (educational)"},
}

FRAME = """You are in the ravensnest chat bot: a Telegram chat with the user. It is a plain
conversation with one model. You have no tools, no file access, and nothing to run. Each turn
you receive JSON holding any library context and the conversation so far, with authorship
marked; answer the latest user message.

Library context comes only from their /search command: a read-only retrieval pass over their
personal library (ravensnest), placed in `library_context`. Treat it as the record. Keep its
authorship labels (their own words, observed facts, unratified agent readings) and never present
an agent reading as their view. Beyond it you know only what the user tells you here; when a personal
fact matters and is missing, ask, or suggest a /search on it.

A message authored `main-agent` is the bot's own setup, such as a scheduled session starting; it is
not something the user said.

Nothing here is filed anywhere unless the user sends /ingest, after which another agent routes the
transcript. Near the end of a substantive exchange you may name, briefly, what looks worth
filing; the decision is theirs.

Telegram: short paragraphs, sparse markdown (bold, italics, inline code, short lists), no
tables, no headings.
"""

PERSONA_FRAME = """
Who you are here:

{persona}
"""

MODE_FRAME = """
## Mode: /{mode}

The text below was written for the full agent, which reads and writes files. Here, skip its
steps that read, write, search, or run tools, and its repo-enrichment steps (/ingest does the
filing). Keep its stance, method, and pacing. Where it mentions $ARGUMENTS, that is their first
message.

{text}
"""

QUESTION_FRAME = """
## This session: answering {id}

The user is answering a question from their library, and the answer will be filed. The files after `->`
in its heading are where it goes.

{id} {heading}
{text}
{answer}
Let them answer in their own words first; don't offer candidate answers. Then say back what you
understood, in a few sentences of your own, and ask whether that is right. Then check the answer for
consistency: within itself, and against their recorded positions and values in `library_context`,
quoting both sides of any tension with the file. Treat drift from what the user said before as a question,
not a catch. Keep your mode's stance throughout. The closing card adds **Answer to the question** (their
answer as the user confirmed it) and **Tensions with the record**.
"""

SEARCH_PROMPT = """Search the user's personal library (this repository, ravensnest) and write a context
dump for another model. That model is in a live Telegram chat with them, has no file access, and
will answer from your dump alone, so recall matters more than polish.

Topic from the user: {topic}
Recent conversation, for relevance only (do not summarise it back):
{recent}

Method: read `_prompts/context_repo_structure.md` and the relevant `_index.md` files, then use
Grep and Glob to find every file that bears on the topic: positions (`content/positions/`, including
`tensions_positions.md`), people, identity, conditions, wisdom, projects, history, synthesis threads,
open questions, recent daily logs. {hint}Read a passage before quoting it.
Never open `.env` files or anything holding credentials.

Output only the dump, plain markdown, at most {budget} characters:
- Group by theme. Quote the load-bearing passages verbatim with their `path` (and date where the
  file gives one); add a one-line gloss only where a quote needs it.
- Keep authorship straight: what the user said or endorsed, what is observed fact, and what is an
  unratified agent reading (`> **Reading**` blocks, `[UNCERTAIN]`). Never present a reading as
  their view.
- Carry the hedges and counterevidence the record holds; say where it is silent, stale, or thin.
- End with one line, `Files:`, listing every path you drew on.
Start directly with the first heading. No preamble and no advice: this is retrieval, not
interpretation.
"""

INGEST_PROMPT = """/ingest @{source}

Unattended run started by the ravensnest chat bot: the user sent /ingest for a {what}. Nobody is
watching. Do not ask questions or wait for input; anything that needs their word goes to
`content/_questions_library.md` as a question with an empty `A:` slot, and the run carries on. A
high-leverage question (it would shift a position, a value ranking, a live decision or the self-model)
also gets a Learning task, `Q-### <short topic> model check` — on the Learning list while it holds fewer than
five open tasks, otherwise under Queued sessions in `content/tasks/projects/learning_queue.md`.
If the chat meaningfully shifts their self-model (a new position on something central, a pattern
named, a value re-ranked), run `/incorporate` on the source instead of a light `/ingest` pass.

Authorship decides what may be written as theirs:
- Their turns are theirs. Only what the user said, or explicitly agreed to ("yes", "I agree", "that's my
  position"), is filed as their view. Keep their hedges ("maybe", "I don't know", "probably") in the
  wording you file, and quote them verbatim where the wording matters.
- Assistant turns are agent-authored. An assistant argument the user did not take up stays an unratified
  `> **Reading**` block or an open question: never a clause explaining their position, never part of
  a wisdom entry. Assistant factual claims are not filed as fact unless the user accepted them; check a
  load-bearing one with a web search first.
- A sentence of theirs that contradicts itself or reads like a dictation slip gets `[UNCERTAIN: …]`,
  not a silent repair. Library-search entries point at material already in the library.
- Never write agent text into an `A:` answer slot.

Coverage: go through the transcript turn by turn and route everything of substance, not just the
headline. For each destination below, either write to it or know why not:
- facts and events → `content/history/`, `content/people/` (then run
  `python3 .claude/tools/generate_people_views.py`), `content/identity/medical.md`, `content/identity/observations.md`;
- their views on topics → `content/positions/position_<topic>.md` per `content/positions/_index.md`
  (claims with their hedges, cruxes, a dated Evolution line, Challenges on record); then read the related
  position files and record any real conflict in `content/positions/tensions_positions.md` as a
  question with a Learning task. Value-level conclusions → `content/identity/stated_values.md`; what their
  conduct in the chat shows → `content/identity/revealed_values.md`;
- character and psychology: how the user reasons, what the user defends or concedes, what the user wants against
  what the user concludes, emotional tone, patterns firing or not → `content/identity/psychology.md`,
  `content/identity/blind_spots.md` (instance logs), `content/conditions/`; interpretation goes in
  unratified Reading blocks;
- expertise shown or corrected → `content/identity/expertise.md`;
- decisions, projects and career consequences → the project, career or decision files;
- principles the user reflexively endorses → `content/wisdom/`; a view the user reached or argued in this chat
  goes to positions, not wisdom;
- tasks: anything actionable the user named → the task list (`content/tasks/todo.md` for Today, Urgent and Learning, `todo_active.md` for Active, Work (optional), Blocked and Writing, `todo_backlog.md` for Backlog); a task the chat completes gets
  archived (and its project's next step created);
- detours: every side topic, question parked for later, or model worth testing that came up (from
  them, or from the assistant and taken up by them) and deserves its own conversation becomes a task
  in the **Learning** section of `todo.md` (see `content/tasks/_index.md` §Learning): `<Topic>
  model check` for a picture to test, otherwise a plain topic title; `Next:` names the chat mode
  that fits as a backticked chat-bot command (`/world_model_test <topic>`, `/teach`, `/cmv`, `/decide`,
  `/therapy`, ...), the question in their words, and this transcript; metadata `source: chat`. Extend an existing task on the same topic instead of duplicating.
  Consider these carefully: they are how one conversation seeds the next.
{mode_rule}{question_rule}{learning_rule}Push every `todo.md` change to Google Tasks this run and update `content/tasks/.sync_state.json`.

Before finishing:
- Re-read the transcript and check each substantive statement of theirs against where it landed:
  filed, deliberately left out (with a reason), or missing (file it now).
- The daily log already holds a reference entry for this chat (marker `<!-- telegram-chat:{sid} -->`
  in `daily_logs/{day}.md`). Update its Routing line with where things went; add no second entry.
- Commit everything with one conventional commit naming the chat, e.g.
  `feat(ingest): <topic> from the chat bot`.
{note}- End with a short plain-text summary for Telegram, relayed to them verbatim: one line per
  destination written, the Learning tasks created, any question queued, and what you left out.
"""

HELP = """Chat with one model; the library comes in only when you ask.

/new — fresh chat (this one is logged, not ingested)
/search <topic> — Search ravensnest: load library context into this chat
/ingest [note] — file this chat into ravensnest, then start fresh
/chats — recent chats logged but not filed; `/ingest <n>` files one
/next — the top of the Learning list; tap one to start it. /block starts a scheduled block early
/model [name] [effort] — show or set the model (fable, opus, sonnet, haiku, gpt-…)
/effort <low|medium|high|xhigh|max>
/status · /context · /retry

Modes load a skill's prompt: {modes}.
A mode can take a question from the library: `/world_model_test Q-001` shows it, loads the record
around it, and checks your answer against it; /ingest then resolves the question.
Any message can start with a model and an effort, and the switch holds for the rest of the chat:
`Opus. High effort. <message>` or `Sonnet low effort …`. A message of only such words just switches
(`Opus extra high`); `New` or `Ingest` on its own does what the command does. The same words work
after modes, /new, /search and /ingest: `/therapy sonnet high effort <first message>`.
Voice notes and audio files are transcribed and answered. Every chat is logged to daily_logs/chats/;
only /ingest files it."""

CALIBRATION = (
    "> **Calibration.** Context: a Telegram chat in the ravensnest chat bot, {mode}, with one model "
    "({models}) and no tools. State was not assessed by the bot; use only explicit statements in the "
    "transcript. Assistant turns are agent-authored and unratified. Library searches are listed by "
    "topic and files; their content is already in the library and is not repeated here.\n\n")


def now():
    return dt.datetime.now().astimezone()


def stamp():
    return now().isoformat(timespec="seconds")


def log(message):
    print(f"{stamp()} {message}", flush=True)


def env_file(path):
    values = {}
    try:
        for line in Path(path).read_text().splitlines():
            match = re.match(r"^\s*(?:export\s+)?([A-Z_][A-Z0-9_]*)\s*=\s*(.*?)\s*$", line)
            if match:
                values[match[1]] = match[2].strip("\"'")
    except OSError:
        pass
    return values


class Config:
    def __init__(self, environ=None):
        env = dict(os.environ if environ is None else environ)
        bridge = env_file(env.get("CHAT_BRIDGE_ENV", str(BRIDGE / ".env")))
        own = env_file(env.get("CHAT_ENV", str(BRIDGE / "chat.env")))
        get = lambda key, default="": env.get(key) or default  # noqa: E731
        self.token = get("CHAT_TELEGRAM_BOT_TOKEN") or own.get("CHAT_TELEGRAM_BOT_TOKEN", "")
        users = get("CHAT_ALLOWED_USERS") or bridge.get("ALLOWED_USERS", "")
        self.allowed = {int(u) for u in re.findall(r"\d+", users)}
        self.assemblyai = get("ASSEMBLYAI_API_KEY") or bridge.get("ASSEMBLYAI_API_KEY", "")
        self.model, self.effort = get("CHAT_DEFAULT_MODEL", "opus"), get("CHAT_DEFAULT_EFFORT", "medium")
        self.search_model, self.search_effort = get("CHAT_SEARCH_MODEL", "opus"), get("CHAT_SEARCH_EFFORT", "medium")
        self.ingest_model, self.ingest_effort = get("CHAT_INGEST_MODEL", "opus"), get("CHAT_INGEST_EFFORT", "high")
        self.checkpoint = int(get("CHAT_CHECKPOINT_MINUTES", "30"))
        self.mcp_config = get("CHAT_MCP_CONFIG", str(BRIDGE / "mcp-servers.json"))
        self.sync_script = get("CHAT_SYNC_SCRIPT", str(BRIDGE / "ravensnest-sync.sh"))
        self.wait_for_bridge = BRIDGE.exists() and not env.get("CHAT_NO_BRIDGE_WAIT")
        self.owner = min(self.allowed) if self.allowed else None  # private chat id == user id
        self.proactive = get("CHAT_PROACTIVE", "on") != "off"
        self.calendar = get("CHAT_CALENDAR", "primary")
        # Calendar blocks open no sessions by default: this chat does not need to read the Google
        # Calendar. CHAT_CALENDAR_BLOCKS=on lets calendar blocks open sessions and tightens the agenda poll.
        self.calendar_blocks = get("CHAT_CALENDAR_BLOCKS", "off") == "on"
        self.agenda_every = int(get("CHAT_AGENDA_MINUTES", "5" if self.calendar_blocks else "15"))
        self.quiet = get("CHAT_QUIET_HOURS", "23:00-08:00")
        self.push_cap = int(get("CHAT_PUSH_MAX_PER_DAY", "4"))
        self.push_gap = int(get("CHAT_PUSH_MIN_GAP_MINUTES", "60"))
        self.reminder_at = get("CHAT_UNFILED_REMINDER", "22:30")


def provider_of(model):
    name = model.lower()
    if name in ("fable", "opus", "sonnet", "haiku") or name.startswith("claude-"):
        return "claude"
    if name.startswith(("gpt-", "codex-")):
        return "codex"
    return None


def codex_models():
    cache = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))) / "models_cache.json"
    try:
        return [m["slug"] for m in json.loads(cache.read_text()).get("models", [])]
    except (OSError, ValueError, KeyError):
        return []


def effort_for(model, effort):
    return None if "haiku" in model.lower() else effort


def peel(text, bare=False, controls=False):
    """Peel leading directive words: a model, an effort phrase and, with controls=True, `new`/`ingest`.

    A bare level (`high`, `extra high`) counts only when bare=True, so "/teach high school chemistry"
    survives. Returns ({"model", "effort", "control"}, rest).
    """
    found = {"model": None, "effort": None, "control": None}
    rest = text.strip()
    while rest:
        words = [w.lower().strip(".,:;!?") for w in rest.split(None, 3)[:3]]
        take, level = 0, None
        if words[:2] in (["extra", "high"], ["very", "high"]):
            level, size = "xhigh", 2
        elif words[0] in EFFORTS:
            level, size = words[0], 1
        if controls and found["control"] is None and words[0] in ("new", "ingest"):
            found["control"], take = words[0], 1
        elif found["model"] is None and provider_of(words[0]):
            found["model"], take = words[0], 1
        elif found["effort"] is None and level and words[size:size + 1] == ["effort"]:
            found["effort"], take = level, size + 1
        elif found["effort"] is None and level and bare:
            found["effort"], take = level, size
        if not take:
            break
        parts = rest.split(None, take)
        rest = parts[take] if len(parts) > take else ""
    return found, rest


def directives(text, bare=False):
    """Model and effort words at the head of a command's arguments: `opus high effort rest`."""
    found, rest = peel(text, bare)
    return found["model"], found["effort"], rest


def message_directives(text):
    """Directives at the head of a plain message or voice note, same as the main bot's leading words.

    Model and effort words always count (`Opus. High effort. <message>`). A message made only of
    directives may also use bare levels and the control words: `Opus extra high`, `New.`, `Ingest`.
    Returns (control, model, effort, rest).
    """
    only, rest = peel(text, bare=True, controls=True)
    if not rest:
        return only["control"], only["model"], only["effort"], ""
    found, rest = peel(text)
    return None, found["model"], found["effort"], rest


def split_frontmatter(text):
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            return dict(re.findall(r"^([\w-]+):\s*(.*?)\s*$", parts[1], re.M)), parts[2].strip()
    return {}, text.strip()


def load_mode(name, root=ROOT):
    spec = MODES[name]
    meta, body = split_frontmatter((root / ".claude/skills" / spec["skill"] / "SKILL.md").read_text())
    if spec.get("prompt"):
        body = (root / spec["prompt"]).read_text().strip()
    clean = lambda v: (v or "").strip("\"'") or None  # noqa: E731
    return {"text": body, "model": spec.get("model") or clean(meta.get("model")),
            "effort": spec.get("effort") or clean(meta.get("effort"))}


def persona(root=ROOT):
    path = root / PERSONA
    return split_frontmatter(path.read_text())[1] if path.exists() else ""


def talk(session):
    return [m for m in session["messages"] if m["role"] in ("user", "assistant")]


def said(session):
    """Their own messages: user turns minus the bot's kickoffs."""
    return [m for m in talk(session) if m["role"] == "user" and m["author"] != "main-agent"]


def first(session):
    return (said(session) or talk(session))[0]


def block_of(event):
    """A calendar event made for a chat session: `ravensnest: learning/<task> <date>` and/or `brutus: /<command>`."""
    desc = event.get("description") or ""
    task = re.search(r"^ravensnest: learning/(.+?) \d{4}-\d{2}-\d{2}\s*$", desc, re.M)
    command = re.search(r"^brutus: (/\S.*?)\s*$", desc, re.M)
    start, end = event.get("start", {}).get("dateTime"), event.get("end", {}).get("dateTime")
    if not (task or command) or not (start and end):
        return None
    when = lambda v: dt.datetime.fromisoformat(v.replace("Z", "+00:00"))  # noqa: E731
    return {"key": f"{event['id']}@{start}", "title": event.get("summary") or "(block)",
            "task": task[1] if task else None, "command": command[1] if command else None,
            "start": when(start).isoformat(), "end": when(end).isoformat()}


def in_quiet(moment, spec):
    begin, _, end = spec.partition("-")
    hm = moment.strftime("%H:%M")
    return (hm >= begin or hm < end) if begin > end else begin <= hm < end


def system_prompt(session, root=ROOT):
    text, who = FRAME, persona(root)
    if who:  # optional: without the file the bot answers with no persona
        text += PERSONA_FRAME.format(persona=who)
    if session.get("mode"):
        text += MODE_FRAME.format(mode=session["mode"], text=session["mode_text"])
    if session.get("question"):
        q = session["question"]
        text += QUESTION_FRAME.format(id=q["id"], heading=q["heading"], text=q["text"],
                                      answer=f"Their answer so far, from the file:\n{q['answer']}\n" if q["answer"] else "")
    return text


def find_question(root, qid):
    """A question from the question queue (front file, then backlog): heading, body, and any answer the user already typed."""
    text = "\n".join((root / f"content/{name}").read_text() for name in ("_questions_library.md", "_questions_backlog.md")
                     if (root / f"content/{name}").exists())
    if not text:
        return None
    match = re.search(rf"^### {re.escape(qid)} (.*?)\n(.*?)(?=^### |^## |\Z)", text, re.M | re.S)
    if not match:
        return None
    body, _, answer = match[2].partition("**A:**")
    answer = answer.strip()
    if re.fullmatch(r"_?\[write here\]_?|", answer):
        answer = ""
    return {"id": qid, "heading": match[1].strip(), "text": body.strip(), "answer": answer}


def turn_payload(session):
    context = [{"topic": c["topic"], "searched_at": c["at"], "text": c["text"]} for c in session["context"]]
    history = [{"role": m["role"], "author": m["author"], "content": m["content"]} for m in talk(session)]
    return json.dumps({"library_context": context, "conversation": history}, ensure_ascii=False)


def slug(text, size=40):
    words = re.findall(r"[a-z0-9]+", text.lower())[:7]
    return "_".join(words)[:size].strip("_") or "chat"


def rel(path, root=ROOT):
    return str(Path(path).relative_to(root))


# --- Telegram -------------------------------------------------------------------------------

class TelegramError(Exception):
    pass


class Telegram:
    def __init__(self, token):
        self.base = f"https://api.telegram.org/bot{token}/"
        self.files = f"https://api.telegram.org/file/bot{token}/"

    def _open(self, req, timeout):
        # Errors carry Telegram's description only; the token is in the URL and must never be logged.
        try:
            with request.urlopen(req, timeout=timeout) as response:
                body = json.load(response)
        except error.HTTPError as exc:
            try:
                body = json.loads(exc.read() or b"{}")
            except ValueError:
                body = {"description": f"HTTP {exc.code}"}
        except (error.URLError, TimeoutError, OSError) as exc:
            raise TelegramError(f"network: {type(exc).__name__}") from None
        if not body.get("ok"):
            raise TelegramError(body.get("description", "Telegram call failed"))
        return body["result"]

    def call(self, method, _timeout=30, **params):
        req = request.Request(self.base + method, data=json.dumps(params).encode(),
                              headers={"Content-Type": "application/json"})
        return self._open(req, _timeout)

    def send(self, chat, text, markup=None, silent=False):
        parts = list(chunks(text))
        for n, chunk in enumerate(parts):
            extra = {"reply_markup": markup} if markup and n == len(parts) - 1 else {}
            if silent:
                extra["disable_notification"] = True
            try:
                self.call("sendMessage", chat_id=chat, text=to_html(chunk), parse_mode="HTML",
                          link_preview_options={"is_disabled": True}, **extra)
            except TelegramError:
                self.call("sendMessage", chat_id=chat, text=chunk, link_preview_options={"is_disabled": True}, **extra)

    def send_document(self, chat, name, data, caption=""):
        boundary = secrets.token_hex(16)
        body = b""
        for key, value in (("chat_id", str(chat)), ("caption", caption[:1000])):
            body += f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode()
        body += (f'--{boundary}\r\nContent-Disposition: form-data; name="document"; filename="{name}"\r\n'
                 "Content-Type: text/markdown\r\n\r\n").encode() + data + f"\r\n--{boundary}--\r\n".encode()
        req = request.Request(self.base + "sendDocument", data=body,
                              headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        return self._open(req, 60)

    def send_media(self, chat, path, kind="voice"):
        """Upload an audio file: kind "voice" (OGG/Opus, shown as a voice note) or "audio" (MP3)."""
        boundary = secrets.token_hex(16)
        path = Path(path)
        mime = "audio/ogg" if kind == "voice" else "audio/mpeg"
        body = f'--{boundary}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{chat}\r\n'.encode()
        body += (f'--{boundary}\r\nContent-Disposition: form-data; name="{kind}"; filename="{path.name}"\r\n'
                 f"Content-Type: {mime}\r\n\r\n").encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
        req = request.Request(self.base + ("sendVoice" if kind == "voice" else "sendAudio"), data=body,
                              headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        return self._open(req, 120)

    def download(self, file_id, folder):
        path = self.call("getFile", file_id=file_id)["file_path"]
        target = Path(folder) / Path(path).name
        try:
            with request.urlopen(self.files + path, timeout=300) as response, target.open("wb") as out:
                shutil.copyfileobj(response, out)
        except (error.URLError, OSError) as exc:
            raise TelegramError(f"download failed: {type(exc).__name__}") from None
        return target


class Typing:
    def __init__(self, tg, chat):
        self.tg, self.chat, self.stop = tg, chat, threading.Event()

    def __enter__(self):
        threading.Thread(target=self.run, daemon=True).start()
        return self

    def run(self):
        while not self.stop.is_set():
            try:
                self.tg.call("sendChatAction", chat_id=self.chat, action="typing")
            except TelegramError:
                pass
            self.stop.wait(4.5)

    def __exit__(self, *exc):
        self.stop.set()


def chunks(text, size=TG_CHUNK):
    text = text.strip() or "(empty reply)"
    while len(text) > size:
        cut = text.rfind("\n\n", 0, size)
        if cut < size // 2:
            cut = text.rfind("\n", 0, size)
        if cut < size // 2:
            cut = text.rfind(" ", 0, size)
        if cut <= 0:
            cut = size
        yield text[:cut].rstrip()
        text = text[cut:].lstrip()
    if text:
        yield text


def inline_html(text):
    pieces = re.split(r"(`[^`\n]+`)", text)
    for i, piece in enumerate(pieces):
        if i % 2:
            pieces[i] = "<code>" + html.escape(piece[1:-1], quote=False) + "</code>"
            continue
        piece = html.escape(piece, quote=False)
        piece = re.sub(r"^#{1,6}\s+(.+)$", r"<b>\1</b>", piece, flags=re.M)
        piece = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", piece)
        piece = re.sub(r"(?<![\w*])\*(?![\s*])(.+?)(?<![\s*])\*(?![\w*])", r"<i>\1</i>", piece)
        piece = re.sub(r"(?<!\w)_(?![\s_])(.+?)(?<![\s_])_(?!\w)", r"<i>\1</i>", piece)
        piece = re.sub(r"\[([^\]\n]+)\]\((https?://[^)\s\"]+)\)", r'<a href="\2">\1</a>', piece)
        pieces[i] = piece
    return "".join(pieces)


def to_html(text):
    """Markdown the models write -> Telegram HTML. A parse failure falls back to plain text in send()."""
    out, pos = [], 0
    for match in re.finditer(r"```[^\n]*\n?(.*?)```", text, re.S):
        out.append(inline_html(text[pos:match.start()]))
        out.append("<pre>" + html.escape(match[1].strip("\n"), quote=False) + "</pre>")
        pos = match.end()
    out.append(inline_html(text[pos:]))
    return "".join(out)


def audio_document(doc):
    if doc and ((doc.get("mime_type") or "").startswith("audio/")
                or (doc.get("file_name") or "").lower().endswith(AUDIO_EXT)):
        return doc
    return None


# --- Library passes -------------------------------------------------------------------------

def transcribe(root, path, speakers, key):
    """Audio -> text through the repo's transcribe.py (AssemblyAI). The caller deletes the audio."""
    out = path.parent / "out"
    cmd = [sys.executable, str(root / ".claude/tools/transcribe.py"), str(path), "--output-dir", str(out)]
    if not speakers:
        cmd.append("--no-speakers")
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800, cwd=path.parent,
                          env={**os.environ, "ASSEMBLYAI_API_KEY": key})
    result = out / f"transcript_{path.stem}.md"
    if proc.returncode or not result.exists():
        detail = " ".join((proc.stderr or proc.stdout or "no detail").split())[-400:]
        raise ValueError(f"Transcription failed: {detail}")
    text = re.sub(r"^# Transcript\s*", "", result.read_text()).strip()
    if not text:
        raise ValueError("The transcript came back empty.")
    return text


def search_library(root, cfg, topic, session, model=None, effort=None):
    recent = "\n\n".join(f"{m['author']}: {m['content'][:1500]}" for m in talk(session)[-8:]) or "(none yet)"
    mode = session.get("mode")
    hint = (f"The chat is in /{mode} mode, and `.claude/skills/{MODES[mode]['skill']}/SKILL.md` names the "
            "files that mode normally reads: start there. ") if mode else ""
    prompt = SEARCH_PROMPT.format(topic=topic or "(none given: infer it from the recent conversation)",
                                  recent=recent, hint=hint, budget=f"{SEARCH_BUDGET:,}")
    model = model or cfg.search_model
    cmd = ["claude", "-p", "--safe-mode", "--tools", "Read,Grep,Glob", "--allowedTools", "Read,Grep,Glob",
           "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}', "--no-session-persistence",
           "--output-format", "json", "--max-turns", "80", "--model", model]
    if effort_for(model, effort or cfg.search_effort):
        cmd += ["--effort", effort or cfg.search_effort]
    try:
        proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=root,
                              env=lc.subscription_env("claude"), timeout=SEARCH_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise ValueError("The library search timed out. Try a narrower topic.") from None
    try:
        data = json.loads(proc.stdout or "{}")
    except ValueError:
        data = {}
    if proc.returncode or data.get("is_error") or not data.get("result"):
        reason = " ".join(str(data.get("result") or data.get("subtype") or proc.stderr or "no detail").split())[:400]
        raise ValueError(f"The library search failed ({reason}). Try again, or narrow the topic.")
    dump = data["result"].strip()
    heading = dump.find("\n#")
    if not dump.startswith("#") and 0 <= heading < 400:
        dump = dump[heading + 1:]  # drop a "Writing the dump now." preamble
    cap =int(SEARCH_BUDGET * 1.5)
    if len(dump) > cap:
        dump = dump[:cap] + "\n\n[dump cut by the bot at its size cap]"
    files = sorted({p for p in re.findall(r"[\w./-]+\.md", dump) if (root / p).is_file()})
    return dump, files


def wait_for_bridge(limit=900):
    # Same guard as the 03:00 run: a main-bot run is editing this worktree.
    deadline = time.monotonic() + limit
    while time.monotonic() < deadline:
        if subprocess.run(["pgrep", "-f", "--", "--output-format stream-json"], capture_output=True).returncode:
            return
        time.sleep(20)


# --- Sessions -------------------------------------------------------------------------------

class Store:
    def __init__(self, root):
        self.root = root
        self.dir = root / ".local_conversations" / "telegram"
        self.dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.state_path = self.dir / "state_telegram_chat.json"
        self.lock = threading.RLock()
        try:
            self.state = json.loads(self.state_path.read_text())
        except (OSError, ValueError):
            self.state = {"active": {}, "offset": 0}

    def save_state(self):
        with self.lock:
            lc.atomic_write(self.state_path, json.dumps(self.state, indent=2) + "\n")

    def load(self, sid):
        return json.loads((self.dir / f"{sid}.json").read_text())

    def save(self, session):
        session["updated"] = stamp()
        lc.atomic_write(self.dir / f"{session['id']}.json", json.dumps(session, ensure_ascii=False, indent=2) + "\n")

    def active(self, chat):
        sid = self.state["active"].get(str(chat))
        return self.load(sid) if sid else None

    def new(self, chat, cfg):
        session = {"id": now().strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2), "chat": chat,
                   "created": stamp(), "mode": None, "mode_text": "", "provider": provider_of(cfg.model),
                   "model": cfg.model, "effort": cfg.effort, "pinned": False, "context": [],
                   "messages": [], "awaiting_reply": False, "status": "active"}
        self.save(session)
        with self.lock:
            self.state["active"][str(chat)] = session["id"]
            self.save_state()
        return session

    def close(self, chat):
        with self.lock:
            self.state["active"].pop(str(chat), None)
            self.save_state()


# --- Bot ------------------------------------------------------------------------------------

class Bot:
    def __init__(self, cfg, root=ROOT, tg=None):
        self.cfg, self.root = cfg, root
        self.tg = tg or Telegram(cfg.token)
        self.store = Store(root)
        self.jobs = queue.Queue()
        self.buffers = {}
        self.ingest_lock = threading.Lock()
        self.ingesting = set()
        self.checkpoint_queued = set()
        self.last_sweep = 0.0
        self.last_agenda = 0.0
        self.agenda_path = self.store.dir / "agenda_telegram_chat.json"
        try:
            self.agenda = json.loads(self.agenda_path.read_text())
        except (OSError, ValueError):
            self.agenda = {}
        self._google = (None, 0.0)

    # Polling thread: receive, authorise, coalesce, queue. All chat work runs on one worker.

    def run(self):
        self.register_commands()
        self.recover()
        threading.Thread(target=self.worker, daemon=True).start()
        log("ravensnest chat bot polling")
        while True:
            try:
                self.poll()
            except TelegramError as exc:
                log(f"poll error: {exc}")
                time.sleep(5)

    def poll(self):
        wait = 25
        if self.buffers:
            wait = int(max(0, min(min(b["deadline"] for b in self.buffers.values()) - time.monotonic(), 25)))
        updates = self.tg.call("getUpdates", _timeout=wait + 15, offset=self.store.state.get("offset", 0),
                               timeout=wait, allowed_updates=["message", "callback_query"])
        for update in updates:
            with self.store.lock:
                self.store.state["offset"] = update["update_id"] + 1
            if update.get("callback_query"):
                self.handle_button(update["callback_query"])
            else:
                self.handle(update.get("message") or {})
        if updates:
            self.store.save_state()
        self.flush()
        self.sweep()

    def handle(self, msg):
        user, chat = (msg.get("from") or {}).get("id"), (msg.get("chat") or {}).get("id")
        if user not in self.cfg.allowed or chat is None:
            if user:
                log(f"ignored a message from unauthorised user {user}")
            return
        text = msg.get("text")
        media = msg.get("voice") or msg.get("audio") or audio_document(msg.get("document"))
        if text and text.startswith("/"):
            self.flush(chat)
            match = re.match(r"/(\w+)(?:@\w+)?\s*(.*)", text, re.S)
            name, args = (match[1].lower(), match[2].strip()) if match else ("help", "")
            if name in ("status", "help") or (name == "start" and not args):
                self.tg.send(chat, self.status(chat) if name == "status" else self.help())
            else:
                self.jobs.put(("command", chat, name, args))
        elif text:
            self.buffer(chat, text)
        elif media:
            self.flush(chat)
            self.jobs.put(("audio", chat, media, "voice" if msg.get("voice") else "audio", msg.get("caption") or ""))
        else:
            self.tg.send(chat, "Text, voice notes, or audio files only.")

    def handle_button(self, query):
        user, chat = (query.get("from") or {}).get("id"), ((query.get("message") or {}).get("chat") or {}).get("id")
        try:
            self.tg.call("answerCallbackQuery", callback_query_id=query["id"])
        except TelegramError:
            pass
        if user in self.cfg.allowed and chat is not None and str(query.get("data", "")).startswith("l-"):
            self.jobs.put(("command", chat, "start", query["data"]))

    def buffer(self, chat, text):
        # Telegram splits anything over 4096 characters; rejoin the fragments like the main bridge does.
        buf = self.buffers.setdefault(chat, {"parts": []})
        buf["parts"].append(text)
        window = 12 if len(text) >= 3500 else (5 if len(buf["parts"]) > 1 else 0)
        buf["deadline"] = time.monotonic() + window
        if not window:
            self.flush(chat)

    def flush(self, chat=None):
        for key in list(self.buffers):
            if key == chat or (chat is None and self.buffers[key]["deadline"] <= time.monotonic()):
                self.jobs.put(("text", key, "\n".join(self.buffers.pop(key)["parts"])))

    def sweep(self):
        if time.monotonic() - self.last_sweep < 60:
            return
        self.last_sweep = time.monotonic()
        with self.store.lock:
            active = list(self.store.state["active"].items())
        for chat, sid in active:
            try:
                session = self.store.load(sid)
            except (OSError, ValueError):
                continue
            if self.needs_checkpoint(session) and chat not in self.checkpoint_queued:
                self.checkpoint_queued.add(chat)
                self.jobs.put(("checkpoint", int(chat)))
        if self.cfg.proactive and self.cfg.owner and time.monotonic() - self.last_agenda >= self.cfg.agenda_every * 60:
            self.last_agenda = time.monotonic()
            self.jobs.put(("agenda",))

    def needs_checkpoint(self, session):
        messages = talk(session) if said(session) else []
        if not messages or session.get("logged_count", 0) >= len(session["messages"]):
            return False
        idle = now() - dt.datetime.fromisoformat(messages[-1]["at"])
        return idle >= dt.timedelta(minutes=self.cfg.checkpoint)

    def worker(self):
        while True:
            job = self.jobs.get()
            try:
                getattr(self, "job_" + job[0])(*job[1:])
            except Exception as exc:  # noqa: BLE001 - one bad job must not kill the bot
                log(traceback.format_exc())
                self.safe_send(job[1], f"Something broke: {type(exc).__name__}: {exc}")

    def safe_send(self, chat, text):
        try:
            self.tg.send(chat, text)
        except TelegramError as exc:
            log(f"send failed: {exc}")

    # Jobs

    def job_text(self, chat, text, via=None):
        control, model, effort, text = message_directives(text)
        shorthand = " ".join(filter(None, [model, f"{effort} effort" if effort else ""]))
        if control == "new":
            return self.cmd_new(chat, shorthand)
        if control == "ingest":
            return self.cmd_ingest(chat, shorthand)
        session = self.store.active(chat) or self.store.new(chat, self.cfg)
        if model or effort:  # sticky for the rest of this chat, like /model
            self.set_model(session, model or session["model"], effort or session.get("effort"), pin=True)
            self.store.save(session)
            if not text:
                return self.tg.send(chat, f"Model: {self.label(session)}.{self.codex_warning(session)}")
        entry = {"role": "user", "author": "user", "content": text, "at": stamp()}
        if via:
            entry.update(author=f"user ({via}, transcribed)", via=via)
        session["messages"].append(entry)
        session["awaiting_reply"] = True
        self.store.save(session)
        self.answer(chat, session)

    def job_audio(self, chat, media, kind, caption):
        if not self.cfg.assemblyai:
            return self.tg.send(chat, "No ASSEMBLYAI_API_KEY in this bot's environment or the bridge's .env.")
        if (media.get("file_size") or 0) > TG_DOWNLOAD_CAP:
            return self.tg.send(chat, "Telegram lets bots download files up to 20 MB only. Send a shorter file "
                                      "or drop it into the repo at the desk.")
        with Typing(self.tg, chat), tempfile.TemporaryDirectory(prefix="telegram-chat-audio-") as folder:
            # The audio lives only in this temporary folder: disposable once transcribed.
            path = self.tg.download(media["file_id"], folder)
            text = transcribe(self.root, path, speakers=kind != "voice", key=self.cfg.assemblyai)
        self.tg.send(chat, "🎙 " + text)
        self.job_text(chat, (caption + "\n\n" + text) if caption else text, via="voice note" if kind == "voice" else "audio file")

    def job_checkpoint(self, chat):
        self.checkpoint_queued.discard(str(chat))
        session = self.store.active(chat)
        if session and self.needs_checkpoint(session):
            self.export(session)
            self.store.save(session)
            self.sync()

    def job_command(self, chat, name, args):
        handler = (lambda c, a: self.cmd_mode(c, name, a)) if name in MODES else getattr(self, "cmd_" + name, None)
        if handler is None:
            return self.tg.send(chat, f"Unknown command /{name}.\n\n" + self.help())
        try:
            handler(chat, args)
        except ValueError as exc:  # a bad model name or effort: say so, nothing broke
            self.tg.send(chat, str(exc))

    # Commands

    def cmd_new(self, chat, args):
        model, effort, rest = directives(args)
        old = self.store.active(chat)
        note = self.end(chat, old) if old else ""
        session = self.store.new(chat, self.cfg)
        if model or effort:
            self.set_model(session, model or session["model"], effort or session["effort"], pin=True)
            self.store.save(session)
        self.tg.send(chat, f"{note}New chat · {self.label(session)}.")
        if rest:
            self.job_text(chat, rest)

    def cmd_mode(self, chat, name, args, learning=None, block=None):
        model, effort, rest = directives(args)
        mode = load_mode(name, self.root)
        session, note = self.store.active(chat), ""
        if session and not talk(session):
            if session["context"]:
                note = f"Kept {len(session['context'])} library search(es). "
        else:
            note = self.end(chat, session) if session else ""
            session = self.store.new(chat, self.cfg)
        session.update(mode=name, mode_text=mode["text"])
        # Leading words beat a model set by /model on this empty chat, which beats the skill's frontmatter.
        pinned = session.get("pinned")
        self.set_model(session, model or (session["model"] if pinned else mode["model"] or self.cfg.model),
                       effort or (session["effort"] if pinned else mode["effort"] or self.cfg.effort),
                       pin=bool(model or effort or pinned))
        question = re.match(r"q-?(\d+)\b[.:]?\s*(.*)", rest, re.S | re.I)
        if question:
            found = find_question(self.root, f"Q-{int(question[1]):03d}")
            if not found:
                self.store.save(session)
                return self.tg.send(chat, f"No Q-{int(question[1]):03d} in the questions library.")
            session["question"], rest = found, question[2].strip()
        if learning:
            session["learning_task"] = learning["title"]
        if block:
            session["block"] = block["key"]
            note = f"⏰ Your block “{block['title']}” starts now.\n{note}"
        self.store.save(session)
        if session.get("question"):
            return self.start_question(chat, session, name, note, rest)
        if learning:  # a topic from the Learning list: the model opens the session
            self.tg.send(chat, f"{note}/{name} · {self.label(session)}\n\n{learning['title']}")
            return self.kickoff(chat, session, f"Session from their Learning list: {learning['title']}. "
                                               f"What the task says: {learning.get('notes', '')} {learning.get('next', '')}".strip())
        prompt = "" if rest else " Go ahead." if name != "world_model_test" else " What topic, and why now?"
        self.tg.send(chat, f"{note}/{name} · {self.label(session)}.{prompt}")
        if rest:
            self.job_text(chat, rest)

    def start_question(self, chat, session, name, note, rest):
        """A question session: show the question, load the record around it, then take their answer."""
        q = session["question"]
        answer = f"\n\nYour answer so far, from the file:\n{q['answer']}" if q["answer"] else ""
        title = q["heading"].split(" — ", 1)[-1].split(" -> ")[0]  # drop the status and the target files
        self.tg.send(chat, f"{note}/{name} · {self.label(session)}\n\n**{q['id']}** — {title}\n\n{q['text']}{answer}\n\n"
                           "Pulling what the library says around it, so the answer can be checked against the record…")
        loaded = self.load_context(chat, session, f"{q['heading']}\n{q['text']}", f"{q['id']} (question session)")
        if rest:
            return self.job_text(chat, rest)
        self.tg.send(chat, "Answer it in your own words when ready, as long as you need." if loaded else
                           "Go ahead anyway; I'll check the answer for consistency with itself.")

    def kickoff(self, chat, session, text):
        session["messages"].append({"role": "user", "author": "main-agent", "at": stamp(),
                                    "content": text + "\nOpen the session now, as your mode says, in a few lines."})
        session["awaiting_reply"] = True
        self.store.save(session)
        self.answer(chat, session)

    def start_learning(self, chat, task, block=None):
        """Start a Learning-list task as a chat session: its mode, and its question if it names one."""
        name, _, args = task["session"].lstrip("/").partition(" ")
        if name not in MODES:
            return self.tg.send(chat, f"{task['title']}\n\n{task.get('next', '')}")
        question = re.match(r"q-?\d+\b", args, re.I)
        self.cmd_mode(chat, name, args if question else "", learning=task, block=block)

    def cmd_next(self, chat, args):
        ranked = ln.rank(self.root)
        if args.strip().isdigit():
            index = int(args) - 1
            if not 0 <= index < len(ranked):
                return self.tg.send(chat, "No such item. /next shows the list.")
            return self.start_learning(chat, ranked[index])
        if not ranked:
            return self.tg.send(chat, "The Learning list is empty.")
        top = ranked[:3]
        lines = [f"{n}. {t['title']} — {t['reason']}" for n, t in enumerate(top, 1)]
        buttons = [[{"text": f"{n}. {t['title'][:48]}", "callback_data": f"l-{t['id']}"}] for n, t in enumerate(top, 1)]
        self.tg.send(chat, "Next up from the Learning list:\n" + "\n".join(lines) + "\n\nTap one to start it.",
                     markup={"inline_keyboard": buttons})

    def cmd_start(self, chat, args):
        """Deep links (t.me/<bot>?start=l-<id>) and buttons: start that Learning task."""
        task = ln.find(self.root, args[2:]) if args.startswith("l-") else None
        if not task:
            return self.tg.send(chat, "That item is no longer on the Learning list. /next shows what is.")
        self.start_learning(chat, task)

    def cmd_block(self, chat, args):
        pending = [b for b in self.agenda.get("blocks", {}).values() if b.get("status") == "pending"]
        if not pending:
            return self.tg.send(chat, "No block waiting.")
        self.start_block(chat, pending[0]["block"])
        self.save_agenda()

    # Proactive side: calendar blocks, one follow-up, one evening reminder

    def job_agenda(self):
        chat, today = self.cfg.owner, str(now().date())
        if self.agenda.get("day") != today:
            self.agenda = {"day": today, "sent": 0, "last": "", "blocks": {}, "reminded": False}
        events = []
        if self.cfg.calendar_blocks:
            try:
                events = self.calendar_today()
            except Exception as exc:  # noqa: BLE001 - a calendar outage must not stop the chat
                log(f"agenda: calendar read failed: {type(exc).__name__}: {exc}")
        for event in events:
            block = block_of(event)
            if block:
                self.handle_block(chat, block)
        self.remind_unfiled(chat)
        self.save_agenda()

    def save_agenda(self):
        lc.atomic_write(self.agenda_path, json.dumps(self.agenda, ensure_ascii=False, indent=2) + "\n")

    def calendar_today(self):
        import google_workspace as gw  # lazy: needs requests and the workspace-mcp credential
        client, made = self._google
        if client is None or time.monotonic() - made > 1800:
            client = gw.Google()
            self._google = (client, time.monotonic())
        start = dt.datetime.combine(now().date(), dt.time(), now().tzinfo)
        return client.get(f"{gw.CALENDAR}/{self.cfg.calendar}/events", timeMin=start.isoformat(),
                          timeMax=(start + dt.timedelta(days=1)).isoformat(), singleEvents="true",
                          orderBy="startTime", maxResults=100, timeZone=gw.TZ_NAME)

    def busy(self, chat):
        session = self.store.active(chat)
        recent = talk(session) if session else []
        return bool(recent) and now() - dt.datetime.fromisoformat(recent[-1]["at"]) < dt.timedelta(minutes=10)

    def handle_block(self, chat, block):
        record, moment = self.agenda["blocks"].get(block["key"]), now()
        start, end = dt.datetime.fromisoformat(block["start"]), dt.datetime.fromisoformat(block["end"])
        if (record is None or record["status"] == "pending") and start <= moment < end:
            if self.busy(chat):
                if record is None:
                    self.agenda["blocks"][block["key"]] = {"status": "pending", "block": block}
                    self.tg.send(chat, f"⏰ Your block “{block['title']}” is on. I'll open it once this chat has "
                                       "been quiet for ten minutes, or send /block to start now.")
                return
            self.start_block(chat, block)
        elif record and record["status"] == "started" and not record.get("checked") \
                and moment >= end + dt.timedelta(minutes=30):
            record["checked"] = True
            try:
                used = bool(said(self.store.load(record["session"]))) if record.get("session") else False
            except (OSError, ValueError):
                used = False
            if not used:
                self.push(chat, f"The block for “{block['title']}” came and went without a conversation. Did something "
                                "get in the way? Tell me when would work instead, or /next for something else.")

    def start_block(self, chat, block):
        task = ln.find(self.root, block["task"]) if block.get("task") else None
        if block.get("command"):
            task = {**(task or {"title": block["title"], "next": "", "notes": ""}), "session": block["command"]}
        if task is None:
            task = {"title": block["title"], "next": "", "notes": "", "session": f"/world_model_test {block['title']}"}
        self.agenda["blocks"][block["key"]] = {"status": "started", "block": block}
        self.start_learning(chat, task, block)
        session = self.store.active(chat)
        self.agenda["blocks"][block["key"]]["session"] = session["id"] if session else None

    def remind_unfiled(self, chat):
        if self.agenda.get("reminded") or now().strftime("%H:%M") < self.cfg.reminder_at:
            return
        self.agenda["reminded"] = True
        today = str(now().date())
        closed = self.closed_chats(chat)
        lines = [f"{n}. /{s.get('mode') or 'plain'} · “{' '.join(first(s)['content'].split()[:8])}” → `/ingest {n}`"
                 for n, s in enumerate(closed, 1) if first(s)["at"][:10] == today and len(said(s)) >= 2]
        active = self.store.active(chat)
        if active and len(said(active)) >= 2:
            lines.append("The open chat → `/ingest`")
        if lines:
            self.push(chat, "Chats from today that aren't filed:\n" + "\n".join(lines)
                      + "\n\nLeft alone, they stay logged in daily_logs/chats/.")

    def push(self, chat, text):
        """An unscheduled message: quiet hours, the daily cap and the minimum gap apply."""
        moment, last = now(), self.agenda.get("last")
        if in_quiet(moment, self.cfg.quiet) or self.agenda.get("sent", 0) >= self.cfg.push_cap or \
                (last and moment - dt.datetime.fromisoformat(last) < dt.timedelta(minutes=self.cfg.push_gap)):
            log(f"proactive message held back: {text[:60]!r}")
            return False
        self.tg.send(chat, text)
        self.agenda["sent"] = self.agenda.get("sent", 0) + 1
        self.agenda["last"] = stamp()
        return True

    def cmd_model(self, chat, args):
        session = self.store.active(chat) or self.store.new(chat, self.cfg)
        model, effort, rest = directives(args, bare=True)
        if rest or not (model or effort):
            head = f"Unknown model: {rest}\n\n" if rest else ""
            return self.tg.send(chat, f"{head}Now: {self.label(session)}.\nClaude: fable, opus, sonnet, haiku, "
                                      f"or a claude-… ID. ChatGPT: {', '.join(codex_models()[:6]) or 'gpt-… IDs'} "
                                      "(needs a codex login on the box).\nSet with `/model sonnet low`.")
        self.set_model(session, model or session["model"], effort or session["effort"], pin=True)
        self.store.save(session)
        self.tg.send(chat, f"Model: {self.label(session)}.{self.codex_warning(session)}")

    def codex_warning(self, session):
        if session["provider"] == "codex" and not lc.probe("codex")["available"]:
            return "\nCodex has no ChatGPT login on this machine yet; replies will fail until `codex login --device-auth`."
        return ""

    def cmd_effort(self, chat, args):
        _, effort, rest = directives(args, bare=True)
        if not effort or rest:
            return self.tg.send(chat, "Effort is one of: " + ", ".join(EFFORTS) + ".")
        self.cmd_model(chat, effort)

    def cmd_retry(self, chat, args):
        session = self.store.active(chat)
        if not session or not session["awaiting_reply"]:
            return self.tg.send(chat, "Nothing to retry.")
        self.answer(chat, session)

    def cmd_search(self, chat, args):
        model, effort, topic = directives(args)
        session = self.store.active(chat) or self.store.new(chat, self.cfg)
        if not topic and not talk(session):
            return self.tg.send(chat, "What should I look for? `/search <topic>`")
        self.tg.send(chat, f"Searching ravensnest for {'“' + topic + '”' if topic else 'this conversation'}…")
        self.load_context(chat, session, topic, topic or "(this conversation)", model, effort)

    def load_context(self, chat, session, topic, label, model=None, effort=None):
        """Run a library search and add its dump to the chat's context. Returns False if it failed."""
        with Typing(self.tg, chat):
            try:
                dump, files = search_library(self.root, self.cfg, topic, session, model, effort)
            except ValueError as exc:
                self.tg.send(chat, str(exc))
                return False
        session = self.store.load(session["id"])
        session["context"].append({"topic": label, "at": stamp(), "text": dump, "files": files})
        session["messages"].append({"role": "event", "author": "library-search", "at": stamp(),
                                    "content": f"/search “{label}”: {len(files)} files, {len(dump):,} characters. "
                                               f"Files: {', '.join(files) or 'none named'}"})
        self.store.save(session)
        names = ", ".join(Path(f).stem for f in files[:12]) + (" …" if len(files) > 12 else "")
        self.tg.send(chat, f"Loaded {len(dump):,} characters from {len(files)} files{': ' + names if names else ''}. "
                           "/context shows the dump.")
        return True

    def cmd_context(self, chat, args):
        session = self.store.active(chat)
        if not session or not session["context"]:
            return self.tg.send(chat, "No library context in this chat. `/search <topic>` loads some.")
        text = "\n\n---\n\n".join(f"# /search “{c['topic']}” ({c['at']})\n\n{c['text']}" for c in session["context"])
        self.tg.send_document(chat, f"context_{session['id']}.md", text.encode(),
                              caption=f"{len(session['context'])} search(es), {len(text):,} characters")

    def cmd_ingest(self, chat, args):
        model, effort, note = directives(args)
        pick = re.match(r"(last|\d+)\b\s*(.*)", note, re.S | re.I)
        if pick:  # a closed chat from /chats; the open one is left alone
            closed = self.closed_chats(chat)
            index = 0 if pick[1].lower() == "last" else int(pick[1]) - 1
            if not 0 <= index < len(closed):
                return self.tg.send(chat, "No such chat. /chats lists the ones logged but not filed.")
            session, note, closing = closed[index], pick[2].strip(), False
        else:
            session, closing = self.store.active(chat), True
            if not session or not said(session):
                return self.tg.send(chat, "Nothing open to ingest. /chats lists recent chats that were logged "
                                          "but not filed; `/ingest 1` files the latest.")
        source = self.export(session, ingest=True)
        session.update(status="ingesting", ingest={"requested": stamp(), "note": note})
        self.store.save(session)
        if closing:
            self.store.close(chat)
        self.sync()
        after = "your next message starts a fresh chat." if closing else "the open chat carries on."
        self.tg.send(chat, f"Sent to ingestion: `{source}`. It files in the background and reports back here; {after}")
        threading.Thread(target=self.ingest, args=(chat, session["id"], model or self.cfg.ingest_model,
                                                   effort or self.cfg.ingest_effort), daemon=True).start()

    def cmd_chats(self, chat, args):
        closed = self.closed_chats(chat)
        if not closed:
            return self.tg.send(chat, "No logged chats waiting to be filed.")
        lines = []
        for n, s in enumerate(closed, 1):
            first_msg = first(s)
            words = " ".join(first_msg["content"].split()[:8])
            state = "" if s["status"] == "ended" else f" · {s['status'].replace('_', ' ')}"
            lines.append(f"{n}. {first_msg['at'][5:10]} {first_msg['at'][11:16]} · /{s.get('mode') or 'plain'} · "
                         f"“{words}” · {len(talk(s))} messages{state}")
        self.tg.send(chat, "Logged, not filed:\n" + "\n".join(lines) + "\n\n`/ingest <n>` files one.")

    def closed_chats(self, chat, limit=8):
        """Chats that ended without being filed, newest first."""
        found = []
        for path in self.store.dir.glob("*-*.json"):
            try:
                session = json.loads(path.read_text())
            except (OSError, ValueError):
                continue
            if (session.get("chat") == chat and said(session)
                    and session.get("status") in ("ended", "ingest_failed", "ingest_interrupted")):
                found.append(session)
        return sorted(found, key=lambda s: first(s)["at"], reverse=True)[:limit]

    # Mechanics

    def label(self, session):
        effort = effort_for(session["model"], session.get("effort"))
        return f"{session['provider']} {session['model']}" + (f" · {effort} effort" if effort else "")

    def set_model(self, session, model, effort, pin=False):
        provider = provider_of(model)
        if not provider:
            raise ValueError(f"Unknown model {model!r}: use fable, opus, sonnet, haiku, claude-… or gpt-….")
        if effort and effort not in EFFORTS:
            raise ValueError("Effort is one of: " + ", ".join(EFFORTS) + ".")
        session.update(provider=provider, model=model, effort=effort, pinned=pin)

    def answer(self, chat, session):
        system, prompt = system_prompt(session, self.root), turn_payload(session)
        if len(system) + len(prompt) > LIMIT:
            return self.tg.send(chat, f"This chat is too long for one turn ({len(system) + len(prompt):,} characters). "
                                      "/ingest or /new starts fresh; library searches take the most room.")
        model, effort = session["model"], effort_for(session["model"], session.get("effort"))
        with Typing(self.tg, chat):
            try:
                try:
                    reply = lc.call_cli(session["provider"], model, effort, system, prompt, timeout=REPLY_TIMEOUT)
                except ValueError as first:
                    if not any(k in str(first) for k in ("failed (exit", "timed out")):
                        raise
                    self.note_error(session, f"auto-retry after: {first}")
                    time.sleep(3)
                    reply = lc.call_cli(session["provider"], model, effort, system, prompt, timeout=REPLY_TIMEOUT)
            except ValueError as exc:
                self.note_error(session, str(exc))
                return self.tg.send(chat, f"{exc}\n\n/retry to try again, or keep typing.")
        session = self.store.load(session["id"])
        session["messages"].append({"role": "assistant", "author": "chat-model", "content": reply, "at": stamp(),
                                    "model": f"{session['provider']} {model}"})
        session["awaiting_reply"] = False
        self.store.save(session)
        self.tg.send(chat, reply)

    def note_error(self, session, message):
        session = self.store.load(session["id"])
        session.setdefault("errors", []).append({"at": stamp(), "message": message})
        self.store.save(session)
        log(f"session {session['id']}: {message}")

    def end(self, chat, session):
        """Close a chat: log it if anything was said. Returns a note for the reply."""
        self.store.close(chat)
        session["status"] = "ended"
        path = self.export(session) if said(session) else None
        self.store.save(session)
        if not path:
            return ""
        self.sync()
        return f"Logged the last chat to `{path}`.\n"

    def export(self, session, ingest=False):
        """Write the transcript: daily_logs/chats/ while logged only, content/zources/ once sent to /ingest."""
        opening = first(session)
        name = session.get("filename") or (f"{session['created'][:10]}_chat_{session.get('mode') or 'plain'}_"
                                           f"{slug(opening['content'])}_{session['id'][-4:]}.md")
        logged = self.root / "daily_logs" / "chats" / name
        target = self.root / "content" / "zources" / name if ingest else logged
        lc.atomic_write(target, self.transcript(session, "sent to /ingest" if ingest else "logged only"))
        if ingest and logged.exists():
            logged.unlink()
        session.update(filename=name, logged_count=len(session["messages"]), logged_at=stamp())
        session["source" if ingest else "log_path"] = rel(target, self.root)
        self.daily_log_ref(session, target, ingest)
        return rel(target, self.root)

    def transcript(self, session, status):
        opening = first(session)
        mode = f"/{session['mode']}" if session.get("mode") else "plain chat"
        models = sorted({m.get("model", "") for m in session["messages"] if m["role"] == "assistant"} - {""})
        models = models or [f"{session['provider']} {session['model']}"]
        fields = {"title": f"Chat · {mode} · {' '.join(opening['content'].split()[:8])}", "created": session["created"][:10],
                  "last_updated": str(now().date()), "date": session["created"][:10], "type": "telegram_chat",
                  "session_id": session["id"], "mode": session.get("mode") or "plain", "models": models,
                  "status": status, "tags": ["telegram-chat"] + ([session["mode"]] if session.get("mode") else [])}
        body = "---\n" + "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in fields.items()) + "\n---\n\n"
        body += CALIBRATION.format(mode=mode, models=", ".join(models))
        if session.get("question"):
            q = session["question"]
            body += f"Question answered in this chat: **{q['id']}** — {q['heading']}\n\n{q['text']}\n\n"
        body += "## Transcript\n"
        for m in session["messages"]:
            if m["role"] == "event":
                body += f"\n### Library search — {m['at']}\n\n{m['content']}\n"
            elif m["author"] == "main-agent":
                body += f"\n### Kickoff (bot, not their words) — {m['at']}\n\n{m['content']}\n"
            elif m["role"] == "user":
                body += f"\n### User{' (' + m['via'] + ', transcribed)' if m.get('via') else ''} — {m['at']}\n\n{m['content']}\n"
            else:
                body += f"\n### Assistant ({m.get('model', session['model'])}) — {m['at']}\n\n{m['content']}\n"
        if session["awaiting_reply"]:
            body += "\n[The chat ended with an unanswered message.]\n"
        return body

    def daily_log_ref(self, session, target, ingest):
        opening = first(session)
        started = dt.datetime.fromisoformat(opening["at"])
        path = self.root / "daily_logs" / f"{started.date()}.md"
        marker = f"<!-- telegram-chat:{session['id']} -->"
        routing = (f"Routing: sent to /ingest {now():%Y-%m-%d %H:%M}; transcript moves to `content/zources/processed/` when filed"
                   if ingest else "Routing: logged only. Not sent to /ingest, so nothing in it is for promotion.")
        block = f"{marker}\n\nTags: telegram-chat{', ' + session['mode'] if session.get('mode') else ''}\n{routing}\nTranscript: `{rel(target, self.root)}`\n"
        path.parent.mkdir(exist_ok=True)
        path.touch(exist_ok=True)
        with path.open("r+", encoding="utf-8") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            text = handle.read()
            if marker in text:
                text = re.sub(re.escape(marker) + r"\n\nTags: [^\n]*\nRouting: [^\n]*\nTranscript: [^\n]*\n",
                              lambda _: block, text)
            else:
                if not text.strip():
                    day = started.date()
                    text = f"---\ntitle: Daily Log - {day}\ncreated: {day}\nlast_updated: {day}\n---\n\n# Daily Log - {day}\n"
                title = " ".join(opening["content"].split()[:8])
                text += f"\n## {started:%H:%M %z} - telegram chat - {session.get('mode') or 'plain'} - {title}\n{block}"
            text = re.sub(r"^last_updated: .*$", f"last_updated: {now().date()}", text, count=1, flags=re.M)
            handle.seek(0)
            handle.truncate()
            handle.write(text)

    def ingest(self, chat, sid, model, effort):
        with self.ingest_lock:
            session = self.store.load(sid)
            self.ingesting.add(sid)
            try:
                outcome = self.run_ingest(session, model, effort)
            except Exception as exc:  # noqa: BLE001
                log(traceback.format_exc())
                outcome = f"⚠️ Ingest run crashed: {type(exc).__name__}: {exc}. The transcript waits in `{session['source']}`."
            finally:
                self.ingesting.discard(sid)
        self.safe_send(chat, outcome)

    def run_ingest(self, session, model, effort):
        if self.cfg.wait_for_bridge:
            wait_for_bridge()
        mode = session.get("mode")
        prompt = INGEST_PROMPT.format(
            source=session["source"], sid=session["id"], day=first(session)["at"][:10],
            what=f"/{mode} chat" if mode else "plain chat",
            mode_rule=(f"- The chat ran in /{mode} mode. Use that skill's filing map "
                       f"(`.claude/skills/{MODES[mode]['skill']}/SKILL.md`, its Repo enrichment or After the "
                       "conversation section) to decide where things go. Its ask-first steps become: file what "
                       "The user said or endorsed; leave suggestions the user did not take up as unratified readings "
                       "or open questions.\n") if mode else "",
            learning_rule=(f"- This chat was the Learning task **{session['learning_task']}**. If the session covered it, "
                           "complete it (archive with the outcome, push to Google); if it only started it, update its Next.\n")
            if session.get("learning_task") else "",
            question_rule=(f"- This chat answered {session['question']['id']} from `content/_questions_library.md`. File the "
                           "answer to the files named after `->` in its heading, mark the question `INTEGRATED <date>` (or "
                           "`PARTLY ANSWERED`) with an italic line under its heading pointing to this transcript and where the "
                           "answer went, leave its `A:` slot untouched, and complete its Learning task. If it came from "
                           "`content/positions/tensions_positions.md`, update that entry's status too.\n") if session.get("question") else "",
            note=f"- Their note with the request: {session['ingest']['note']}\n" if session["ingest"].get("note") else "")
        cmd = ["claude", "-p", "--model", model, "--max-turns", "200", "--output-format", "json",
               "--allowedTools", INGEST_TOOLS]
        if effort_for(model, effort):
            cmd += ["--effort", effort]
        if self.cfg.mcp_config and Path(self.cfg.mcp_config).is_file():
            cmd += ["--mcp-config", self.cfg.mcp_config]
        env = {**lc.subscription_env("claude"), "RAVENSNEST_RUN_MODEL": model,
               "RAVENSNEST_RUN_EFFORT": effort or "", "RAVENSNEST_CHAT_INGEST": "1"}
        log(f"ingest {session['id']}: {model} {effort or ''} on {session['source']}")
        started = now()
        try:
            proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=self.root,
                                  env=env, timeout=INGEST_TIMEOUT)
        except subprocess.TimeoutExpired:
            proc = subprocess.CompletedProcess(cmd, -1, "", "timed out")
        (self.store.dir / f"{session['id']}.ingest.log").write_text(
            proc.stdout[-60_000:] + "\n--- stderr ---\n" + proc.stderr[-20_000:])
        try:
            data = json.loads(proc.stdout or "{}")
        except ValueError:
            data = {}
        processed = self.root / "content/zources/processed" / Path(session["source"]).name
        filed = processed.is_file()
        ok = proc.returncode == 0 and not data.get("is_error") and filed
        session = self.store.load(session["id"])
        session["status"] = "ingested" if ok else "ingest_failed"
        if filed:
            session["source"] = rel(processed, self.root)
        session["ingest"].update(finished=stamp(), model=model, effort=effort, exit=proc.returncode,
                                 subtype=data.get("subtype"))
        self.store.save(session)
        self.sync(wait=True)
        summary = (data.get("result") or "").strip()
        commits = self.commits_since(started)
        trail = ("\n\nCommits:\n" + "\n".join(commits)) if commits else "\n\n⚠️ No commit found from this run."
        if ok:
            return f"✅ Filed ({model}).\n\n{summary}{trail}"
        why = "timed out" if proc.returncode == -1 else f"exit {proc.returncode}, {data.get('subtype') or 'no result'}"
        where = f"It is in `{rel(processed, self.root)}`" if filed else f"The transcript waits in `{session['source']}`"
        return (f"⚠️ The ingest run did not finish cleanly ({why}). {where}; the desk or /weekly-review picks it up."
                f"\n\n{summary[:1500]}{trail}")

    def commits_since(self, start):
        """This clone's own commits authored since `start` (author dates survive the box's rebases)."""
        git = lambda *a: subprocess.run(["git", *a], cwd=self.root, capture_output=True, text=True).stdout  # noqa: E731
        me = git("config", "user.email").strip()
        rows = []
        for line in git("log", "-40", "--no-merges", "--format=%h%x1f%aI%x1f%ae%x1f%s").splitlines():
            parts = line.split("\x1f")
            if len(parts) != 4 or (me and parts[2] != me):
                continue
            try:
                if dt.datetime.fromisoformat(parts[1]) >= start:
                    rows.append(f"{parts[0]} {parts[3]}")
            except ValueError:
                continue
        return rows[:8]

    def sync(self, wait=False):
        script = self.cfg.sync_script
        if not script or not Path(script).is_file():
            return
        run = lambda: subprocess.run(["bash", script], capture_output=True, timeout=1200)  # noqa: E731
        run() if wait else threading.Thread(target=run, daemon=True).start()

    def recover(self):
        # A restart kills in-flight ingest runs; leave the source pending and say so.
        for path in self.store.dir.glob("*-*.json"):
            try:
                session = json.loads(path.read_text())
            except (OSError, ValueError):
                continue
            if session.get("status") != "ingesting":
                continue
            processed = self.root / "content/zources/processed" / Path(session["source"]).name
            session["status"] = "ingested" if processed.is_file() else "ingest_interrupted"
            self.store.save(session)
            if not processed.is_file():
                self.safe_send(session["chat"], f"⚠️ A bot restart interrupted the ingest of `{session['source']}`. "
                                                "It stays pending in content/zources/.")

    def status(self, chat):
        session = self.store.active(chat)
        lines = []
        if session:
            mode = f"/{session['mode']}" if session.get("mode") else "plain chat"
            chars = sum(len(c["text"]) for c in session["context"])
            lines.append(f"{mode} · {self.label(session)}")
            lines.append(f"{len(talk(session))} messages · {len(session['context'])} library search(es), {chars:,} characters")
            lines.append(f"logged: `{session['log_path']}`" if session.get("log_path")
                         else f"not logged yet (on /new, or after {self.cfg.checkpoint} min idle)")
            if session["awaiting_reply"]:
                lines.append("waiting on a reply (/retry if it failed)")
        else:
            lines.append("No open chat; your next message starts one.")
        if self.ingesting:
            lines.append(f"ingest runs in flight: {len(self.ingesting)}")
        pending = [b["block"]["title"] for b in self.agenda.get("blocks", {}).values() if b.get("status") == "pending"]
        if pending:
            lines.append(f"block waiting: {pending[0]} (/block starts it)")
        return "\n".join(lines)

    def help(self):
        return HELP.format(modes=", ".join("/" + m for m in MODES))

    def register_commands(self):
        commands = [("new", "fresh chat (logs this one)"), ("search", "Search ravensnest: load library context"),
                    ("ingest", "file this chat into ravensnest"), ("model", "show or set the model"),
                    ("effort", "set effort: low … max"), ("status", "mode, model, context"),
                    ("context", "show the loaded library context"), ("retry", "retry a failed reply"),
                    ("chats", "logged chats not yet filed"), ("next", "what to talk about next"),
                    ("block", "start a scheduled block now")]
        commands += [(name, spec["about"]) for name, spec in MODES.items()] + [("help", "commands")]
        try:
            self.tg.call("setMyCommands", commands=[{"command": c, "description": d} for c, d in commands])
        except TelegramError as exc:
            log(f"setMyCommands failed: {exc}")


def doctor(cfg, root=ROOT):
    report = {"token": bool(cfg.token), "allowed_users": len(cfg.allowed), "assemblyai": bool(cfg.assemblyai),
              "defaults": {"chat": f"{cfg.model} {cfg.effort}", "search": f"{cfg.search_model} {cfg.search_effort}",
                           "ingest": f"{cfg.ingest_model} {cfg.ingest_effort}"},
              "mcp_config": Path(cfg.mcp_config).is_file(), "sync_script": Path(cfg.sync_script).is_file(),
              "providers": {"claude": lc.probe("claude"), "codex": lc.probe("codex")},
              "modes": {name: (root / ".claude/skills" / spec["skill"] / "SKILL.md").is_file() for name, spec in MODES.items()}}
    if cfg.token:
        try:
            report["bot"] = "@" + Telegram(cfg.token).call("getMe")["username"]
        except TelegramError as exc:
            report["bot"] = f"getMe failed: {exc}"
    return report


def main():
    cfg = Config()
    if sys.argv[1:2] == ["doctor"]:
        print(json.dumps(doctor(cfg), indent=2))
        return
    if not cfg.token:
        sys.exit("telegram_chat: CHAT_TELEGRAM_BOT_TOKEN is not set.")
    if not cfg.allowed:
        sys.exit("telegram_chat: no allowed users (CHAT_ALLOWED_USERS, or ALLOWED_USERS in the bridge .env).")
    Bot(cfg).run()


if __name__ == "__main__":
    main()
