---
name: calendar
description: "Read and write the user's Google Calendar through workspace-mcp: schedule questions ('what's on today', 'am I free Thursday'), the standing habit rhythm, day planning with focus and task blocks, closing the day, and 'put X on my calendar'. Use for /calendar, scheduling or moving events, the calendar steps of /morning and /evening, after content/tasks/calendar_rhythm.md changes, and — unprompted, same turn — whenever an update changes the shape of today: a meeting mentioned in passing ('call with X around 3'), a block already done or skipped, a habit taken off-plan, or a stated intent for the next hours."
---

# Calendar

Google Calendar is the source of truth for time. The repo holds **no mirror**: read events live, write them live, and never copy event lists into repo files. What the calendar shows can inform a briefing, a pattern flag, or a question; it is not itself a fact about what happened (a scheduled meeting may not have taken place).

## Connection

- Server `workspace-mcp` (`--permissions tasks:full calendar:full gmail:readonly`), account = the Tasks account (`email` in `content/tasks/.sync_state.json`; `USER_GOOGLE_EMAIL` pins it in the server config) — the same account and credential as Google Tasks. Pass it as `user_google_email` on every call; never substitute another address that appears elsewhere in session context, which has no cached credential and starts a browser flow that cannot finish headless.
- Tools: `list_calendars`, `get_events`, `manage_event`, `query_freebusy`. Codex reaches the same server through `.claude/tools/launch_workspace_mcp.sh` (registered with `codex mcp add`; see `SETUP.md`).
- **The user's time zone, always explicit.** It is the IANA name in `RAVENSNEST_TZ` (for example `America/Chicago`); if unset, ask once and suggest recording it in `.env`. Pass it as `timezone` on every create/update, and write times as local RFC 3339 with offset (`YYYY-MM-DDT09:00:00+02:00`). Compute "today" with `TZ=$RAVENSNEST_TZ date +%F`, never from the machine clock: a remote host often runs UTC, and after local midnight UTC can still be on the previous day.
- If the tools are absent or a call fails: say "the calendar tools did not register" or quote the error, skip the calendar step, and carry on with the rest of the workflow. There is no pending queue for calendar writes — a day plan is worthless tomorrow. Reads and writes both still work through `python3 .claude/tools/google_workspace.py calendar [--ids] [add|update|delete]` — the path in any session where the MCP tools did not register. It writes the `ravensnest:` marker on every event it creates and refuses to update or delete an unmarked one without `--approved`, so the ownership rule below holds there too.

## Ownership — the one hard rule

Argus writes into the **primary** calendar, next to the user's own appointments. An event is **Argus-owned** only if its description contains a marker line starting `ravensnest:`. Argus may update or delete owned events on its own judgment within the workflows below. Everything else — events the user or other people created, invitations, other calendars — is read-only: propose the change and act only when they say so for that event.

Marker lines, always the last line of the description:

| Marker | Event |
|---|---|
| `ravensnest: rhythm/<id>` | Standing series from `content/tasks/calendar_rhythm.md` |
| `ravensnest: flex/<id> YYYY-MM-DD` | A flexible habit placed for one day (e.g. a walk) |
| `ravensnest: focus/one-thing YYYY-MM-DD` | The day's one thing |
| `ravensnest: block/<task-key> YYYY-MM-DD` | A time block for a `todo.md` task; `<task-key>` is its `.sync_state.json` key (the `ref` if present, else the title) |
| `ravensnest: added YYYY-MM-DD` | An event the user explicitly asked Argus to create |
| `ravensnest: learning/<task-key> YYYY-MM-DD` | A dedicated block for a Learning-list task (`/morning` step 8d, `/weekly-review`); the optional chat bot opens the session when it starts |

Defaults on every Argus event: no attendees, `send_updates: "none"`, `visibility: "private"`. Busy/free: rhythm per its `busy` field, focus blocks busy, task and flex blocks free (`transparency: "transparent"`). Ask before adding attendees or sending anything to anyone.

A learning block may also carry a line `brutus: /<mode> <args>` above the marker to override the session the chat bot starts; without it the bot starts the task's own session. The bot polls today's events, opens the session at the start, waits if the user is mid-chat (`/block` starts it early), and asks once if the block passed unused.

Find owned events with `get_events` and `query: "ravensnest"` over the relevant window; for series masters add `single_events: false, detailed: true`. Check the marker line in the returned description before touching an event — a keyword hit alone is not proof.

## Modes

### read — what's on

`get_events` on `primary` for the window (today: local midnight to midnight; "this week": today + 7 days), `detailed: true` when descriptions or attendees matter. Page with `page_token` until done. Present as a compact timeline, owned blocks visually separate from real appointments. Other calendars from `list_calendars` are read only when the user asks for them.

### rhythm — reconcile the standing series

Run after `calendar_rhythm.md` changes, or when `/morning` finds a standing series missing.

1. Parse the definitions. Only `status: active` entries with concrete times are created; `proposed` and `?` times are listed back as waiting.
2. Fetch masters: `get_events` with `query: "ravensnest rhythm"`, `single_events: false`, `detailed: true`, no `time_min`.
3. Per active definition: none found → create with `recurrence: ["RRULE:FREQ=WEEKLY;BYDAY=<days>"]` (`daily` → `FREQ=DAILY`), starting on the next matching date, description = Details + blank line + marker. Found but different (time, days, title, details, busy) → `update` the **master** event id. Duplicate masters → report, don't delete.
4. `status: retired` → update the master's RRULE with `UNTIL=<retirement date>T235959Z`. Never delete a series; past instances are the record.
5. Report created / updated / retired / waiting.

Edits the user makes to single instances in the Google Calendar app (moved one morning, deleted one walk) are their decisions: never "repair" an instance back to the series.

### plan — fill today (called by `/morning` after the one thing is set)

1. Read today's events (all of primary).
2. **Standing series check.** Today's rhythm instances should be present. A missing instance while the series master exists is a deliberate deletion — respect it. A missing master → run *rhythm* for that entry.
3. **Adjust today's routine instance** only from what the user said in the check-in: a cut version ("short morning") → update the instance title (`Morning routine (Short)`) and end time. Update the *instance* id, not the master.
4. **Free gaps** inside the day window in `calendar_rhythm.md` (09:00–18:00 unless it says otherwise), after busy events, with 10-minute buffers around real appointments. Events marked free (transparent) don't block.
5. **Place, in order, stopping when two thirds of the free time is used:**
   - The one thing — `Focus: <one thing>`, 90 min by default or what the task clearly needs, in the earliest large gap.
   - Today tasks from `todo.md`, urgent first, due today before later; 30 or 60 min by the size of the `Next:` step; title `<task title>`; one block per task. Tasks that don't fit stay unscheduled and are named in the briefing.
   - Flexible habits for today (e.g. a walk: its duration inside its window, preferably in a gap between focus work).
6. **Idempotent.** Before creating, fetch today's owned events. A block whose marker already exists for today is updated or left, never duplicated. A block for a task no longer in Today is deleted.
7. Return the resulting timeline for the briefing.

A plan is a proposal on the calendar, not a contract: the user moves things in the app, and the next run respects the new times of existing owned blocks (update content, keep their times).

### reslot — mid-day re-plan (any update that changes the shape of the day)

Runs **the same turn**, unprompted, whenever the user reports something that moves today's hours: a new or moved meeting, a block already done or skipped, a habit that happened off-plan, a task finished or newly added with a time cost, a change of intent ("I'll do X until the call"). They do not have to ask for it; "update the calendar" is not a separate request from "here's what's going on."

1. Read today's events — **all** of primary, not just owned ones, or you will plan on top of a real appointment. A second `query: "ravensnest"` pass with `detailed: true` gets the markers.
2. Reconcile against what was just said, owned events only:
   - **Named but not on the calendar** → create it (`ravensnest: added <date>`). A meeting mentioned in passing is still a meeting; a stated time like "around 3" is good enough, default 60 min, and say back what you assumed.
   - **Already happened, off-plan** → delete the stale placeholder. A walk taken at noon means the afternoon walk block is fiction.
   - **Now conflicting** → move the owned block, never the real appointment. Keep the day's declared order.
   - **Done** → leave it (the `close` mode handles it in the evening); mark with ✅ in the title only if it is a rhythm instance.
3. Keep the user's stated sequencing. If they say they want the prep done before the call, the prep block ends before the call starts.
4. Report the resulting changes in one or two lines — created, moved, deleted — not a full timeline unless asked.

Never infer an event from a task alone. A task with no stated time gets a block only inside a `plan` run, not here.

### close — end the day (called by `/evening` in its Today review)

For today's owned block events (`ravensnest: block/<task-key> YYYY-MM-DD`) whose task was not marked done: delete them — the `EOD: not done` line in `todo.md` is the record. Done tasks keep their block. A `focus/one-thing` event stays if the one thing was done and is deleted otherwise. Rhythm and flex events stay untouched. Then read tomorrow's events so `/evening` can name fixed commitments alongside tomorrow's top 3.

### add — "put X on my calendar"

Create exactly what was asked in primary, with the `ravensnest: added` marker, and confirm back the date, time and zone. Ambiguous time ("Thursday afternoon") → ask one question, or pick the free slot and say so. Changing or deleting an event the user did not ask Argus to create needs their explicit go for that event.

## Signals

Calendar content can point at things the library should know — a meeting with a person who has a file, a trip, a doctor's appointment. Surface them as questions or briefing lines ("Calendar shows lunch with Alex today — want it logged afterward?"). Do not update `last_contact`, history or tracking from a calendar entry alone; wait for the user to confirm it happened.
