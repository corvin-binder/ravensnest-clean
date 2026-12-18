#!/usr/bin/env python3
"""Print the evening tracking checklist for one day.

Reads the daily-check field list out of ``content/tracking/tracking_schema.md``
(the tables under ``## The daily check``) and the day's row out of
``content/tracking/daily/YYYY.md``, then prints every tracked field with its
current value or ``—`` (still open). Add or remove a field in the schema and the checklist
follows; nothing here names a field.

The sleep fields are the exception: they belong to the morning that ended the
night, so ``/morning`` asks them and this checklist only echoes them.

The point is that the user sees what is left to report without an agent
composing the list from memory. Deterministic output, standard library only.

On workdays (Mon–Fri) it also prints the workday-close reminders, one per
``- `` line of ``content/tasks/checklist_workday_close.md`` (absent file: no
section). They are reminders, not tracked fields, and are never counted open.

    python3 .claude/tools/evening_checklist.py            # today
    python3 .claude/tools/evening_checklist.py 2026-09-17 # a given day
"""

from __future__ import annotations

import argparse
import datetime as dt
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
SCHEMA = REPO / "content" / "tracking" / "tracking_schema.md"
DAILY_DIR = REPO / "content" / "tracking" / "daily"
WORKDAY_CLOSE = REPO / "content" / "tasks" / "checklist_workday_close.md"

CODE = re.compile(r"`([a-z0-9_]+)`")


def table_rows(lines):
    """Cells of each markdown table row in ``lines``, skipping separator rows."""
    for line in lines:
        line = line.strip()
        if line.startswith("|") and not re.fullmatch(r"\|[\s|:-]*\|", line):
            yield [c.strip() for c in line.strip("|").split("|")]


def section(lines, heading):
    """Lines under ``heading`` up to the next heading of the same or higher level."""
    level = len(heading) - len(heading.lstrip("#"))
    out, inside = [], False
    for line in lines:
        if line.strip() == heading:
            inside = True
            continue
        if inside and re.match(rf"#{{1,{level}}} ", line):
            break
        if inside:
            out.append(line)
    return out


def blocks(lines):
    """Split a section into (lead-in, table lines) pairs at each bold lead-in line."""
    out, lead, rows = [], "", []
    for line in lines:
        if line.startswith("**") and not line.startswith("|"):
            if rows:
                out.append((lead, rows))
            lead, rows = line, []
        elif line.strip().startswith("|"):
            rows.append(line)
    if rows:
        out.append((lead, rows))
    return out


def field(cells):
    """(code, label, hint) from a `| `code` | **Label** — hint |` row."""
    code = CODE.search(cells[0])
    if not code or len(cells) < 2:
        return None
    label = re.search(r"\*\*(.+?)\*\*", cells[1])
    rest = cells[1][label.end():] if label else ""
    hint = rest.split("—", 1)[1].strip() if "—" in rest else ""
    return code[1], label[1] if label else code[1], hint.replace("⚠️ ", "").replace("*", "")


def load_schema(path=SCHEMA):
    lines = path.read_text(encoding="utf-8").splitlines()
    check = section(lines, "## The daily check")
    morning = [f for f in map(field, table_rows(section(check, "### Morning"))) if f]
    ratings, quantities, flags = [], [], []
    for lead, rows in blocks(section(check, "### Evening")):
        lead = lead.lower()
        if "yes or no" in lead:
            for cells in table_rows(rows):
                if len(cells) >= 2:
                    items = re.findall(r"`([a-z0-9_]+)`\s*([^·`]+)", cells[1])
                    if items:
                        flags.append((cells[0], [(k, v.strip()) for k, v in items]))
        else:
            target = ratings if "rate" in lead else quantities
            target.extend(f for f in map(field, table_rows(rows)) if f)
    return morning, ratings, quantities, flags


def parse_table(lines, start):
    """Return (header, rows) for the markdown table beginning at ``start``."""
    header = [c.strip() for c in lines[start].strip().strip("|").split("|")]
    rows = []
    for line in lines[start + 2:]:
        if not line.strip().startswith("|"):
            break
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == len(header):
            rows.append(dict(zip(header, cells)))
    return header, rows


def row_for(date):
    """Return the merged metrics+flags row for ``date``, or an empty dict."""
    path = DAILY_DIR / f"{date[:4]}.md"
    if not path.exists():
        return {}
    lines = path.read_text(encoding="utf-8").splitlines()
    merged = {}
    for i, line in enumerate(lines):
        if line.strip().startswith("| date |"):
            _, rows = parse_table(lines, i)
            for r in rows:
                if r.get("date") == date:
                    merged.update(r)
    return merged


def workday_reminders(date):
    """Return the workday-close reminder lines for ``date`` (Mon–Fri only)."""
    if dt.date.fromisoformat(date).weekday() >= 5 or not WORKDAY_CLOSE.exists():
        return []
    lines = WORKDAY_CLOSE.read_text(encoding="utf-8").splitlines()
    return [line.strip()[2:].strip() for line in lines if line.strip().startswith("- ")]


def show(value):
    return "" if value is None or value.strip() in {"", "-"} else value.strip()


def main():
    parser = argparse.ArgumentParser(description="Print the evening tracking checklist for one day.")
    parser.add_argument("date", nargs="?", help="the day, YYYY-MM-DD (default: today)")
    args = parser.parse_args()
    if args.date is None:
        date = dt.date.today().isoformat()
    else:
        try:
            date = dt.date.fromisoformat(args.date).isoformat()
        except ValueError:
            parser.error(f"not a date (YYYY-MM-DD): {args.date}")
    if not SCHEMA.exists():
        sys.exit(f"no tracking schema at {SCHEMA}")
    morning, ratings, quantities, flags = load_schema()
    row = row_for(date)
    open_count = 0
    out = [f"Evening check — {date}", ""]

    reminders = workday_reminders(date)
    if reminders:
        out.append("Workday close:")
        out.extend(f"  {r}" for r in reminders)
        out.append("")

    for title, fields in (("Rate 1–5 (skip anything you'd be guessing):", ratings),
                          ("Count or measure:", quantities)):
        if not fields:
            continue
        out.append(title)
        for key, label, hint in fields:
            val = show(row.get(key))
            if val:
                out.append(f"  {label}: {val}")
            else:
                open_count += 1
                out.append(f"  {label}: —" + (f"  ({hint})" if hint else ""))
        out.append("")

    if flags:
        out.append("Yes / no:")
        for group, items in flags:
            parts = []
            for key, label in items:
                val = show(row.get(key))
                if val == "1":
                    parts.append(f"{label} ✓")
                elif val == "0":
                    parts.append(f"{label} ✗")
                else:
                    open_count += 1
                    parts.append(f"{label} —")
            out.append(f"  {group}: " + " · ".join(parts))
        out.append("")

    if morning:
        sleep = []
        for key, label, _ in morning:
            val = show(row.get(key))
            sleep.append(f"{label} {val}" if val else f"{label} —")
        out.append("Sleep (asked at the morning check): " + " · ".join(sleep))
        out.append("")

    if not row:
        out.append(f"No row exists for {date} yet — everything above is open.")
    else:
        out.append(f"{open_count} field(s) still open. A blank is a real answer; don't guess one.")
    print("\n".join(out))


if __name__ == "__main__":
    main()
