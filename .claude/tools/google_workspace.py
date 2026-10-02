#!/usr/bin/env python3
"""Direct Google Tasks / Calendar access for ravensnest, independent of MCP registration.

Reuses workspace-mcp's cached OAuth credential (same account, same scopes), so it works
whenever the MCP server would — and in harnesses that have no MCP tools at all (Codex),
sessions where the server failed to register, and on the droplet. Reads and writes both;
the MCP tools remain the preferred path in Claude Code when they are registered.

Reads:
  python3 .claude/tools/google_workspace.py doctor               # credential, scopes, API reachability
  python3 .claude/tools/google_workspace.py tasks check          # drift report, no writes
  python3 .claude/tools/google_workspace.py tasks adopt          # safe mappings into .sync_state.json
  python3 .claude/tools/google_workspace.py calendar [--date YYYY-MM-DD] [--days N] [--ids]

Writes (every task write also updates content/tasks/.sync_state.json):
  tasks add "<title>" --list Active [--due YYYY-MM-DD] [--notes ...] [--key <ref>] [--force]
  tasks update "<key>" [--title ...] [--list <section>] [--due ...|--clear-due] [--notes ...]
  tasks done "<key>"
  tasks delete "<key>" --yes                                     # archive locally first
  calendar add "<summary>" --start 09:00 [--end 10:30|--minutes 60] [--date YYYY-MM-DD [--days N]]
                           [--description ...] [--location ...] [--free] [--marker "focus/one-thing 2026-01-31"]
                           [--recurrence "RRULE:FREQ=WEEKLY;BYDAY=MO,WE"]
  calendar update <event_id> [--summary ...] [--start ...] [--end ...] [--free/--busy] [--approved]
  calendar delete <event_id> [--approved]

Calendar writes refuse to touch an event without a `ravensnest:` marker line unless
--approved is passed, mirroring the calendar ownership rule in CLAUDE.md and /calendar.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

# IANA time zone for "today" and calendar queries, e.g. America/Chicago. Set RAVENSNEST_TZ in .env or the environment.
TZ_NAME = os.environ.get("RAVENSNEST_TZ", "UTC")
TZ = ZoneInfo(TZ_NAME)
TASKS = "https://tasks.googleapis.com/tasks/v1"
CALENDAR = "https://www.googleapis.com/calendar/v3/calendars"
REPO = Path(__file__).resolve().parents[2]
TODO = REPO / "content/tasks/todo.md"
STATE = REPO / "content/tasks/.sync_state.json"
# Account: USER_GOOGLE_EMAIL (set in the MCP server config), else the Tasks account recorded in the sync state.
EMAIL = os.environ.get("USER_GOOGLE_EMAIL") or (json.loads(STATE.read_text()).get("email") if STATE.exists() else None)
SECTIONS = ["Today", "Urgent", "Active", "Backlog", "Learning", "Blocked"]


def cred_path():
    if not EMAIL:
        sys.exit("no Google account: set USER_GOOGLE_EMAIL or run /sync to record one in content/tasks/.sync_state.json")
    base = Path(os.environ.get("WORKSPACE_MCP_CREDENTIALS_DIR", Path.home() / ".google_workspace_mcp/credentials"))
    return base / f"{EMAIL}.json"


def access_token():
    c = json.loads(cred_path().read_text())
    r = requests.post(c["token_uri"], data={
        "client_id": c["client_id"], "client_secret": c["client_secret"],
        "refresh_token": c["refresh_token"], "grant_type": "refresh_token"}, timeout=30)
    if r.status_code != 200:
        sys.exit(f"token refresh failed: HTTP {r.status_code} {r.json().get('error', '')}")
    return r.json()["access_token"], c.get("scopes") or []


class Google:
    def __init__(self):
        self.token, self.scopes = access_token()

    def get(self, url, **params):
        items, token = [], None
        while True:
            if token:
                params["pageToken"] = token
            r = requests.get(url, params=params, headers={"Authorization": f"Bearer {self.token}"}, timeout=30)
            if r.status_code != 200:
                msg = r.json().get("error", {}).get("message", r.text[:200])
                raise RuntimeError(f"HTTP {r.status_code} on {url}: {msg}")
            d = r.json()
            items.extend(d.get("items", []))
            token = d.get("nextPageToken")
            if not token:
                return items

    def req(self, method, url, params=None, body=None):
        r = requests.request(method, url, params=params or {}, json=body,
                             headers={"Authorization": f"Bearer {self.token}"}, timeout=30)
        if r.status_code >= 300:
            try:
                msg = r.json().get("error", {}).get("message", r.text[:200])
            except ValueError:
                msg = r.text[:200]
            raise RuntimeError(f"HTTP {r.status_code} on {method} {url}: {msg}")
        return r.json() if r.content and r.headers.get("content-type", "").startswith("application/json") else {}


# ---------------------------------------------------------------- tasks

def parse_todo():
    """Section -> list of task titles, in file order. Title = first **bold** span of a top-level bullet."""
    out, section = {s: [] for s in SECTIONS}, None
    for line in TODO.read_text().splitlines():
        m = re.match(r"^## (\w+)", line)
        if m:
            section = m.group(1) if m.group(1) in SECTIONS else None
            continue
        if section and line.startswith("- **"):
            t = re.match(r"^- \*\*(.+?)\*\*", line)
            if t:
                out[section].append(t.group(1).strip())
    return out


def pull_tasks(g, state):
    lists = state["lists"]
    google = {}
    for name in SECTIONS:
        lid = lists.get(name)
        if not lid:
            continue
        for t in g.get(f"https://tasks.googleapis.com/tasks/v1/lists/{lid}/tasks",
                       showCompleted="true", showHidden="true", maxResults=100):
            if t.get("deleted"):
                continue
            google[t["id"]] = {"title": (t.get("title") or "").strip(), "list": name,
                               "status": t.get("status"), "due": (t.get("due") or "")[:10] or None,
                               "notes": t.get("notes") or "", "updated": t.get("updated"),
                               "completed": (t.get("completed") or "")[:10] or None}
    return google


def check(g, state):
    local = parse_todo()
    google = pull_tasks(g, state)
    mapped = state.get("tasks", {})
    by_gid_key = {v["google_id"]: k for k, v in mapped.items() if v.get("google_id")}
    local_where = {}
    for sec, titles in local.items():
        for t in titles:
            local_where.setdefault(t, []).append(sec)
    open_by_title = {}
    for gid, t in google.items():
        if t["status"] != "completed":
            open_by_title.setdefault((t["title"], t["list"]), []).append(gid)

    rep = {k: [] for k in ["in_sync", "moved_in_google", "local_section_differs", "completed_in_google",
                           "mapping_missing_in_google", "open_in_google_not_in_todo", "adoptable", "google_only", "local_only",
                           "duplicate_titles_in_google", "local_title_in_two_sections"]}
    for key, m in mapped.items():
        gid = m.get("google_id")
        gt = google.get(gid)
        secs = local_where.get(key, [])
        if gt is None:
            rep["mapping_missing_in_google"].append({"key": key, "google_id": gid, "local": secs})
        elif gt["status"] == "completed":
            rep["completed_in_google"].append({"key": key, "completed": gt["completed"], "still_local": secs})
        elif gt["list"] != m.get("list"):
            rep["moved_in_google"].append({"key": key, "state_list": m.get("list"), "google_list": gt["list"], "local": secs})
        elif secs and gt["list"] not in secs:
            rep["local_section_differs"].append({"key": key, "google_list": gt["list"], "local": secs})
        elif not secs:
            rep["open_in_google_not_in_todo"].append({"key": key, "google_id": gid, "google_list": gt["list"]})
        else:
            rep["in_sync"].append(key)
    for (title, lst), gids in open_by_title.items():
        if len(gids) > 1:
            rep["duplicate_titles_in_google"].append({"title": title, "list": lst, "google_ids": gids})
        unmapped = [x for x in gids if x not in by_gid_key]
        if not unmapped:
            continue
        if title in mapped:
            continue
        if lst in local_where.get(title, []) and len(gids) == 1:
            rep["adoptable"].append({"key": title, "google_id": gids[0], "list": lst})
        elif len(gids) == 1:
            rep["google_only"].append({"title": title, "list": lst, "google_id": gids[0],
                                       "local_sections": local_where.get(title, [])})
    for title, secs in local_where.items():
        if len(secs) > 1:
            rep["local_title_in_two_sections"].append({"title": title, "sections": secs})
        if title not in mapped and not any(title == a["key"] for a in rep["adoptable"]):
            if not any(t["title"] == title and t["status"] != "completed" for t in google.values()):
                rep["local_only"].append({"title": title, "sections": secs})
    return rep, google


def cmd_tasks(args):
    if not STATE.exists():
        sys.exit(f"no task sync state yet: run /sync once to create {STATE.relative_to(REPO)}")
    state = json.loads(STATE.read_text())
    g = Google()
    rep, google = check(g, state)
    if args.action == "check":
        summary = {k: (len(v) if isinstance(v, list) else v) for k, v in rep.items()}
        print(json.dumps({"summary": summary, **{k: v for k, v in rep.items() if k != "in_sync"}},
                         indent=1, ensure_ascii=False))
        return
    # adopt: only exact, unique title + same list matches; never touches Google
    fresh = json.loads(STATE.read_text())  # re-read: the file is shared mutable state
    n = 0
    for a in rep["adoptable"]:
        if a["key"] in fresh["tasks"]:
            continue
        gt = google[a["google_id"]]
        fresh["tasks"][a["key"]] = {"google_id": a["google_id"], "list": a["list"],
                                    "adopted": dt.date.today().isoformat(),
                                    "last_synced": {"title": gt["title"], "section": gt["list"], "due": gt["due"]}}
        n += 1
    STATE.write_text(json.dumps(fresh, indent=2, ensure_ascii=False) + "\n")
    print(f"adopted {n} mapping(s)")


# ---------------------------------------------------------------- calendar

def cmd_calendar(args):
    g = Google()
    day = dt.date.fromisoformat(args.date) if args.date else dt.datetime.now(TZ).date()
    start = dt.datetime.combine(day, dt.time(), TZ)
    end = start + dt.timedelta(days=args.days)
    evs = g.get(f"https://www.googleapis.com/calendar/v3/calendars/{args.calendar}/events",
                timeMin=start.isoformat(), timeMax=end.isoformat(), singleEvents="true",
                orderBy="startTime", maxResults=250, timeZone=TZ_NAME)
    for e in evs:
        s, f = e.get("start", {}), e.get("end", {})
        when = (f"{s['dateTime'][:16].replace('T', ' ')}–{f['dateTime'][11:16]}" if "dateTime" in s
                else f"{s.get('date')} all day")
        marker = next((l for l in (e.get("description") or "").splitlines() if l.startswith("ravensnest:")), "")
        print((f"{e['id']}  " if args.ids else "") + f"{when}  {e.get('summary', '(no title)')}" + (f"  [{marker}]" if marker else "")
              + ("" if e.get("transparency") != "transparent" else "  (free)"))
    if not evs:
        print("no events")


def cmd_doctor(_):
    p = cred_path()
    print("credential:", p, "exists" if p.exists() else "MISSING")
    g = Google()
    print("scopes:", " ".join(s.rsplit("/", 1)[-1] for s in g.scopes))
    for name, url in [("tasks", "https://tasks.googleapis.com/tasks/v1/users/@me/lists"),
                      ("calendar", "https://www.googleapis.com/calendar/v3/users/me/calendarList")]:
        try:
            print(f"{name}: ok ({len(g.get(url))} lists)")
        except RuntimeError as e:
            print(f"{name}: FAIL — {e}")
    print(f"today ({TZ_NAME}):", dt.datetime.now(TZ).date())


# ---------------------------------------------------------------- tasks: writes

def rfc_due(date_str):
    return f"{date_str}T00:00:00.000Z" if date_str else None


def now_z():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def edit_state(mutate):
    """Re-read, mutate, write: .sync_state.json is shared mutable state (other sessions, the VPS)."""
    s = json.loads(STATE.read_text())
    mutate(s)
    s["last_push"] = now_z()
    STATE.write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n")


def list_id(state, section):
    lid = state.get("lists", {}).get(section)
    if not lid:
        sys.exit(f"no Google list mapped for section {section!r}; run /sync")
    return lid


def resolve(g, state, key):
    """Local task key -> (google_id, section). Mapping first, then a unique open title match."""
    m = state.get("tasks", {}).get(key) or {}
    if m.get("google_id"):
        return m["google_id"], m.get("list")
    hits = []
    for section, lid in state.get("lists", {}).items():
        for t in g.get(f"{TASKS}/lists/{lid}/tasks", showCompleted="false", maxResults=100):
            if not t.get("deleted") and (t.get("title") or "").strip() == key:
                hits.append((t["id"], section))
    if len(hits) == 1:
        return hits[0]
    sys.exit(f"no mapping for {key!r} and {len(hits)} open Google task(s) with that exact title")


def cmd_task_add(args):
    state = json.loads(STATE.read_text())
    g = Google()
    if not args.force:
        dupe = next((t for t in pull_tasks(g, state).values()
                     if t["status"] != "completed" and t["title"] == args.title), None)
        if dupe:
            sys.exit(f"{args.title!r} is already open in Google ({dupe['list']}); pass --force to add anyway")
    body = {"title": args.title}
    if args.notes:
        body["notes"] = args.notes
    if args.due:
        body["due"] = rfc_due(args.due)
    t = g.req("POST", f"{TASKS}/lists/{list_id(state, args.list)}/tasks", body=body)
    key = args.key or args.title
    edit_state(lambda s: s.setdefault("tasks", {}).__setitem__(key, {
        "google_id": t["id"], "list": args.list, "created": dt.date.today().isoformat(),
        "last_synced": {"title": args.title, "section": args.list, "due": args.due,
                        "notes": args.notes or ""}}))
    print(f"created {args.title!r} in {args.list} ({t['id']}); mapped as {key!r}")


def cmd_task_update(args):
    state = json.loads(STATE.read_text())
    g = Google()
    gid, section = resolve(g, state, args.key)
    lid = list_id(state, section)
    moved = None
    if args.list and args.list != section:
        dest = list_id(state, args.list)
        # `destinationTasklist` is the cross-list move parameter; `destinationList` is accepted
        # and silently ignored, so confirm from the response instead of trusting the 200.
        r = g.req("POST", f"{TASKS}/lists/{lid}/tasks/{gid}/move", params={"destinationTasklist": dest})
        landed = r.get("selfLink", "").split("/lists/")[-1].split("/")[0]
        if landed != dest:
            sys.exit(f"move to {args.list} did not take: task is still in list {landed}; mapping left untouched")
        lid, section, moved = dest, args.list, args.list
    if args.clear_due:
        t = g.req("GET", f"{TASKS}/lists/{lid}/tasks/{gid}")
        t.pop("due", None)
        if args.title:
            t["title"] = args.title
        if args.notes is not None:
            t["notes"] = args.notes
        g.req("PUT", f"{TASKS}/lists/{lid}/tasks/{gid}", body=t)
    else:
        body = {}
        if args.title:
            body["title"] = args.title
        if args.notes is not None:
            body["notes"] = args.notes
        if args.due:
            body["due"] = rfc_due(args.due)
        if body:
            g.req("PATCH", f"{TASKS}/lists/{lid}/tasks/{gid}", body=body)
    new_key = args.title or args.key

    def mutate(s):
        m = s.setdefault("tasks", {}).pop(args.key, {"google_id": gid})
        m["list"] = section
        snap = m.setdefault("last_synced", {})
        snap.update({"title": new_key, "section": section})
        if args.due or args.clear_due:
            snap["due"] = None if args.clear_due else args.due
        if args.notes is not None:
            snap["notes"] = args.notes
        s["tasks"][new_key] = m
    edit_state(mutate)
    print(f"updated {args.key!r}" + (f" -> {new_key!r}" if new_key != args.key else "")
          + (f", moved to {moved}" if moved else "") + f" ({gid})")


def cmd_task_done(args):
    state = json.loads(STATE.read_text())
    g = Google()
    gid, section = resolve(g, state, args.key)
    g.req("PATCH", f"{TASKS}/lists/{list_id(state, section)}/tasks/{gid}",
          body={"status": "completed"})
    edit_state(lambda s: None)
    print(f"completed {args.key!r} in {section} ({gid})")
    print("local side is yours: archive it in content/tasks/archive/YYYY.md and drop it from todo.md")


def cmd_task_delete(args):
    if not args.yes:
        sys.exit("refusing: deletion needs --yes, and the task must be archived locally first")
    state = json.loads(STATE.read_text())
    g = Google()
    gid, section = resolve(g, state, args.key)
    g.req("DELETE", f"{TASKS}/lists/{list_id(state, section)}/tasks/{gid}")
    edit_state(lambda s: s.get("tasks", {}).pop(args.key, None))
    print(f"deleted {args.key!r} from {section} ({gid}); mapping removed")


# ---------------------------------------------------------------- calendar: writes

def parse_when(value):
    """'YYYY-MM-DDTHH:MM', with or without offset, or bare 'HH:MM' for today -> aware datetime."""
    v = value.strip()
    if "T" not in v and len(v) <= 5:
        v = f"{dt.datetime.now(TZ).date().isoformat()}T{v}"
    d = dt.datetime.fromisoformat(v)
    return d if d.tzinfo else d.replace(tzinfo=TZ)


def marker_of(ev):
    return next((l for l in (ev.get("description") or "").splitlines()
                 if l.startswith("ravensnest:")), None)


def owned_event(g, args):
    ev = g.req("GET", f"{CALENDAR}/{args.calendar}/events/{args.event_id}")
    if not marker_of(ev) and not args.approved:
        sys.exit(f"{ev.get('summary')!r} has no `ravensnest:` marker — it is the user's own event. "
                 "Get their go for this event, then pass --approved.")
    return ev


def cmd_calendar_add(args):
    g = Google()
    marker = f"ravensnest: {args.marker or 'added ' + dt.datetime.now(TZ).date().isoformat()}"
    body = {"summary": args.summary, "visibility": "private",
            "description": (args.description + "\n\n" if args.description else "") + marker}
    if args.date:
        body["start"] = {"date": args.date}
        body["end"] = {"date": (dt.date.fromisoformat(args.date) + dt.timedelta(days=args.days)).isoformat()}
    else:
        if not args.start:
            sys.exit("need --start (or --date for an all-day event)")
        s = parse_when(args.start)
        e = parse_when(args.end) if args.end else s + dt.timedelta(minutes=args.minutes)
        body["start"] = {"dateTime": s.isoformat(), "timeZone": TZ_NAME}
        body["end"] = {"dateTime": e.isoformat(), "timeZone": TZ_NAME}
    if args.location:
        body["location"] = args.location
    if args.free:
        body["transparency"] = "transparent"
    if args.recurrence:
        body["recurrence"] = [args.recurrence]
    ev = g.req("POST", f"{CALENDAR}/{args.calendar}/events", params={"sendUpdates": "none"}, body=body)
    print(f"created {ev['id']}  {ev.get('summary')}  "
          f"{ev['start'].get('dateTime', ev['start'].get('date'))}  [{marker}]")


def cmd_calendar_update(args):
    g = Google()
    ev = owned_event(g, args)
    body = {}
    if args.summary:
        body["summary"] = args.summary
    if args.description is not None:
        keep = marker_of(ev)
        body["description"] = args.description + (f"\n\n{keep}" if keep and keep not in args.description else "")
    if args.location is not None:
        body["location"] = args.location
    if args.start:
        s = parse_when(args.start)
        body["start"] = {"dateTime": s.isoformat(), "timeZone": TZ_NAME}
        if not args.end:
            old = ev.get("start", {}).get("dateTime"), ev.get("end", {}).get("dateTime")
            if all(old):
                span = dt.datetime.fromisoformat(old[1]) - dt.datetime.fromisoformat(old[0])
                body["end"] = {"dateTime": (s + span).isoformat(), "timeZone": TZ_NAME}
    if args.end:
        body["end"] = {"dateTime": parse_when(args.end).isoformat(), "timeZone": TZ_NAME}
    if args.free is not None:
        body["transparency"] = "transparent" if args.free else "opaque"
    if args.recurrence:
        body["recurrence"] = [args.recurrence]
    if not body:
        sys.exit("nothing to update")
    out = g.req("PATCH", f"{CALENDAR}/{args.calendar}/events/{args.event_id}",
                params={"sendUpdates": "none"}, body=body)
    print(f"updated {out['id']}  {out.get('summary')}  "
          f"{out['start'].get('dateTime', out['start'].get('date'))}")


def cmd_calendar_delete(args):
    g = Google()
    ev = owned_event(g, args)
    g.req("DELETE", f"{CALENDAR}/{args.calendar}/events/{args.event_id}", params={"sendUpdates": "none"})
    print(f"deleted {args.event_id}  {ev.get('summary')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("tasks").add_subparsers(dest="action", required=True)
    t.add_parser("check")
    t.add_parser("adopt")
    ta = t.add_parser("add")
    ta.add_argument("title")
    ta.add_argument("--list", default="Active", choices=SECTIONS)
    ta.add_argument("--due", help="YYYY-MM-DD")
    ta.add_argument("--notes")
    ta.add_argument("--key", help="sync-state key when it differs from the title (a task ref)")
    ta.add_argument("--force", action="store_true", help="add even if an open task has the same title")
    tu = t.add_parser("update")
    tu.add_argument("key")
    tu.add_argument("--title")
    tu.add_argument("--list", choices=SECTIONS, help="move to this section (keeps the Google id)")
    tu.add_argument("--due")
    tu.add_argument("--clear-due", action="store_true")
    tu.add_argument("--notes")
    t.add_parser("done").add_argument("key")
    td = t.add_parser("delete")
    td.add_argument("key")
    td.add_argument("--yes", action="store_true", help="required; archive the task locally first")

    c = sub.add_parser("calendar")
    c.add_argument("--date", help="YYYY-MM-DD, default today")
    c.add_argument("--days", type=int, default=1)
    c.add_argument("--calendar", default="primary")
    c.add_argument("--ids", action="store_true", help="print event ids (needed for update/delete)")
    cw = c.add_subparsers(dest="action")
    for name in ("add", "update", "delete"):
        w = cw.add_parser(name)
        w.add_argument("summary" if name == "add" else "event_id")
        w.add_argument("--calendar", default="primary")
        if name != "delete":
            w.add_argument("--start", help="HH:MM (today) or YYYY-MM-DDTHH:MM")
            w.add_argument("--end")
            w.add_argument("--location")
            w.add_argument("--recurrence", help='e.g. "RRULE:FREQ=WEEKLY;BYDAY=MO,WE"')
        if name == "add":
            w.add_argument("--minutes", type=int, default=60, help="duration when --end is absent")
            w.add_argument("--date", help="all-day event on this date")
            w.add_argument("--days", type=int, default=1, help="all-day span")
            w.add_argument("--description")
            w.add_argument("--free", action="store_true")
            w.add_argument("--marker", help="text after `ravensnest:`; default `added <today>`")
        else:
            w.add_argument("--approved", action="store_true",
                           help="the user gave their go for this specific unmarked event")
        if name == "update":
            w.add_argument("--summary", dest="summary_new")
            w.add_argument("--description")
            w.add_argument("--free", dest="free", action="store_true", default=None)
            w.add_argument("--busy", dest="free", action="store_false")

    sub.add_parser("doctor")
    a = ap.parse_args()
    if a.cmd == "calendar" and getattr(a, "action", None) == "update":
        a.summary = a.summary_new
    handlers = {
        ("tasks", "check"): cmd_tasks, ("tasks", "adopt"): cmd_tasks,
        ("tasks", "add"): cmd_task_add, ("tasks", "update"): cmd_task_update,
        ("tasks", "done"): cmd_task_done, ("tasks", "delete"): cmd_task_delete,
        ("calendar", None): cmd_calendar, ("calendar", "add"): cmd_calendar_add,
        ("calendar", "update"): cmd_calendar_update, ("calendar", "delete"): cmd_calendar_delete,
        ("doctor", None): cmd_doctor,
    }
    handlers[(a.cmd, getattr(a, "action", None))](a)


if __name__ == "__main__":
    main()
