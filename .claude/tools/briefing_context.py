#!/usr/bin/env python3
"""One-call orientation bundle for /morning and /evening.

Every file a briefing reads before it can say anything, in one tool call instead of
fifteen. Read-only, standard library only; a missing file or an unreachable Google
API becomes a one-line note, never an error. What it prints is what the files say —
the skill still owns selection, judgement and every write.

    python3 .claude/tools/briefing_context.py            # morning bundle
    python3 .claude/tools/briefing_context.py --evening  # adds the tracking checklist
"""

from __future__ import annotations

import datetime as dt
import pathlib
import re
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
TODAY = dt.date.today()
SOON = TODAY + dt.timedelta(days=3)


def read(rel: str) -> str | None:
    path = REPO / rel
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


def section(title: str, body: str | None) -> None:
    print(f"\n{'=' * 8} {title} {'=' * 8}")
    print(body.strip() if body and body.strip() else "(missing or empty)")


def run(*args: str, timeout: int = 40) -> str:
    try:
        result = subprocess.run([sys.executable, *args], cwd=REPO, capture_output=True,
                                text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"(unavailable: {exc.__class__.__name__})"
    return (result.stdout + result.stderr).strip() or "(no output)"


def h2_sections(text: str) -> dict[str, str]:
    parts = re.split(r"^## (.+)$", text, flags=re.M)
    return {parts[i].strip(): parts[i + 1] for i in range(1, len(parts) - 1, 2)}


def task_blocks(body: str) -> list[str]:
    return [b.strip() for b in re.split(r"\n(?=- \*\*)", body) if b.lstrip().startswith("- **")]


def due_of(block: str) -> dt.date | None:
    match = re.search(r"due:\s*(\d{4}-\d{2}-\d{2})", block)
    return dt.date.fromisoformat(match.group(1)) if match else None


def tasks() -> str:
    text = read("content/tasks/todo.md")
    if text is None:
        return ""
    secs = h2_sections(text)
    out = []
    for name in ("Today", "Urgent"):
        out.append(f"## {name}\n{secs.get(name, '(no such section)').strip()}")
    for name in ("Active", "Backlog", "Blocked"):
        hits = []
        for block in task_blocks(secs.get(name, "")):
            due = due_of(block)
            if due and due <= SOON:
                tag = "OVERDUE" if due < TODAY else "due soon"
                hits.append(f"[{tag}] {block}")
        if hits:
            out.append(f"## {name} — overdue or due by {SOON}\n" + "\n\n".join(hits))
    out.append("(Active/Backlog/Blocked items without a near due date are not shown; "
               "read content/tasks/todo.md if you need them.)")
    return "\n\n".join(out)


def deck() -> str:
    text = read("content/wisdom/morning_repetition.md")
    if text is None:
        return ""
    body = text.split("\n## Deck", 1)[-1]
    cards = re.split(r"\n(?=### R-\d+)", body)
    due = []
    for card in cards:
        if not card.startswith("### R-") or not re.search(r"^status:\s*active", card, re.M):
            continue
        nxt = re.search(r"^next_due:\s*(\S+)", card, re.M)
        seen = re.search(r"^last_seen:\s*(\S+)", card, re.M)
        never = bool(seen and seen.group(1) == "never")
        try:
            is_due = never or (nxt and dt.date.fromisoformat(nxt.group(1)) <= TODAY)
        except ValueError:
            is_due = True
        if is_due:
            due.append(card.strip())
    return (f"{len(due)} active card(s) due or never seen. Select 2-3 per the deck protocol "
            "(priority, overdue-ness, context, variety), then update last_seen/next_due.\n\n"
            + "\n\n".join(due))


def blind_spot_signals() -> str:
    text = read("content/identity/blind_spots.md")
    if text is None:
        return ""
    out = []
    for title, body in h2_sections(text).items():
        match = re.search(r"\*\*Detection signals\*\*.*?(?=\n\*\*[A-Z]|\Z)", body, re.S)
        if match:
            out.append(f"## {title}\n{match.group(0).strip()}")
    return "\n\n".join(out)


def tracking_rows() -> str:
    text = read(f"content/tracking/daily/{TODAY.year}.md")
    if text is None:
        return ""
    wanted = {str(TODAY), str(TODAY - dt.timedelta(days=1))}
    out = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and (cells[0] == "date" or cells[0] in wanted):
            out.append(line)
    return "\n".join(out)


def review_age() -> str:
    text = read("now.md") or ""
    match = re.search(r"last_reviewed:\s*(\d{4}-\d{2}-\d{2})", text)
    if not match:
        return "last_reviewed: not found"
    days = (TODAY - dt.date.fromisoformat(match.group(1))).days
    flag = "  -> over 7 days, nudge /weekly-review" if days > 7 else ""
    return f"last_reviewed: {match.group(1)} ({days} days ago){flag}"


def main() -> int:
    evening = "--evening" in sys.argv
    print(f"Briefing context for {TODAY} ({TODAY:%A}). Read-only snapshot; files are the truth.")
    print(review_age())
    log = REPO / "daily_logs" / f"{TODAY}.md"
    print(f"daily log: {'exists' if log.exists() else 'not created yet'} ({log.relative_to(REPO)})")

    section("NAPKIN (.claude/napkin.md)", read(".claude/napkin.md"))
    section("NOW (now.md)", read("now.md"))
    section("CALENDAR today + tomorrow (live)",
            run(".claude/tools/google_workspace.py", "calendar", "--days", "2"))
    section("GOOGLE TASKS drift (tasks check, no writes)",
            run(".claude/tools/google_workspace.py", "tasks", "check"))
    section("TASKS (content/tasks/todo.md)", tasks())
    section("RECURRING TASKS (content/tasks/recurring_tasks.md)",
            read("content/tasks/recurring_tasks.md"))
    section("TRACKING rows, yesterday + today", tracking_rows())
    if evening:
        section("EVENING TRACKING CHECKLIST", run(".claude/tools/evening_checklist.py"))
    else:
        section("REPETITION DECK — due cards", deck())
        section("BLIND SPOTS — detection signals only", blind_spot_signals())
    return 0


if __name__ == "__main__":
    sys.exit(main())
