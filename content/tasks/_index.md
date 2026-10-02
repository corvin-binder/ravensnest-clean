---
title: Tasks Index
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Tasks

Personal task tracking with bidirectional Google Tasks sync, plus the definition of the calendar rhythm. The calendar itself is not mirrored here.

## Files

| File | Purpose |
|------|---------|
| `todo.md` | Live task list — sections map to Google Tasks lists |
| `recurring_tasks.md` | Recurring task definitions with frequency and next-due tracking |
| `calendar_rhythm.md` | Standing habit events and flexible habits for Google Calendar; reconciled by `/calendar rhythm` |
| `.sync_state.json` | Maps local tasks to Google Task IDs (gitignored runtime state; if more than one session or machine syncs, read `last_push` before writing) |
| `notes/` | Optional detailed notes linked from tasks via `[[filename]]` |
| `archive/` | Completed and dropped tasks by year |

## Format

Tasks use a list-based format with inline metadata:

```
- **Task title** [[optional_note_link]]
  due: YYYY-MM-DD | category: work | source: company | urgency: high | ref: T-YYYY-MMDD-NNN
  Next: Concrete next action
```

Project-originated tasks add `source: project` and a `project:` field:

```
- **Task title**
  due: YYYY-MM-DD | category: personal | source: project | urgency: medium | project: speaking
  Next: Concrete next action
```

When a project task is completed: archive it, log the outcome (and any Google Tasks notes) in `content/projects/<slug>/progress_<slug>.md`, then create the next task from `content/projects/<slug>/plan_<slug>.md`.

Before assigning a `due:` date, read `now.md`, the window around it in `todo.md` and the calendar, and ask what a bad outcome on that date would collide with — a medical appointment the day before a deadline, recovery-dependent work before an event that matters. A source that says "in a few days" is not a date.

Projects live in one of three folders — `content/projects/<slug>/` (live), `zz_planned/<slug>/`, `zz_finished/<slug>/`. A `project:` slug in a task resolves to whichever folder holds it. Projects in `zz_planned/` still carry tasks; being planned does not park the task.

### Trigger field (Backlog only)

Backlog items carry a `trigger:` instead of `due:` — a revisit signal, not a deadline:

```
- **Task title**
  category: personal | source: self | urgency: low | trigger: 2027-01-11
  Next: Concrete next action
```

`trigger:` values:

- **A date** (`trigger: YYYY-MM-DD`) — stored as the task's native due date in Google Tasks too, so it surfaces the same way a deadline would. Default to **creation date + 6 months** if nothing more specific applies (the "cool to do someday" items).
- **A condition** (`trigger: when <condition>`) — text only, no native due date. These aren't polled; they get rechecked whenever you or a periodic review touches Backlog.

When a date-based trigger fires (`trigger <= today`), `/sync` flags it in the pull report as a candidate to promote to Active. It does not move automatically.

### Prep field

For high-stakes situations (investor calls, hard conversations, pitches, hires, negotiations, talks), add a `prep:` field:

```
- **Task title**
  due: YYYY-MM-DD | category: ... | source: ... | urgency: ... | prep: needed
  Next: Concrete next action
```

`prep:` values:
- `needed` — `/morning` will surface this 2 days before due, prompting `/prep`
- `done — YYYY-MM-DD` — set after `/prep` runs; not surfaced again
- omit the field if no structured prep is warranted

`/prep [situation]` produces the brief and updates the field.

## Sections → Google Tasks lists

| Section | Criteria | Google Tasks list |
|---------|----------|-------------------|
| **Today** | Committed for today — populated each morning, reviewed each evening, or quick-captured on the phone | Today |
| **Urgent** | Active + high urgency | Urgent |
| **Active** | Active, medium/low urgency | Active |
| **Backlog** | Cool to do, not yet relevant — waiting on a trigger | Backlog |
| **Learning** | A topic for a conversation of its own: a model check, something to learn, discuss or challenge, or a detour a chat threw up | Learning |
| **Blocked** | Cannot proceed — blocker noted | Blocked |

## Status definitions

| Status | Meaning |
|--------|---------|
| Today | Committed for today's working set |
| Urgent | In progress, high urgency — needs action now |
| Active | In progress, no blocker |
| Blocked | Cannot proceed — dependency noted |
| Backlog | Identified, waiting on its trigger |
| Learning | A session to have — no trigger or due date needed |
| Done | Completed — moved to archive |
| Dropped | Cancelled — moved to archive with reason |

## Learning: topics for their own conversation

Learning holds the next sessions, not the study domains (those stay in `projects/learning_queue.md`). **It holds at most five open sessions**, so the list stays a real choice. A new session when five are open goes, in the same task format, under *Queued sessions* in `projects/learning_queue.md` instead; when one finishes, or at `/weekly-review`, the next queued one moves back up (and is pushed to Google). Queued sessions are not in Google Tasks. A task here is one conversation: `<Topic> model check` for a picture to test with `/world-model-test`, or a plain topic title for something to learn (`/teach`), argue (`/cmv`), decide or explore. Its `Next:` names the mode, the question in the user's words, and where the topic came from (the transcript path when a chat threw it up). Conversations detour; every detour worth its own session becomes a Learning task when the chat is ingested — extend an existing task on the same topic rather than adding a second. Learning items carry no `due:` and are not pulled into Today by `/morning` unless the user asks. `python3 .claude/tools/learning_next.py` ranks them for `/morning` (one offer, as a calendar block), `/weekly-review` and the chat bot's `/next`: live decisions, then tensions, then fresh detours from chats, then due retests, then oldest. A task's chat-bot session is its `session:` field if set, else the first backticked command in its `Next:`, else `/world_model_test <title>`; a command the bot has no mode for (`/self-modify recalibrate …`) makes it a desk session, which the bot sends as a reminder instead of opening. A retest carries `trigger: YYYY-MM-DD` and stays hidden until then. A project's ordered steps wait in its plan, and only the current one is a task (`projects/_index.md`, one next task per project); `queue: ordered` still makes the ranker treat such a task as a step, offered after live decisions and before tensions.

High-leverage questions from `content/_questions_library.md` (and tensions from `content/positions/tensions_positions.md`) are Learning tasks too, titled `Q-### <short topic> model check`. The session is the user answering the question out loud; the tester checks the answer for consistency with itself and with their recorded positions and values, and for whether it understood them. In the chat bot, `/world_model_test Q-###` loads the question and the relevant record. Ingesting the session resolves the question (`INTEGRATED <date>` plus a pointer line; the `A:` slot stays theirs) and completes the task.

## Today: daily working set

Today is a small, deliberately curated set of what's committed for the current day:

**Morning (`/morning`, step "Populate Today"):** Move the full contents of Urgent, plus any Active items due today or in the next 1-2 days, into Today. Ad hoc adds during the day go straight into Today too. A task's `urgency`/`category`/etc. fields don't change — only its section.

**Evening (`/evening`, step "Today section review"):** For everything still in Today that wasn't marked done during processing:
- Append a one-line reason (`EOD: not done — ...`) — pull from the voice note if it addresses the item, otherwise note "no reason captured" and let the summary flag it.
- Move it back to its natural home: `urgency: high` → Urgent, otherwise → Active. It doesn't linger in Today overnight.

This means Today should be empty (or near-empty) at the start of most sessions between the evening review and the next morning's populate step — that's expected, not a bug.

## Google Tasks sync

Sync is bidirectional, managed by Argus via MCP (workspace-mcp server).

**Pull (session start):** Google Tasks → todo.md
- Completed tasks → archived locally
- New tasks → added to correct section, enriched from repo context
- Moved tasks → section updated

**Push (after edits):** todo.md → Google Tasks
- New local tasks → created in appropriate list
- Section changes → moved between lists
- Edits → updated in Google

**Recurring tasks:** Managed locally in `recurring_tasks.md`. Argus creates instances in both todo.md and Google Tasks when due.

**Conflict resolution:** If both sides changed, Argus reports and asks the user.

## Google Calendar

Google Calendar (the account's primary calendar) is read and written live through the same workspace-mcp server and credential as Tasks; the repo keeps no copy of events. `/morning` reads today and tomorrow and places the one thing and Today tasks as blocks; `/evening` removes blocks for tasks that didn't happen. Argus edits only events whose description carries a `ravensnest:` marker line. Rules and modes: `/calendar`.

Recurring *tasks* (`recurring_tasks.md`) and the calendar *rhythm* (`calendar_rhythm.md`) are separate: a task is something to finish, a rhythm event is time held for a habit.

## Relationship to company-lib tasks

`todo.md` contains only the user's tasks. Company tasks include a `ref:` field with their T-ID from `company-lib/ops/tasks/`. Other team members' tasks live in company-lib only.

Sync rules:
- When a task is marked Done or Dropped here, update the corresponding `T-*.md` file in company-lib
- If a task disappears from company-lib, do not delete it here — only the user removes tasks
