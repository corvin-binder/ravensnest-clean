---
name: calendar
description: "Read and write the user's Google Calendar: schedule questions, day planning, habit rhythm, tracked work time. Also unprompted whenever an update changes the shape of today."
---

# Calendar

Google Calendar is the source of truth for time. The repo holds **no mirror**: read events live, write them live, and never copy event lists into repo files. What the calendar shows can inform a briefing, a pattern flag, or a question; it is not itself a fact about what happened (a scheduled meeting may not have taken place).

## Connection

- Server `workspace-mcp` (`--permissions tasks:full calendar:full gmail:readonly`), account = the Tasks account (`email` in `content/tasks/.sync_state.json`; `USER_GOOGLE_EMAIL` pins it in the server config) — the same account and credential as Google Tasks. Pass it as `user_google_email` on every call; never substitute another address that appears elsewhere in session context (a work address, for example), which has no credential and starts a browser flow that cannot finish headless.
- Tools: `list_calendars`, `get_events`, `manage_event`, `query_freebusy`. Codex reaches the same server through `.claude/tools/launch_workspace_mcp.sh` (registered with `codex mcp add`; see `SETUP.md`).
- **The user's time zone, always explicit.** It is the IANA name in `RAVENSNEST_TZ` (for example `America/Chicago`); if unset, ask once and suggest recording it in `.env`. Pass it as `timezone` on every create/update, and write times as local RFC 3339 with offset (`YYYY-MM-DDT09:00:00-06:00`). Compute "today" with `TZ=$RAVENSNEST_TZ date +%F`, never from the machine clock: a remote host often runs UTC, and after local midnight UTC can still be on the previous day.
- If the tools are absent or a call fails: say "the calendar tools did not register" or quote the error, skip the calendar step, and carry on with the rest of the workflow. There is no pending queue for calendar writes — a day plan is worthless tomorrow. Reads and writes both still work through `python3 .claude/tools/google_workspace.py calendar [--ids] [add|update|delete]` — the path in any session where the MCP tools did not register. It writes the `ravensnest:` marker on every event it creates and refuses to update or delete an unmarked one without `--approved`, so the ownership rule below holds there too.

## Ownership — the one hard rule

Argus writes into the **primary** calendar, next to the user's own appointments, and work blocks into the work calendar if one is set up (§Work calendar). An event is **Argus-owned** only if its description contains a marker line starting `ravensnest:`. Argus may update or delete owned events on its own judgment within the workflows below. Everything else — events the user or other people created, invitations, other calendars — is read-only: propose the change and act only when they say so for that event.

Marker lines, always the last line of the description:

| Marker | Event |
|---|---|
| `ravensnest: rhythm/<id>` | Standing series from `content/tasks/calendar_rhythm.md` |
| `ravensnest: flex/<id> YYYY-MM-DD` | A flexible habit placed for one day (e.g. a walk) |
| `ravensnest: focus/one-thing YYYY-MM-DD` | The day's one thing |
| `ravensnest: block/<task-key> YYYY-MM-DD` | A time block for a task from the task list; `<task-key>` is its `.sync_state.json` key (the `ref` if present, else the title) |
| `ravensnest: added YYYY-MM-DD` | An event the user explicitly asked Argus to create |
| `ravensnest: time/YYYY-MM-DD` | Tracked work time on the work calendar: what the user actually worked, to be imported into the time tracker (§Tracked time) |
| `ravensnest: learning/<task-key> YYYY-MM-DD` | A dedicated block for a Learning-list task (`/morning` step 8d, `/weekly-review`); with the optional bots, the daily check-in bot (Cronos) pings the user at its start |

Defaults on every Argus event: no attendees, `send_updates: "none"`, `visibility: "private"`. Busy/free: rhythm per its `busy` field, focus blocks busy, task and flex blocks free (`transparency: "transparent"`). Ask before adding attendees or sending anything to anyone.

No bot reads the calendar for learning blocks, so a learning block starts nothing by itself: whoever places it also schedules a reminder for its start when the bots run (`/morning` §8d), and the user starts the session themselves with the command from the task's Next — at the desk, or in the steward's chat if the library keeps a steward (`_steward/` exists).

Find owned events with `get_events` and `query: "ravensnest"` over the relevant window, on primary and the work calendar; for series masters add `single_events: false, detailed: true`. Check the marker line in the returned description before touching an event — a keyword hit alone is not proof.

## Work calendar

Optional. If the user tracks paid work, a work calendar is listed in `content/tasks/calendar_rhythm.md` (**Work calendar**, with its calendar id), shared with the Tasks account with edit rights, so the same credential reaches it: pass its id as `calendar_id` (MCP) or `--calendar` (`google_workspace.py`). Work blocks are written **there instead of primary**: `focus/one-thing` and `block/<task-key>` events whose task belongs to that employer's project (`project:` in the task files), and `added` events the user calls work. Rhythm, flex, learning and personal blocks stay on primary. Same markers, same ownership rule: Argus owns only marked events on it, and colleagues' invitations there are read-only. Every mode that reads today (`plan`, `reslot`, `close`, finding owned events) reads **both** calendars, since work meetings live on the work one and a gap is only free if it is free on both. Without a work calendar, everything below that names it is skipped.

### Tracked time

The work calendar is also the timesheet: the user imports its events into the employer's time tracker (Toggl or similar), so by the end of each workday it must show **exactly the hours they worked, once each, with tracker-ready titles**. The employer's rules (description style, which project and task, what is not billable) live in an operations file in the project that names the work calendar (for example `content/projects/<slug>/operations/operations_<slug>.md` §Time tracking). Read it before writing the first entry of a session.

- **When the user reports work, write it the same turn** (desk or chat bot; a fast-tier run may do it, it is mechanics). One `time/<date>` event per block of one kind of work, at the real times. Title in the house style from the operations file. Description: one line saying what was done, then `Tracker: <project> / <task>`, then the marker. Busy, private, no attendees.
- **Times come from the user, never from inference** (the automatic timesheet below takes them from the work log instead, and the user reviews them). A stated time or duration ("10 till 12", "about two hours after lunch") is enough: place it and say back what you assumed. An unstated one gets a question, not a guess; a block with no time stays off the calendar and is named at the close. Never pad and never round up. When the user asks for a day to be reconstructed from agent sessions, the session record is the source, read generously: a stretch in which they run agent work counts whole as a work period even with side prompts to other agents, the way an office day would, so set block boundaries around the active stretches with time before and after, then show them the result.
- **Which work went into which block is your judgment, not a question.** The user narrates the day roughly in order, so spread the activities across the stated blocks in that order (the first thing into the first block, the middle ones into the middle, the last one into the last) and weight by what each plausibly took. Something done throughout the day goes into every block's description. Title each block by the deliverable it advanced, in the house style: the work product, never the process (reading chats, filing meeting notes, answering questions folds into the description of the block it served) and write the events straight away; say the split back in one line so the user can correct it, rather than asking first. The block *boundaries* still come from the user.
- **Planned blocks are not tracked time.** A `focus/one-thing` or `block/<task-key>` event on the work calendar is a plan. When the user reports the work done, delete the plan block and create the `time/<date>` event at the actual times (the update path keeps the old marker, so don't convert in place).
- **Meeting invites already on the calendar are imported directly** when the title says what the meeting was and the user attended at the invited time: write nothing. Write a `time/<date>` event for a meeting only when the invite's title is not descriptive ("Alex / Sam", "Sync"), or when the time actually spent differs from the invite. That event is then imported *instead of* the invite, so say so in the import list. Meetings that are not billable under the employer's rules (optional, social, a group meeting only attended) get no event and are left out of the list.
- **No double cover.** Two items to import must never overlap: a `time/<date>` event that overlaps an invite to be imported means one of them comes out of the list (or the `time/<date>` event is deleted if it only restated the invite).
- **Workday close** (the `close` mode, the workday-close checklist reply, or "today's time-tracker blocks"): read today's work calendar and the day's `daily_logs/` entries, fix what is missing or doubled, then send the **import list**: per item, time, title, tracker project, and whether it is an own entry or an invite to import, then the day's total. Gaps between worked blocks are named and asked about, never filled.
- The calendar is the record: no timesheet files in the repo and no copy of the list beyond the reply.

### Automatic timesheet (evening)

Optional, with the droplet bots and a work calendar. Every evening (22:00 by default) the daily check-in bot (Cronos) runs this on the droplet as a standing turn in `.claude/tools/telegram_daily.py`: the work since the last logged session goes onto the work calendar from the desk's work log and the result goes to the user the same evening, while they still remember the day. Work after a run (a late-night session) is picked up by the next evening's run and entered at the time it happened. Silence means the entries stand; a reply corrects them. Here the times come from the work log, not from the user, and the user reviews them.

1. **Find the window.** It starts where the last logged session ended: read the work calendar for the past seven days (`python3 .claude/tools/google_workspace.py calendar --calendar <work calendar> --date <today-7> --days 8 --ids`) and take the end of the latest `time/<date>` entry that ends before today. Nothing in those seven days: start at today-7 00:00. The window ends now. A period that the previous run already logged stays as it is; only turns after that end are new.
2. **Read the window.** The bot has pulled already.
   - `_log/worklog/<date>/*.jsonl` for every date in the window: one file per desk session and day, a line per turn with start (`prompt`, with folder and the prompt) and end (`stop`). A session's last `stop` may be missing; take its last prompt plus a few minutes. Ignore turns that ended before the window starts.
   - The window's `daily_logs/` entries and desk commits (`git log --since=<window start> --until=now`): what the turns produced, meetings filed, times the user gave.
   - The work calendar from the window's start date through today (the read above covers it): invites, `time/<date>` entries already there, today's `focus/one-thing` and `block/<task-key>` plans.
3. **Pick the work turns.** A turn counts when its prompt or folder is about the engagement in the operations file (its client, workstreams, meetings and work repo). Library, harness, personal and other projects' turns do not, even when they ran in the work folder.
4. **Form generous blocks** (operations file §Time tracking). Turns less than about 45 minutes apart are one work period, with side turns on other things inside it. Start a period 15–30 minutes before its first prompt and end it 15–30 minutes after its last turn, on quarter hours. A longer gap ends the period. Split each period into entries by deliverable, in order.
5. **Titles and projects** per the operations file: the work product, never the process.
6. **Fit with what is there.** A `time/<date>` entry already on the calendar stands; fill only uncovered time, and never start a block before the window does (the generous margin stops at the previous entry's end). Invites are imported directly when the user took part: accepted, or optional with signs of attendance (its notes or transcript filed, a mention in the log); entries never overlap them. A call with filed notes but no invite gets its own entry at the time the notes give. Delete today's `focus/one-thing` and `block/<task-key>` plans on the work calendar.
7. **Write** each entry: `google_workspace.py calendar add --calendar <work calendar> --start HH:MM --end HH:MM --date <date> --description "<one line on what was done>\nTracker: <project / task>" --marker "time/<date> auto" "<title>"`, where `<date>` is the day the work happened, so a late session from last night lands on yesterday.
8. **The message** (your final text, sent as is): one line per item, `HH:MM–HH:MM title`, invites marked `(invite)`, items from an earlier day under that day's date first (they may need adding to an import already done), then the total per day, then any gap inside the workday in one line, then that a reply corrects it and silence means it stands. No work turns and no tracked time: answer `SKIP: no work today`.
9. **Corrections.** The user's reply goes to the same session: move, retitle, add or delete the window's `time/<date>` entries straight away and say back in one line what changed. No answer is approval; never chase it.

## Modes

### read — what's on

`get_events` on `primary` and on the work calendar if there is one (§Work calendar; work meetings live only there) for the window (today: local midnight to midnight; "this week": today + 7 days), `detailed: true` when descriptions or attendees matter. Page with `page_token` until done. Present as one compact timeline, owned blocks visually separate from real appointments. Any further calendar from `list_calendars` is read only when the user asks for it.

### rhythm — reconcile the standing series

Run after `calendar_rhythm.md` changes, or when `/morning` finds a standing series missing.

1. Parse the definitions. Only `status: active` entries with concrete times are created; `proposed` and `?` times are listed back as waiting.
2. Fetch masters: `get_events` with `query: "ravensnest rhythm"`, `single_events: false`, `detailed: true`, no `time_min`.
3. Per active definition: none found → create with `recurrence: ["RRULE:FREQ=WEEKLY;BYDAY=<days>"]` (`daily` → `FREQ=DAILY`), starting on the next matching date, description = Details + blank line + marker. Found but different (time, days, title, details, busy) → `update` the **master** event id. Duplicate masters → report, don't delete.
4. `status: retired` → update the master's RRULE with `UNTIL=<retirement date>T235959Z`. Never delete a series; past instances are the record.
5. Report created / updated / retired / waiting.

Edits the user makes to single instances in the Google Calendar app (moved one morning, deleted one walk) are their decisions: never "repair" an instance back to the series.

### plan — fill today (called by `/morning` after the one thing is set)

1. Read today's events (all of primary and of the work calendar).
2. **Standing series check.** Today's rhythm instances should be present. A missing instance while the series master exists is a deliberate deletion — respect it. A missing master → run *rhythm* for that entry.
3. **Adjust today's routine instance** only from what the user said in the check-in: a cut version ("short morning") → update the instance title (`Morning routine (Short)`) and end time; a rotating routine whose next session differs from the weekday because a day was missed → retitle the instance. Update the *instance* id, not the master.
4. **Free gaps** inside the day window in `calendar_rhythm.md` (09:00–18:00 unless it says otherwise), after busy events, with 10-minute buffers around real appointments. Events marked free (transparent) don't block.
5. **Place, in order, stopping when two thirds of the free time is used:**
   - The one thing, 90 min by default or what the task clearly needs, in the earliest large gap. On the primary calendar the title is `Focus: <one thing>`. On the work calendar every block the user may import into the tracker (the one thing, a task block, a block placed on reslot) carries no `Focus:` or other planning prefix: its title is already the tracker description, in the house style of the employer's operations file (for example `<workstream>: <what the block does>`, such as `Evals: outline evaluation scaffold` or `Reporting: draft run-record schema`). Short, and named by the substance of the work, never by the tooling or overhead around it (the project board, cards, tickets, the tracker itself) and never by the day's theme; when the user says what a block actually holds, retitle it to that.
   - Today tasks from `todo.md`, urgent first, due today before later; 30 or 60 min by the size of the `Next:` step; title `<task title>`; one block per task. Tasks that don't fit stay unscheduled and are named in the briefing.
   - Flexible habits for today (e.g. a walk: its duration inside its window, preferably in a gap between focus work).
6. **Idempotent.** Before creating, fetch today's owned events. A block whose marker already exists for today is updated or left, never duplicated. A block for a task no longer in Today is deleted.
7. Return the resulting timeline for the briefing.

A plan is a proposal on the calendar, not a contract: the user moves things in the app, and the next run respects the new times of existing owned blocks (update content, keep their times).

### reslot — mid-day re-plan (any update that changes the shape of the day)

Runs **the same turn**, unprompted, whenever the user reports something that moves today's hours: a new or moved meeting, a block already done or skipped, a habit that happened off-plan, a task finished or newly added with a time cost, a change of intent ("I'll do X until the call"). They do not have to ask for it; "update the calendar" is not a separate request from "here's what's going on."

1. Read today's events — **all** of primary and the work calendar, not just owned ones, or you will plan on top of a real appointment. A second `query: "ravensnest"` pass with `detailed: true` gets the markers.
2. Reconcile against what was just said, owned events only:
   - **Named but not on the calendar** → create it (`ravensnest: added <date>`). A meeting mentioned in passing is still a meeting; a stated time like "around 3" is good enough, default 60 min, and say back what you assumed.
   - **Already happened, off-plan** → delete the stale placeholder. A walk taken at noon means the afternoon walk block is fiction.
   - **Now conflicting** → move the owned block, never the real appointment. Keep the day's declared order.
   - **Done** → leave it (the `close` mode handles it in the evening); mark with ✅ in the title only if it is a rhythm instance.
3. Keep the user's stated sequencing. If they say they want the prep done before the call, the prep block ends before the call starts.
4. Report the resulting changes in one or two lines — created, moved, deleted — not a full timeline unless asked.

Never infer an event from a task alone. A task with no stated time gets a block only inside a `plan` run, not here.

### close — end the day (called by `/evening` in its Today review)

For today's owned `block/<task-key>` events whose task was not marked done: delete them — the `EOD: not done` line in `todo.md` is the record. Done tasks keep their block. A `focus/one-thing` event stays if the one thing was done and is deleted otherwise. Rhythm and flex events stay untouched. `time/<date>` events are never deleted at the close; they are the record. On a workday with a work calendar, run the §Tracked time close on it. Then read tomorrow's events so `/evening` can name fixed commitments alongside tomorrow's top 3.

### add — "put X on my calendar"

Create exactly what was asked in primary, with the `ravensnest: added` marker, and confirm back the date, time and zone. Ambiguous time ("Thursday afternoon") → ask one question, or pick the free slot and say so. Changing or deleting an event the user did not ask Argus to create needs their explicit go for that event.

## Signals

Calendar content can point at things the library should know — a meeting with a person who has a file, a trip, a doctor's appointment. Surface them as questions or briefing lines ("Calendar shows lunch with Alex today — want it logged afterward?"). Do not update `last_contact`, history or tracking from a calendar entry alone; wait for the user to confirm it happened.
