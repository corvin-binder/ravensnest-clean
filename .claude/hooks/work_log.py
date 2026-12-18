#!/usr/bin/env python3
"""Work log: one line per agent turn at the desk, for the automatic timesheet.

    work_log.py prompt   UserPromptSubmit: when the turn started, where, and the prompt
    work_log.py stop     Stop: when the turn ended

Lines go to `_log/worklog/YYYY-MM-DD/<session_id>.jsonl` in the checkout this script sits in, one
file per session and day, so sessions in different worktrees never write the same file. The 22:00
timesheet run on the droplet reads the day's files (`/calendar` §Automatic timesheet), decides
which stretches were client work, and writes them to the work calendar. No model is involved here.

Desk sessions only: droplet runs (RAVENSNEST_RUN_MODEL set) are skipped. The hook never blocks a
turn and prints nothing; any failure is swallowed.
"""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "_log" / "worklog"
PASTE_CHARS = 1000


def summarize(prompt: str) -> str:
    """The whole prompt as the user wrote it, with each pasted block cut to its first PASTE_CHARS characters.

    Their own words are what tells the timesheet what the work was, so they stay whole; a pasted
    transcript or document is already filed elsewhere and would only bloat the log.
    """
    def cut(match):
        body = match.group(1).strip()
        head = " ".join(body[:PASTE_CHARS].split())
        more = f", {len(body)} chars" if len(body) > PASTE_CHARS else ""
        return f" [pasted{more}: {head}{'…' if more else ''}] "
    text = re.sub(r"<pasted_content[^>]*>(.*?)(?:</pasted_content>|$)", cut, prompt or "", flags=re.S)
    return text.strip()


def skip(prompt: str) -> bool:
    """System-written turns (notifications, compaction summaries) are not their prompts."""
    head = (prompt or "").lstrip()
    return head.startswith("<") or head.startswith("This session is being continued")


def record(event: str, data: dict, moment: dt.datetime | None = None, log_dir: Path = LOG) -> Path | None:
    moment = moment or dt.datetime.now().astimezone()
    session = re.sub(r"[^A-Za-z0-9_-]", "", str(data.get("session_id") or "unknown"))[:64] or "unknown"
    line = {"t": moment.isoformat(timespec="seconds"), "ev": event}
    if event == "prompt":
        prompt = data.get("prompt") or ""
        if skip(prompt):
            return None
        home = str(Path.home())
        line["cwd"] = str(data.get("cwd") or os.getcwd()).replace(home, "~")
        line["text"] = summarize(prompt)
    path = log_dir / moment.date().isoformat() / f"{session}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(line, ensure_ascii=False) + "\n")
    return path


def main(argv: list[str]) -> int:
    if os.environ.get("RAVENSNEST_RUN_MODEL") or len(argv) < 2 or argv[1] not in ("prompt", "stop"):
        return 0
    try:
        data = json.loads(sys.stdin.read() or "{}")
        record(argv[1], data)
    except Exception:  # noqa: BLE001 - logging must never get in the way of a turn
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
