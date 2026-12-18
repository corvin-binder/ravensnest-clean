#!/usr/bin/env python3
"""The ambitions register: one list of everything the user wants to do, learn, build, write or become.

`content/_ambitions_register.md` holds one line per item, grouped under `## Category` headings:

    - **Title** — a clause in the user's terms. [M · parked on purpose · said 2026-10-04] Notes: `path`; `path`. Live: Backlog "Task title".

Size is S (an hour), M (a day or two), L (weeks) or XL (an ongoing practice). State is `never started`,
`parked on purpose`, `stalled` or `in motion`. `Live:` names the task, project or queue entry that will bring
the item back by itself, or `none` when only this register and the bots' rotation hold it.

    ambitions_register.py list [--live none] [--state STATE] [--category WORD]   print entries
    ambitions_register.py check        dead pointers, malformed lines, and items in the structured lists
                                       (Backlog, planned projects, Learning queue, Writing, article ideas)
                                       that the register does not mention yet; exit 1 when anything is found
    ambitions_register.py stats        counts by category, state and live pointer

Read by `outreach.py` (entries not in motion join the nightly "old topics" rotation), `/weekly-review` and
`/nightly-review`. No cache: it reads the files as they are.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
REGISTER = "content/_ambitions_register.md"
STATES = ("never started", "parked on purpose", "stalled", "in motion")
ENTRY = re.compile(r"^- \*\*(?P<title>.+?)\*\*(?P<rest>.*)$")
BRACKET = re.compile(r"\[(?P<size>S|M|L|XL) · (?P<state>[^\]·]+?)(?: · (?P<said>[^\]]*))?\]")
TASK = re.compile(r"^- \*\*(.+?)\*\*", flags=re.M)


def entries(root: Path = ROOT) -> list[dict]:
    try:
        text = (root / REGISTER).read_text()
    except OSError:
        return []
    found, category = [], ""
    for number, line in enumerate(text.split("\n"), 1):
        if line.startswith("## "):
            category = line[3:].strip()
            continue
        m = ENTRY.match(line)
        if not m or not category:
            continue
        b = BRACKET.search(m["rest"])
        live = re.search(r"Live: (.+?)\s*$", m["rest"])
        notes = m["rest"].split("Notes:", 1)[1].split("Live:", 1)[0] if "Notes:" in m["rest"] else ""
        found.append({"title": m["title"], "category": category, "line": number, "raw": line,
                      "size": b["size"] if b else "", "state": b["state"].strip() if b else "",
                      "said": (b["said"] or "").strip() if b else "",
                      "paths": re.findall(r"`([^`]+)`", notes),
                      "live": live[1].rstrip(".") if live else ""})
    return found


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def section(text: str, name: str) -> str:
    m = re.search(rf"^## {re.escape(name)}[^\n]*\n", text, flags=re.M)
    if not m:
        return ""
    nxt = re.search(r"^## ", text[m.end():], flags=re.M)
    return text[m.end():m.end() + nxt.start()] if nxt else text[m.end():]


def structured(root: Path = ROOT) -> list[tuple[str, str, str]]:
    """(kind, name, path) for every future-facing item that already has a home in a structured list."""
    def read(rel):
        try:
            return (root / rel).read_text()
        except OSError:
            return ""

    found = []
    for title in TASK.findall(section(read("content/tasks/todo_backlog.md"), "Backlog")):
        found.append(("Backlog task", title, "content/tasks/todo_backlog.md"))
    for title in TASK.findall(section(read("content/tasks/todo_active.md"), "Writing")):
        found.append(("Writing task", title, "content/tasks/todo_active.md"))
    queue = read("content/tasks/projects/learning_queue.md")
    for title in TASK.findall(section(queue, "Queued sessions (off the Learning list)")):
        found.append(("queued session", title, "content/tasks/projects/learning_queue.md"))
    for part in ("Active (currently studying)", "Queue (want to do, roughly prioritized)", "Backlog (someday/maybe)"):
        for row in section(queue, part).split("\n"):
            cells = [c.strip() for c in row.strip().strip("|").split("|")]
            if len(cells) >= 2 and cells[0] and not set(cells[0]) <= set("-: ") and not cells[0].startswith("Topic"):
                found.append(("study domain", cells[0], "content/tasks/projects/learning_queue.md"))
    planned = root / "content/projects/zz_planned"
    for folder in sorted(planned.glob("*/")) if planned.is_dir() else []:
        found.append(("planned project", folder.name, f"content/projects/zz_planned/{folder.name}/"))
    ideas = root / "content/wisdom/article_ideas"
    for path in sorted(ideas.glob("article_idea_*.md")) if ideas.is_dir() else []:
        found.append(("article idea", path.stem, path.relative_to(root).as_posix()))
    return found


def check(root: Path = ROOT) -> list[str]:
    items = entries(root)
    try:
        text = (root / REGISTER).read_text()
    except OSError:
        return [f"{REGISTER} does not exist"]
    problems = []
    for e in items:
        where = f"{REGISTER}:{e['line']} {e['title']}"
        if not e["size"]:
            problems.append(f"no [size · state · said] bracket: {where}")
        elif e["state"] not in STATES:
            problems.append(f"unknown state '{e['state']}': {where}")
        if not e["live"]:
            problems.append(f"no Live: field: {where}")
        if not e["paths"]:
            problems.append(f"no Notes: pointer: {where}")
        for rel in e["paths"]:
            if not (root / rel.split(" §")[0].split(":")[0]).exists():
                problems.append(f"dead pointer `{rel}`: {where}")
    seen = [e["title"] for e in items]
    for title in sorted({t for t in seen if seen.count(t) > 1}):
        problems.append(f"entry listed twice: {title}")
    haystack = norm(text)
    for kind, name, path in structured(root):
        own_path = kind in ("planned project", "article idea")  # the other kinds share one file between many items
        if norm(name) not in haystack and not (own_path and path in text):
            problems.append(f"not in the register: {kind} \"{name}\" ({path})")
    return problems


def main(argv=None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    ls = sub.add_parser("list")
    ls.add_argument("--live")
    ls.add_argument("--state")
    ls.add_argument("--category")
    sub.add_parser("check")
    sub.add_parser("stats")
    args = parser.parse_args(argv)
    items = entries(root)
    if args.cmd == "list":
        for e in items:
            if args.live and not e["live"].lower().startswith(args.live.lower()):
                continue
            if args.state and e["state"] != args.state:
                continue
            if args.category and args.category.lower() not in e["category"].lower():
                continue
            print(f"{e['category']} | {e['raw'][2:]}")
        return 0
    if args.cmd == "stats":
        def count(field):
            values = [e[field] if field != "live" else ("none" if e["live"].lower().startswith("none") else "has one") for e in items]
            return ", ".join(f"{v or '?'} {values.count(v)}" for v in sorted(set(values), key=lambda v: -values.count(v)))
        print(f"{len(items)} entries")
        for field in ("category", "state", "size", "live"):
            print(f"  by {field}: {count(field)}")
        return 0
    problems = check(root)
    print("\n".join(problems) if problems else f"register sound: {len(items)} entries, every pointer resolves, nothing missing")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
