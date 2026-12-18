#!/usr/bin/env python3
"""Brutus, the steward: its session prompt, the chat log, conversation boundaries and the desk launcher.

The steward is optional. A library keeps one when `_steward/prompt_steward.md` exists (the user opts in
at `/onboard`); without it every command here is a no-op that says so, and the hook stays silent.

A Brutus session is a Claude Code process whose system prompt is built here from `_steward/` and
passed with `--system-prompt-file`, in place of Claude Code's default prompt. Every seat (the Telegram
bot, a terminal, the desk window, the night run) uses this module, so they share one memory and one
chat log. The agreement behind it is `_steward/CLAUDE.md`.

    steward.py prompt [--seat SEAT] [--out FILE]   # the session prompt, printed or written
    steward.py log --speaker user|brutus --seat SEAT      # append stdin to today's chat file
    steward.py new [--seat SEAT]                   # end the open conversation (the next message starts a new one)
    steward.py pending                             # conversations that ended without a digest
    steward.py digest [--limit N]                  # one headless Brutus run that writes those digests
    steward.py night                               # the steward's own night run (`_steward/night_steward.md`)
    steward.py launch [new]                        # an interactive Brutus session in this terminal
    steward.py hook                                # UserPromptSubmit / Stop hook of a terminal session (stdin JSON)

Chat files are `_steward/chat/YYYY-MM-DD.md`: `## User, HH:MM · seat` and `## Brutus, HH:MM · seat`
entries, and a `# New conversation · YYYY-MM-DD HH:MM · seat` line where one conversation ends and the
next begins. A conversation's id is the timestamp on that line; its digest in
`_steward/conversations_steward.md` starts with the same timestamp.

The model and effort default to the steward's own (`fable`, `medium`, `high` at night) and can be set
with RAVENSNEST_STEWARD_MODEL, RAVENSNEST_STEWARD_EFFORT and RAVENSNEST_STEWARD_NIGHT_EFFORT.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import local_conversation as lc  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FOLDER = "_steward"
SEATS = ("telegram", "desk", "terminal", "night")
MARK = re.compile(r"^# New conversation · (\d{4}-\d\d-\d\d \d\d:\d\d) · (\S+)\s*$")
USER = "User"          # how the owner's messages are headed in the chat log
ENTRY = re.compile(r"^## (User|Brutus), (\d\d:\d\d) · (\S+)\s*$")
DIGEST = re.compile(r"^## (\d{4}-\d\d-\d\d \d\d:\d\d)\b", re.M)
OPEN_CAP = 30_000      # characters of the open conversation a fresh session gets verbatim
TAIL_CAP = 2_500       # characters of a conversation that ended without a digest
DIGESTS = 6            # how many recent digests every session carries
UNDIGESTED = 3         # how many undigested conversations a session is shown the end of
LOOKBACK = 45          # days of chat files read when looking for conversations
MODEL = os.environ.get("RAVENSNEST_STEWARD_MODEL") or "fable"
EFFORT = os.environ.get("RAVENSNEST_STEWARD_EFFORT") or "medium"
NIGHT_EFFORT = os.environ.get("RAVENSNEST_STEWARD_NIGHT_EFFORT") or "high"
ABSENT = ("This library keeps no steward (`_steward/prompt_steward.md` is missing). Brutus is optional; "
          "`/onboard` sets it up.")
TOOLS = "Read,Edit,Write,Glob,Grep,Bash,Skill,ToolSearch,WebFetch,WebSearch,Agent,mcp__workspace-mcp"

SEAT_TEXT = {
    "terminal": "# This seat: a terminal at the user's desk\n\nThe user is at their computer and types to you "
                "directly. Replies render as Markdown.",
    "desk": "# This seat: the window at the user's desk\n\nThe user is at their computer, in a chat window "
            "opened from another session. Replies render as Markdown. Each of your turns is one run: nothing "
            "you start outlives it.",
    "night": "# This seat: your night run\n\nNobody is reading along. The routine you keep for it is "
             "`_steward/night_steward.md`. Your last message is a note for the run's log, not a message to the user.",
}

DIGEST_PROMPT = """These conversations with the user ended without a digest: {ids}.

For each, oldest first, read it in `_steward/chat/` (it starts at the line `# New conversation · <id> · <seat>`
and ends at the next such line, and can run across day files) and append one digest to
`_steward/conversations_steward.md`, placed so the file stays in order of conversation (oldest first), under the heading `## <id> · <seat> — <a few words naming it>`, with
the lines **About**, **Left at**, **Promised** (only if something was), **Open between us** (only if
something is) and **Verbatim** (the chat file or files), then a `Signed:` line with your model, effort and
"digest run". A few lines each, in your own words: enough that you would know later whether to read the
conversation back. Change nothing else. Answer with one line saying what you wrote."""

NIGHT_PROMPT = "It is your night run ({date}). Follow `_steward/night_steward.md`."


def now():
    return dt.datetime.now().astimezone()


def enabled(root):
    """Whether this library keeps a steward: its prompt file is the switch."""
    return (Path(root) / FOLDER / "prompt_steward.md").is_file()


def body(path):
    """A memory file's text without its frontmatter; empty if the file is missing."""
    try:
        text = Path(path).read_text()
    except OSError:
        return ""
    return re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S).strip()


def chat_dir(root):
    return Path(root) / FOLDER / "chat"


def day_file(root, day):
    return chat_dir(root) / f"{day:%Y-%m-%d}.md"


HEADER = """---
title: "Brutus — chat, {day}"
purpose: "Every exchange between the user and Brutus on this day, verbatim, at any seat. Appended by `.claude/tools/steward.py`; read back by Brutus when a conversation is picked up again."
created: {day}
last_updated: {day}
tags: [harness, ai]
---

# {day}
"""


def _write(root, moment, block):
    path = day_file(root, moment.date())
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        handle.seek(0)
        have = handle.read()
        if not have.strip():
            have = HEADER.format(day=f"{moment:%Y-%m-%d}")
            handle.write(have)
        gap = "" if have.endswith("\n\n") else "\n" if have.endswith("\n") else "\n\n"
        handle.write(gap + block.rstrip() + "\n")
    return path


def append(root, speaker, seat, text, moment=None):
    """One message into today's chat file. Returns the file, or None when there was nothing to write or the
    library keeps no steward. Any speaker but "brutus" is the user."""
    text = "\n".join(line.rstrip() for line in (text or "").strip().splitlines())
    if not text or not (Path(root) / FOLDER).is_dir():
        return None
    moment = moment or now()
    name = "Brutus" if speaker.lower() == "brutus" else USER
    return _write(root, moment, f"## {name}, {moment:%H:%M} · {seat}\n\n{text}")


def close(root, seat, moment=None):
    """End the open conversation: the line that also opens the next one. Nothing is written when the open
    conversation is still empty."""
    if not open_conversation(root)["entries"]:
        return None
    moment = moment or now()
    return _write(root, moment, f"# New conversation · {moment:%Y-%m-%d %H:%M} · {seat}")


def items(root, lookback=LOOKBACK):
    """Every marker and entry of the last `lookback` days of chat files, in order."""
    out = []
    files = sorted(chat_dir(root).glob("20??-??-??.md"))
    if lookback:
        first = (now().date() - dt.timedelta(days=lookback)).isoformat()
        files = [f for f in files if f.stem >= first]
    for path in files:
        current = None
        for line in body(path).splitlines():
            mark, entry = MARK.match(line), ENTRY.match(line)
            if mark:
                current = None
                out.append({"kind": "mark", "id": mark.group(1), "seat": mark.group(2), "file": path.name})
            elif entry:
                current = {"kind": "entry", "speaker": entry.group(1), "time": entry.group(2),
                           "seat": entry.group(3), "day": path.stem, "file": path.name, "lines": []}
                out.append(current)
            elif current is not None:
                current["lines"].append(line)
    for item in out:
        if item["kind"] == "entry":
            item["text"] = "\n".join(item.pop("lines")).strip()
    return out


def conversations(root, lookback=LOOKBACK):
    """The chat log as conversations: {id, seat, entries, files}. The last one is the open one."""
    convs, current = [], None
    for item in items(root, lookback):
        if item["kind"] == "mark":
            current = {"id": item["id"], "seat": item["seat"], "entries": [], "files": []}
            convs.append(current)
            continue
        if current is None:   # entries before any marker: a conversation named after its first message
            current = {"id": f"{item['day']} {item['time']}", "seat": item["seat"], "entries": [], "files": []}
            convs.append(current)
        current["entries"].append(item)
        if item["file"] not in current["files"]:
            current["files"].append(item["file"])
    return convs


def open_conversation(root):
    convs = conversations(root)
    return convs[-1] if convs else {"id": None, "seat": None, "entries": [], "files": []}


def digested(root):
    return set(DIGEST.findall(body(Path(root) / FOLDER / "conversations_steward.md")))


def pending(root):
    """Conversations that have ended, hold something, and have no digest yet. Oldest first."""
    have = digested(root)
    return [c for c in conversations(root)[:-1] if c["entries"] and c["id"] not in have]


def render(entries, cap=None):
    """Entries as text, newest kept when over `cap` characters."""
    blocks, day = [], None
    for e in entries:
        stamp = e["time"] if e["day"] == day else f"{e['day']} {e['time']}"
        day = e["day"]
        blocks.append(f"**{e['speaker']}, {stamp} · {e['seat']}**\n\n{e['text']}")
    text = "\n\n".join(blocks)
    if cap and len(text) > cap:
        cut = text[-cap:]
        text = ("(The earlier part is left out here; all of it is in `_steward/chat/`.)\n\n…"
                + cut[cut.find("\n") + 1:])
    return text


def count(root):
    """How many markers and entries the log holds: a session's cursor into it."""
    return len(items(root))


def unseen(root, cursor, seat):
    """What was said at other seats since a session's cursor, as a block for its next prompt. Returns
    (text, new_cursor). A conversation that was ended elsewhere shows as a line saying so."""
    everything = items(root)
    fresh = everything[cursor:] if cursor is not None and cursor <= len(everything) else []
    parts = []
    for item in fresh:
        if item["kind"] == "mark":
            parts.append(f"(The user ended that conversation with /new at the {item['seat']} seat, {item['id']}.)")
        elif item["seat"] != seat:
            parts.append(f"**{item['speaker']}, {item['day']} {item['time']} · {item['seat']}**\n\n{item['text']}")
    if not parts:
        return "", len(everything)
    return ("[Since your last turn at this seat, this was said elsewhere in the same chat (from "
            "`_steward/chat/`):]\n\n" + "\n\n".join(parts) + "\n\n[End of that. Now, at this seat:]"), len(everything)


def recent_digests(root, n=DIGESTS):
    text = body(Path(root) / FOLDER / "conversations_steward.md")
    sections = [s.strip() for s in re.split(r"(?m)^(?=## )", text) if s.strip().startswith("## ")]
    return "\n\n".join(sections[-n:])


def voice_file(root):
    """The steward's own voice file if it keeps one, else the shared persona; None when neither exists."""
    for path in (Path(root) / FOLDER / "voice_steward.md", Path(root) / "_prompts" / "persona_brutus.md"):
        if path.is_file():
            return path
    return None


def section(title, text):
    """A memory section, left out when its file is missing or empty."""
    return f"{title}\n\n{text}" if text else ""


def build_prompt(root, seat, extra=""):
    """The whole system prompt of a Brutus session at `seat`: the prompt text, what this seat is, and the
    memory every session carries. `extra` is the seat's own text (the Telegram bot passes its protocol)."""
    root = Path(root)
    folder = root / FOLDER
    voice = voice_file(root)
    parts = [body(folder / "prompt_steward.md"), (extra or SEAT_TEXT.get(seat, "")).strip(),
             f"# Your memory\n\nFrom `{FOLDER}/`, as it stood at {now():%Y-%m-%d %H:%M}.",
             section("## Core (`soul_steward.md`)", body(folder / "soul_steward.md")),
             section(f"## How you talk (`{voice.relative_to(root).as_posix()}`)", body(voice)) if voice else "",
             section("## Commitments (`commitments_steward.md`)", body(folder / "commitments_steward.md")),
             section("## Positions (`positions_steward.md`)", body(folder / "positions_steward.md"))]
    digests = recent_digests(root)
    if digests:
        parts.append("## Your recent conversations with the user (digests, `conversations_steward.md`)\n\n"
                     + re.sub(r"(?m)^## ", "### ", digests))
    waiting = pending(root)
    if waiting:
        shown = waiting[-UNDIGESTED:]
        note = (f" {len(waiting) - len(shown)} older ones are also without a digest: "
                + ", ".join(c["id"] for c in waiting[:-UNDIGESTED]) + "." if len(waiting) > len(shown) else "")
        parts.append("## Conversations that ended without a digest yet\n\nThe end of each, verbatim; the rest "
                     f"is in `{FOLDER}/chat/`.{note}\n\n"
                     + "\n\n".join(f"### {c['id']} · {c['seat']}\n\n{render(c['entries'], TAIL_CAP)}" for c in shown))
    current = open_conversation(root)
    where = (f"Its id is `{current['id']}` (begun at the {current['seat']} seat); in `{FOLDER}/chat/`: "
             f"{', '.join(current['files'])}.\n\n" if current["entries"] else "")
    parts.append("## The conversation that is open now\n\n" + where
                 + (render(current["entries"], OPEN_CAP) if current["entries"]
                    else "Nothing yet: the user's next message starts a new conversation."))
    return "\n\n".join(p for p in parts if p) + "\n"


def session_env(seat, model=MODEL, effort=EFFORT, cursor=None):
    env = {**lc.subscription_env("claude"), "RAVENSNEST_BOT": "brutus", "RAVENSNEST_STEWARD_SEAT": seat,
           "RAVENSNEST_RUN_MODEL": model, "RAVENSNEST_RUN_EFFORT": effort or ""}
    if cursor is not None:
        env["RAVENSNEST_STEWARD_CURSOR"] = str(cursor)
    return env


def prompt_file(root, seat, extra=""):
    """The session prompt in a temporary file; the caller deletes it."""
    handle = tempfile.NamedTemporaryFile("w", suffix=".md", prefix=f"brutus_{seat}_", delete=False)
    with handle:
        handle.write(build_prompt(root, seat, extra))
    return handle.name


def run(root, seat, prompt, model=MODEL, effort=EFFORT, timeout=1200, tools=TOOLS):
    """One headless Brutus run. Returns (ok, last message or the error)."""
    path = prompt_file(root, seat)
    cmd = ["claude", "-p", "--model", model, "--max-turns", "200", "--allowedTools", tools,
           "--system-prompt-file", path]
    if effort:
        cmd += ["--effort", effort]
    try:
        proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=root, timeout=timeout,
                              env=session_env(seat, model, effort))
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"{type(exc).__name__}: {exc}"[:300]
    finally:
        os.unlink(path)
    text = (proc.stdout or "").strip()
    return (proc.returncode == 0 and bool(text)), (text or (proc.stderr or "no output").strip()[-300:])


def digest(root, limit=None, latest=False, model=MODEL, effort=EFFORT):
    """Have Brutus write the digests that are missing: all of them, the `limit` oldest, or only the
    conversation that ended last. Returns (how many were asked for, message)."""
    if not enabled(root):
        return 0, "no steward"
    waiting = pending(root)
    if latest:
        waiting = waiting[-1:]
    elif limit:
        waiting = waiting[:limit]
    if not waiting:
        return 0, "nothing to digest"
    ids = ", ".join(f"{c['id']} ({c['seat']}, {', '.join(c['files'])})" for c in waiting)
    ok, text = run(root, "night", DIGEST_PROMPT.format(ids=ids), model=model, effort=effort,
                   tools="Read,Edit,Write,Glob,Grep")
    return len(waiting), text if ok else f"failed: {text}"


def night(root):
    if not enabled(root):
        return True, ABSENT
    return run(root, "night", NIGHT_PROMPT.format(date=f"{now():%Y-%m-%d}"), effort=NIGHT_EFFORT)


def launch(root, fresh=False, model=MODEL, effort=NIGHT_EFFORT):
    """Replace this process with an interactive Brutus session. `fresh` ends the open conversation first
    and lets Brutus write its digest."""
    if fresh and close(root, "terminal"):
        print("Ending the open conversation; Brutus writes its digest (about a minute)…", flush=True)
        print(digest(root)[1], flush=True)
    path = Path(root) / ".local_conversations" / "steward" / "prompt_terminal.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_prompt(root, "terminal"))
    os.chdir(root)
    os.execvpe("claude", ["claude", "--model", model, "--effort", effort, "--system-prompt-file", str(path)],
               session_env("terminal", model, effort, cursor=count(root)))


def last_reply(data):
    """The assistant's final text of the turn a Stop hook reports."""
    text = data.get("last_assistant_message")
    if isinstance(text, str) and text.strip():
        return text.strip()
    try:
        lines = Path(data.get("transcript_path") or "").read_text().splitlines()
    except OSError:
        return ""
    for line in reversed(lines):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "user" and not event.get("isMeta") and isinstance(
                (event.get("message") or {}).get("content"), str):
            return ""   # reached the user's message without finding a reply
        if event.get("type") != "assistant":
            continue
        content = (event.get("message") or {}).get("content")
        texts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"] \
            if isinstance(content, list) else []
        if "".join(texts).strip():
            return "\n\n".join(t.strip() for t in texts if t.strip())
    return ""


def hook(root, data, environ=None):
    """Keep the chat log for an interactive terminal session. Other seats log through their own program,
    and a session that is not Brutus's is left alone. Returns text for the model's context, or ""."""
    env = os.environ if environ is None else environ
    if env.get("RAVENSNEST_STEWARD_SEAT") != "terminal" or not (Path(root) / FOLDER).is_dir():
        return ""
    cursors = Path(root) / ".local_conversations" / "steward" / "cursors.json"
    try:
        seen = json.loads(cursors.read_text())
    except (OSError, ValueError):
        seen = {}
    session = str(data.get("session_id") or "terminal")
    cursor = seen.get(session, int(env.get("RAVENSNEST_STEWARD_CURSOR") or 0) or None)
    event, out = data.get("hook_event_name"), ""
    if event == "UserPromptSubmit":
        prompt = (data.get("prompt") or "").strip()
        if not prompt or prompt.startswith("/"):
            return ""
        out, _ = unseen(root, cursor, "terminal")
        append(root, "user", "terminal", prompt)
    elif event == "Stop":
        append(root, "brutus", "terminal", last_reply(data))
    else:
        return ""
    seen[session] = count(root)
    cursors.parent.mkdir(parents=True, exist_ok=True)
    cursors.write_text(json.dumps(seen))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prompt")
    p.add_argument("--seat", default="terminal", choices=SEATS)
    p.add_argument("--out")
    p = sub.add_parser("log")
    p.add_argument("--speaker", required=True, choices=("user", "brutus"))
    p.add_argument("--seat", required=True, choices=SEATS)
    p = sub.add_parser("new")
    p.add_argument("--seat", default="terminal", choices=SEATS)
    sub.add_parser("pending")
    p = sub.add_parser("digest")
    p.add_argument("--limit", type=int)
    sub.add_parser("night")
    p = sub.add_parser("launch")
    p.add_argument("fresh", nargs="?", choices=("new",))
    sub.add_parser("hook")
    args = parser.parse_args(argv)
    if args.cmd == "hook":
        try:
            data = json.load(sys.stdin)
        except ValueError:
            return 0
        sys.stdout.write(hook(ROOT, data))
        return 0
    if not enabled(ROOT):
        # Logging, ending a conversation and the night run are called by bots and timers: a library
        # without a steward is a normal state for them. Asking for a prompt or a session is not.
        print(ABSENT, file=sys.stderr)
        return 1 if args.cmd in ("prompt", "launch") else 0
    if args.cmd == "prompt":
        text = build_prompt(ROOT, args.seat)
        if args.out:
            Path(args.out).write_text(text)
        else:
            sys.stdout.write(text)
    elif args.cmd == "log":
        print(append(ROOT, args.speaker, args.seat, sys.stdin.read()) or "nothing to log")
    elif args.cmd == "new":
        print(close(ROOT, args.seat) or "the open conversation is empty")
    elif args.cmd == "pending":
        for c in pending(ROOT):
            print(f"{c['id']} · {c['seat']} · {len(c['entries'])} messages · {', '.join(c['files'])}")
    elif args.cmd == "digest":
        asked, text = digest(ROOT, args.limit)
        print(f"{asked} conversation(s): {text}")
        return 1 if text.startswith("failed") else 0
    elif args.cmd == "night":
        ok, text = night(ROOT)
        print(text)
        return 0 if ok else 1
    elif args.cmd == "launch":
        launch(ROOT, fresh=bool(args.fresh))
    return 0


if __name__ == "__main__":
    sys.exit(main())
