#!/usr/bin/env python3
"""Rank the Learning list: which conversation to have next.

One ranking for every surface that suggests a session: the /morning brief (one pick, offered as a
calendar block) and the weekly review (one or two for the week). Ranked, in
order: tasks tied to a live decision (urgency medium or high), open tensions between positions,
detours from a chat in the last seven days (while the context is warm), retests whose trigger has
come, then the rest oldest first. A task with a future `trigger:` date is hidden. A project whose
Learning tasks carry `queue: ordered` is a queue: only its first open task shows, after live
decisions and before tensions.

Each task's session is the command the user sends to start it (usually in the Brutus chat): a
`session:` field if present, else the first backticked command in its Next line, else its title
(`<Topic> model check` → /world_model_test). A conversational skill gets the title as its argument
when the Next line names none; any other command (`/self-modify recalibrate …`) is returned as
written and is a desk session.

    learning_next.py                  top three, one line each
    learning_next.py --top 1          the pick
    learning_next.py --json           the full ranking
    learning_next.py --stats [--days 7]   sessions held, filed, and questions resolved
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
TODO = "content/tasks/todo.md"
FRESH_DAYS = 7
MODES = {"world_model_test", "therapy", "cmv", "decide", "brainstorm", "teach", "prep", "diagnose"}  # conversational skills


def task_id(title):
    return hashlib.sha1(title.encode()).hexdigest()[:6]


def parse(root=ROOT):
    """Tasks in the Learning section of todo.md, in file order."""
    tasks, current, inside = [], None, False
    for line in (root / TODO).read_text().splitlines():
        if line.startswith("## "):
            inside = line.strip() == "## Learning"
            current = None
            continue
        if not inside:
            continue
        head = re.match(r"^- \*\*(.+?)\*\*(.*)$", line)
        if head:
            dates = re.findall(r"\d{4}-\d{2}-\d{2}", head[2])
            current = {"title": head[1].strip(), "id": task_id(head[1].strip()), "meta": {}, "next": "", "notes": "",
                       "created": dates[0] if dates else ""}
            tasks.append(current)
        elif current and line.startswith("  "):
            text = line.strip()
            if text.startswith("Next:"):
                current["next"] = text[5:].strip()
            elif text.startswith("Notes:"):
                current["notes"] = text[6:].strip()
            elif "|" in text or re.match(r"^[a-z_]+: ", text):
                for part in text.split("|"):
                    key, _, value = part.strip().partition(": ")
                    if key and value and re.fullmatch(r"[a-z_]+", key):
                        current["meta"][key] = value.strip()
            else:
                current["notes"] += " " + text
    return tasks


def session_of(task):
    if task["meta"].get("session"):
        return task["meta"]["session"]
    title = re.sub(r"\s+model (re)?check$", "", task["title"], flags=re.I)
    for name, args in re.findall(r"`/([a-z_-]+)([^`]*)`", task["next"])[:1]:
        if name.replace("-", "_") in MODES:
            return f"/{name.replace('-', '_')} {args.strip() or title}"
        return f"/{name}{args}".strip()
    return f"/world_model_test {title}"


def queue_of(task):
    return task["meta"].get("project") if task["meta"].get("queue") == "ordered" else None


def rank(root=ROOT, today=None, one_per_queue=True):
    today = today or dt.date.today()
    ranked = []
    for order, task in enumerate(parse(root)):
        trigger = re.match(r"\d{4}-\d{2}-\d{2}", task["meta"].get("trigger", ""))
        if trigger and dt.date.fromisoformat(trigger[0]) > today:
            continue
        created = dt.date.fromisoformat(task["created"]) if task["created"] else dt.date.min
        text = task["notes"] + " " + task["next"]
        urgency = task["meta"].get("urgency", "low")
        from_chat = task["meta"].get("source") == "chat" or bool(re.search(r"zources/(?:processed|integrated)/\S*_chat_|daily_logs/chats/", text))
        if "not filed" in task["next"]:
            tier, reason = 1.5, "the session already ran; file it"
        elif queue_of(task):
            name = re.match(r"^(.+?)\s+\d+:", task["title"])
            tier, reason = 1.8, f"next in the {name[1] if name else queue_of(task)} queue"
        elif urgency in ("high", "medium"):
            tier, reason = (0 if urgency == "high" else 1), "tied to a live decision"
        elif re.search(r"\bT-\d{3}\b|tensions_positions", text):
            tier, reason = 2, "open tension between two of your positions"
        elif from_chat and (today - created).days <= FRESH_DAYS:
            tier, reason = 3, "a detour from a recent chat, while it's fresh"
        elif "retest" in task["title"].lower() and trigger:
            tier, reason = 4, "retest is due"
        else:
            tier, reason = 5, "waiting longest"
        newest_first = -created.toordinal() if tier == 3 else created.toordinal()
        ranked.append((tier, newest_first, order, {**task, "session": session_of(task), "reason": reason}))
    out, seen = [], set()
    for *_, item in sorted(ranked, key=lambda r: r[:3]):
        queue = queue_of(item)
        if queue and one_per_queue and queue in seen:
            continue
        seen.add(queue)
        out.append(item)
    return out


def find(root, key):
    """A Learning task by id or exact title."""
    return next((t for t in rank(root, dt.date.max, one_per_queue=False) if key in (t["id"], t["title"])), None)


def stats(root=ROOT, days=7, today=None):
    today = today or dt.date.today()
    since = today - dt.timedelta(days=days - 1)

    def dated(paths):
        out = []
        for p in paths:
            m = re.match(r"(\d{4}-\d{2}-\d{2})", p.name)
            if m and since <= dt.date.fromisoformat(m[1]) <= today:
                out.append(p)
        return out
    # Conversations happen in the bots' chats and are logged as they go: one daily-log entry per message or
    # batch, headed `## HH:MM +ZZZZ - <source> - <title>`. A day with entries from a chat is a day it was used.
    talks = {"brutus": set(), "cronos": set(), "argus": set()}
    for path in dated((root / "daily_logs").glob("*.md")) if (root / "daily_logs").is_dir() else []:
        for source in re.findall(r"^## \d\d:\d\d [+-]\d{4} - ([^\n]*?) - ", path.read_text(), re.M):
            source = source.lower()
            who = "brutus" if "brutus" in source else "cronos" if "daily" in source or "cronos" in source \
                else "argus" if "telegram" in source else None
            if who:
                talks[who].add(path.stem)
    # Integrated questions live in the archive; the front file is read too for fixtures and older checkouts.
    questions = "\n".join((root / f"content/{name}").read_text() for name in ("_questions_archive.md", "_questions_library.md")
                          if (root / f"content/{name}").exists())
    resolved = [d for d in re.findall(r"^### Q-\d+ INTEGRATED (\d{4}-\d{2}-\d{2})", questions, re.M)
                if since <= dt.date.fromisoformat(d) <= today]
    return {"days": days, "chat_days": {who: len(d) for who, d in talks.items()},
            "questions_resolved": len(resolved), "learning_open": len(parse(root))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--root", type=Path, default=ROOT)
    args = ap.parse_args()
    if args.stats:
        s = stats(args.root, args.days)
        c = s["chat_days"]
        print(f"Last {s['days']} days: talked with Brutus on {c['brutus']}, Cronos on {c['cronos']} and Argus (Telegram) on "
              f"{c['argus']}; {s['questions_resolved']} questions resolved; {s['learning_open']} open on the Learning list.")
        return
    ranked = rank(args.root)
    if args.json:
        print(json.dumps(ranked, indent=2, ensure_ascii=False))
        return
    for n, t in enumerate(ranked[:args.top], 1):
        print(f"{n}. {t['title']} — {t['reason']} — `{t['session']}`" )
    if not ranked:
        print("The Learning list is empty.")


if __name__ == "__main__":
    main()
