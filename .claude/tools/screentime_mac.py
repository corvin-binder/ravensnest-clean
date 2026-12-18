#!/usr/bin/env python3
"""Mac screen time into the library: one row per day, read from the Mac's own usage database.

macOS keeps app-in-focus intervals in `~/Library/Application Support/Knowledge/knowledgeC.db`
(stream `/app/usage`) for about four weeks. Apple offers no export and documents none of it, so
this reads the database directly, read-only, and says plainly when it finds nothing. The process
that runs it needs Full Disk Access (System Settings > Privacy & Security); `doctor` says whether
it has it and which program to add.

    screentime_mac.py            update content/tracking/screentime_mac.md and browsing_mac.md (the last 14 days)
    screentime_mac.py doctor     can the databases be read, and what is in them; writes nothing
    screentime_mac.py print      the rows it would write, to stdout

It also reads the browsers' history databases (Chrome, Brave, Firefox, Safari) into
`content/tracking/browsing_mac.md`: per day, the sites visited most, by domain only. No URLs, page
titles or search terms leave the browser's own file.

Run once a day (21:30, or at the next wake) by the launch agent `.claude/launchd/com.example.ravensnest.screentime.plist`
(copy it, fill in its two placeholders, install it in ~/Library/LaunchAgents/); the desk-sync agent commits and pushes
the file. Optional: the outreach curation reads the rows when they exist and does without them otherwise.
Rows are rewritten for the days the database still covers and left alone for older days.
"""
from __future__ import annotations

import datetime as dt
import os
from pathlib import Path
import re
import shutil
import sqlite3
import sys
import tempfile

ROOT = Path(os.environ.get("RAVENSNEST_REPO") or Path(__file__).resolve().parents[2])
DB = Path.home() / "Library" / "Application Support" / "Knowledge" / "knowledgeC.db"
OUT = "content/tracking/screentime_mac.md"
MAC_EPOCH = 978307200        # Core Data timestamps count from 2001-01-01 UTC
DAYS = 14
TOP = 6                      # apps named per day
MIN_MINUTES = 3              # apps below this are folded into the total only

HEAD = """---
title: Mac screen time
purpose: "One row per day of app-in-focus time on the Mac, written by .claude/tools/screentime_mac.py from the Mac's usage database and read by the outreach curation and the weekly trace. Passive data: nobody fills it in, and a day without a row means the script did not run or could not read the database."
created: 2026-12-02
last_updated: {today}
tags: [routines, harness, outreach]
---

# Mac screen time

Written by `.claude/tools/screentime_mac.py`, never by hand. `total` is the time some app was in focus with the screen on; `first` and `last` are the first and last moment of the day an app was in focus; `apps` are the day's largest, in minutes. The Mac only: the phone is not in here, and audio playing in the background is not counted. A row marked `partial` is today, still running.

| date | total | first | last | apps |
|---|---|---|---|---|
"""


BROWSE_OUT = "content/tracking/browsing_mac.md"
SUPPORT = Path.home() / "Library" / "Application Support"
CHROMIUM = {"Chrome": SUPPORT / "Google" / "Chrome", "Brave": SUPPORT / "BraveSoftware" / "Brave-Browser"}
FIREFOX = SUPPORT / "Firefox" / "Profiles"
SAFARI = Path.home() / "Library" / "Safari" / "History.db"
CHROMIUM_EPOCH = 11644473600   # Chromium counts microseconds from 1601-01-01 UTC
TOP_SITES = 8

BROWSE_HEAD = """---
title: Mac browsing
purpose: "One row per day of the sites visited most on the Mac, by domain, written by .claude/tools/screentime_mac.py from the browsers' history databases and read by the outreach curation. Domains and counts only: no URLs, page titles or search terms. Passive data, never hand-edited."
created: 2026-12-02
last_updated: {today}
tags: [routines, harness, outreach]
---

# Mac browsing

Written by `.claude/tools/screentime_mac.py`, never by hand. `visits` is the number of page visits that day across the browsers read; `sites` are the domains visited most, with their visit count and, where the browser records it (Chrome, Brave; not Firefox or Safari), the minutes the pages were open. A row marked `partial` is today, still running.

| date | visits | sites |
|---|---|---|
"""


class NoAccess(Exception):
    pass


def app_name(bundle):
    """`com.apple.Safari` -> `Safari`, `com.tinyspeck.slackmacgap` -> `slackmacgap`."""
    name = (bundle or "unknown").rstrip(".").split(".")[-1]
    return re.sub(r"[|\n]", " ", name) or "unknown"


def read_usage(db, since):
    """[(bundle, start, end)] as aware local datetimes, for intervals ending after `since`."""
    if not db.exists():
        raise NoAccess(f"{db} does not exist on this Mac")
    try:
        with tempfile.TemporaryDirectory() as folder:
            # copy with the write-ahead log: the live file is locked and recent rows sit in the WAL
            for suffix in ("", "-wal", "-shm"):
                src = Path(str(db) + suffix)
                if src.exists():
                    shutil.copy2(src, Path(folder) / ("k.db" + suffix))
            con = sqlite3.connect(Path(folder) / "k.db")
            try:
                rows = con.execute(
                    "SELECT ZVALUESTRING, ZSTARTDATE, ZENDDATE FROM ZOBJECT "
                    "WHERE ZSTREAMNAME = '/app/usage' AND ZENDDATE >= ? ORDER BY ZSTARTDATE",
                    (since.timestamp() - MAC_EPOCH,)).fetchall()
            finally:
                con.close()
    except PermissionError as exc:
        raise NoAccess(f"no permission to read {db} (Full Disk Access is missing): {exc}") from exc
    except sqlite3.Error as exc:
        raise NoAccess(f"{db} could not be read as the usage database: {exc}") from exc
    stamp = lambda v: dt.datetime.fromtimestamp(v + MAC_EPOCH).astimezone()  # noqa: E731
    return [(b, stamp(s), stamp(e)) for b, s, e in rows if s is not None and e is not None and e > s]


def per_day(intervals):
    """{date: {"apps": {name: seconds}, "first": datetime, "last": datetime}}, sessions split at midnight."""
    days = {}
    for bundle, start, end in intervals:
        while start < end:
            midnight = (start + dt.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
            stop = min(end, midnight)
            day = days.setdefault(start.date(), {"apps": {}, "first": start, "last": stop})
            name = app_name(bundle)
            day["apps"][name] = day["apps"].get(name, 0) + (stop - start).total_seconds()
            day["first"], day["last"] = min(day["first"], start), max(day["last"], stop)
            start = stop
    return days


def hm(seconds):
    minutes = int(round(seconds / 60))
    return f"{minutes // 60}h{minutes % 60:02d}"


def row(date, day, today):
    apps = sorted(day["apps"].items(), key=lambda kv: -kv[1])
    named = [f"{name} {int(round(sec / 60))}" for name, sec in apps[:TOP] if sec >= MIN_MINUTES * 60]
    total = hm(sum(day["apps"].values())) + (" partial" if date == today else "")
    return f"| {date.isoformat()} | {total} | {day['first']:%H:%M} | {day['last']:%H:%M} | {', '.join(named) or '-'} |"


def merge(text, rows, today):
    """The file text with `rows` ({iso date: line}) replacing or joining the table, dates ascending."""
    head = text if text else HEAD.format(today=today.isoformat())
    lines = head.rstrip("\n").split("\n")
    start = next(i for i, line in enumerate(lines) if line.startswith("|---"))
    old = {line[2:12]: line for line in lines[start + 1:] if re.match(r"^\| \d{4}-\d{2}-\d{2} ", line)}
    old.update(rows)
    out = "\n".join(lines[:start + 1] + [old[d] for d in sorted(old)]) + "\n"
    return re.sub(r"^last_updated: .*$", f"last_updated: {today.isoformat()}", out, count=1, flags=re.M)


def query(db, sql, args):
    """Rows from a copy of a live SQLite file (with its write-ahead log), or NoAccess."""
    try:
        with tempfile.TemporaryDirectory() as folder:
            for suffix in ("", "-wal", "-shm"):
                src = Path(str(db) + suffix)
                if src.exists():
                    shutil.copy2(src, Path(folder) / ("h.db" + suffix))
            con = sqlite3.connect(Path(folder) / "h.db")
            try:
                return con.execute(sql, args).fetchall()
            finally:
                con.close()
    except (PermissionError, FileNotFoundError) as exc:
        raise NoAccess(f"cannot read {db}: {exc}") from exc
    except sqlite3.Error as exc:
        raise NoAccess(f"{db} is not a history database this script knows: {exc}") from exc


def domain(url):
    m = re.match(r"^https?://([^/:?#]+)", url or "", flags=re.I)
    if not m:
        return ""
    host = m[1].lower()
    return host[4:] if host.startswith("www.") else host


def history_files():
    """[(browser, path)] for every history database present; a folder that cannot be listed is skipped."""
    found = []
    for name, base in CHROMIUM.items():
        try:
            found += [(name, p) for p in sorted(base.glob("*/History"))]
        except OSError:
            pass
    try:
        found += [("Firefox", p) for p in sorted(FIREFOX.glob("*/places.sqlite"))]
    except OSError:
        pass
    if SAFARI.exists():
        found.append(("Safari", SAFARI))
    return found


def read_visits(browser, db, since):
    """[(domain, aware local datetime, seconds open or 0)] from one history database."""
    if browser == "Safari":   # seconds since 2001; no time-on-page
        rows = query(db, "SELECT i.url, v.visit_time, 0 FROM history_visits v JOIN history_items i ON i.id = v.history_item "
                         "WHERE v.visit_time >= ?", (since.timestamp() - MAC_EPOCH,))
        stamp = lambda v: v + MAC_EPOCH  # noqa: E731
    elif browser == "Firefox":  # microseconds since 1970; no time-on-page
        rows = query(db, "SELECT p.url, v.visit_date, 0 FROM moz_historyvisits v JOIN moz_places p ON p.id = v.place_id "
                         "WHERE v.visit_date >= ?", (int(since.timestamp() * 1e6),))
        stamp = lambda v: v / 1e6  # noqa: E731
    else:
        rows = query(db, "SELECT u.url, v.visit_time, v.visit_duration / 1000000.0 FROM visits v JOIN urls u ON u.id = v.url "
                         "WHERE v.visit_time >= ?", (int((since.timestamp() + CHROMIUM_EPOCH) * 1e6),))
        stamp = lambda v: v / 1e6 - CHROMIUM_EPOCH  # noqa: E731
    out = []
    for url, when, open_for in rows:
        host = domain(url)
        if host:
            out.append((host, dt.datetime.fromtimestamp(stamp(when)).astimezone(), min(open_for or 0, 3600)))
    return out


def browse_rows(visits, today):
    """{iso date: line} from [(domain, datetime, seconds)]."""
    days = {}
    for host, when, open_for in visits:
        site = days.setdefault(when.date(), {}).setdefault(host, [0, 0.0])
        site[0] += 1
        site[1] += open_for
    rows = {}
    for date, sites in days.items():
        top = sorted(sites.items(), key=lambda kv: (-kv[1][0], kv[0]))[:TOP_SITES]
        named = ", ".join(f"{host} {n}" + (f" ({int(round(sec / 60))}m)" if sec >= 60 else "") for host, (n, sec) in top)
        total = f"{sum(n for n, _ in sites.values())}" + (" partial" if date == today else "")
        rows[date.isoformat()] = f"| {date.isoformat()} | {total} | {named} |"
    return rows


def collect_browsing(moment=None, days=DAYS, files=None):
    """({iso date: line}, [notes on files that could not be read])."""
    moment = moment or dt.datetime.now().astimezone()
    since = (moment - dt.timedelta(days=days)).replace(hour=0, minute=0, second=0, microsecond=0)
    visits, notes = [], []
    for browser, db in (history_files() if files is None else files):
        try:
            visits += read_visits(browser, db, since)
        except NoAccess as exc:
            notes.append(f"{browser}: {exc}")
    return browse_rows(visits, moment.date()), notes


def collect(db=DB, moment=None, days=DAYS):
    moment = moment or dt.datetime.now().astimezone()
    since = (moment - dt.timedelta(days=days)).replace(hour=0, minute=0, second=0, microsecond=0)
    table = per_day(read_usage(db, since))
    return {d.isoformat(): row(d, day, moment.date()) for d, day in table.items() if d >= since.date()}


def doctor(db=DB):
    print(f"database: {db}")
    print(f"running as: {os.path.realpath(sys.executable)}")
    try:
        intervals = read_usage(db, dt.datetime.now().astimezone() - dt.timedelta(days=60))
    except NoAccess as exc:
        print(f"NOT READABLE: {exc}")
        print("Fix: System Settings > Privacy & Security > Full Disk Access > + and add the program named under "
              "'running as' (for the python.org Python that is Python.app inside the same framework folder; press "
              "Cmd+Shift+G in the file dialog to type the path). Then run this again.")
        return 1
    if not intervals:
        print("READABLE, BUT EMPTY: the database has no /app/usage rows. This macOS may keep app usage somewhere "
              "else (the Biome streams); the script cannot read those yet.")
        return 2
    days = per_day(intervals)
    print(f"readable: {len(intervals)} intervals, {min(days)} to {max(days)}, {len(days)} days")
    rows, notes = collect_browsing()
    print(f"browsing: {len(history_files())} history files, {len(rows)} days with visits" + "".join(f"\n  {n}" for n in notes))
    return 0


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ["doctor"]:
        return doctor()
    code, today = 0, dt.date.today()
    try:
        rows = collect()
    except NoAccess as exc:
        print(f"screentime_mac: {exc}", file=sys.stderr)
        rows, code = {}, 1
    else:
        if not rows:
            print("screentime_mac: the usage database is readable but holds no app usage for the last "
                  f"{DAYS} days", file=sys.stderr)
            code = 2
    visits, notes = collect_browsing()
    for note in notes:
        print(f"screentime_mac: {note}", file=sys.stderr)
    for out, head, found in ((OUT, HEAD, rows), (BROWSE_OUT, BROWSE_HEAD, visits)):
        if not found:
            continue
        if args[:1] == ["print"]:
            print("\n".join(found[d] for d in sorted(found)))
            continue
        path = ROOT / out
        text = path.read_text() if path.exists() else ""
        new = merge(text or head.format(today=today.isoformat()), found, today)
        if new != text:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(new)
        print(f"screentime_mac: {len(found)} days written to {out}")
    return code


if __name__ == "__main__":
    sys.exit(main())
