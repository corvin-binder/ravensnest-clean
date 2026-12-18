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
| `todo.md` | The front of the task list, read every day: Today, Urgent, Learning, Checklist, and the format reference |
| `todo_active.md` | Active, Work, Blocked and Writing: in progress, not urgent |
| `todo_backlog.md` | Backlog: everything waiting on a `trigger:` |
| `recurring_tasks.md` | Recurring task definitions with frequency and next-due tracking |
| `checklist_travel_full.md` | Potential full travel list — the master each trip's packing checklist is copied from and pruned against |
| `checklist_workday_close.md` | The reminders the weekday day-close checklist prints |
| `projects/learning_queue.md` | Study domains and the sessions queued behind the Learning list's cap of five |
| `calendar_rhythm.md` | Standing habit events and flexible habits for Google Calendar; reconciled by `/calendar rhythm` |
| `.sync_state.json` | Maps local tasks to Google Task IDs (runtime state, gitignored by default; track it if a server bot also syncs tasks, and read `last_push` before writing whenever more than one session or machine syncs) |
| `notes/` | Optional detailed notes linked from tasks via `[[filename]]` |
| `archive/` | Completed and dropped tasks by year |

## Three files, one list

The task list is split so that the part read every day stays small. Each section is one Google Tasks list and lives in exactly one file: Today, Urgent, Learning and Checklist in `todo.md`; Active, Work, Blocked and Writing in `todo_active.md`; Backlog in `todo_backlog.md`. A task belongs to one section; moving it to another section moves the block to that section's file and the Google task to that list. `google_workspace.py tasks check`, the morning briefing and the repo-context mirror read all three; a search for a task, a person or a `project:` slug runs over `content/tasks/todo*.md`.

What moves tasks between the files:

- **`/morning`** fills Today from what you commit to for the day; `briefing_context.py` lists the Urgent items, the Active items due within two days and every Backlog item whose `trigger:` date has come, so nobody has to read the back files to find them.
- **`/evening`** returns what is left in Today to Urgent or Active by its `urgency:`.
- **`/sync`** and **`/weekly-review`** act on fired Backlog triggers (promote, re-date or drop) and are the only routines that read `todo_backlog.md` whole.

**The files state what is true now.** A task carries its metadata, a `Notes:` line with the facts needed to do it, and `Next:`. How it got here (which day it moved, what the list looked like, what a session did) belongs in the daily log, which already has it. No dated history lines on tasks and no session notes at the top of a section. `todo.md` should stay under about 40 KB; when it grows past that, the cause is narration or notes that belong in a project file.

## Format

Tasks use a list-based format with inline metadata:

```
- **Task title** [[optional_note_link]]
  due: YYYY-MM-DD | category: work | source: company | urgency: high
  Next: Concrete next action
```

Project-originated tasks add `source: project` and a `project:` field:

```
- **Task title**
  due: YYYY-MM-DD | category: personal | source: project | urgency: medium | project: garden_redesign
  Next: Concrete next action
```

When a project task is completed: archive it, log the outcome (and any Google Tasks notes) in `content/projects/<slug>/progress_<slug>.md`, then create the next task from `content/projects/<slug>/plan_<slug>.md`.

Before assigning a `due:` date, read `now.md`, the window around it in `todo.md` and the calendar, and ask what a bad outcome on that date would collide with — a medical appointment the day before a deadline, recovery-dependent work before an event that matters. A source that says "in a few days" is not a date.

Projects live in one of three folders — `content/projects/<slug>/` (live), `zz_planned/<slug>/`, `zz_finished/<slug>/`. A `project:` slug in a task resolves to whichever folder holds it. Projects in *zz_planned/* still carry tasks; being planned does not park the task.

### Trigger field (Backlog only)

Backlog items carry a `trigger:` instead of `due:` — a revisit signal, not a deadline:

```
- **Task title**
  category: personal | source: self | urgency: low | trigger: YYYY-MM-DD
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
| **Active** | Active, medium/low urgency, deadline further out or flexible | Active |
| **Work** | Optional: concrete work items for your main job or client, whatever their urgency | Work |
| **Backlog** | Cool to do, not yet relevant — waiting on a trigger | Backlog |
| **Learning** | A topic for a conversation of its own: a model check, something to learn, discuss or challenge, or a detour a chat threw up | Learning |
| **Blocked** | Cannot proceed — blocker noted | Blocked |
| **Checklist** | Variable check-off lists for a purpose (a trip's packing, …) | Checklist |
| **Writing** | Article projects you have picked to work on next; always the last section | Writing |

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

Learning holds the next sessions, not the study domains (those stay in `projects/learning_queue.md`). **It holds at most five open sessions**, so the list stays a real choice. A new session when five are open goes, in the same task format, under *Queued sessions* in `projects/learning_queue.md` instead; when one finishes, or at `/weekly-review`, the next queued one moves back up (and is pushed to Google). Queued sessions are not in Google Tasks. A task here is one conversation: `<Topic> model check` for a picture to test with `/world-model-test`, or a plain topic title for something to learn (`/teach`), argue (`/cmv`), decide or explore. Its `Next:` names the mode, the question in the user's words, and where the topic came from (the daily-log entry or transcript path when a conversation threw it up). Conversations detour; every detour worth its own session becomes a Learning task when the conversation is filed — extend an existing task on the same topic rather than adding a second. Learning items carry no `due:` and are not pulled into Today by `/morning` unless the user asks. `python3 .claude/tools/learning_next.py` ranks them for `/morning` (one offer, as a calendar block) and `/weekly-review` (one or two for the week): live decisions, then tensions, then fresh detours from chats, then due retests, then oldest. A task's session is the command that starts it in a conversational chat (the steward's chat if the library keeps one, otherwise a desk session): its `session:` field if set, else the first backticked command in its `Next:`, else `/world_model_test <title>`; a command that is not a conversational skill (`/self-modify recalibrate …`) makes it a desk session. A retest carries `trigger: YYYY-MM-DD` and stays hidden until then. A project's model check keeps its `project:` field here. A project's ordered steps wait in its plan, and only the current one is a task (`content/projects/_index.md`, one next task per project); `queue: ordered` still makes the ranker treat such a task as a step, offered after live decisions and before tensions.

High-leverage questions from `content/_questions_library.md` (and tensions from `content/positions/tensions_positions.md`) are Learning tasks too, titled `Q-### <short topic> model check`. The session is the user answering the question out loud; the tester checks the answer for consistency with itself and with their recorded positions and values, and for whether it understood them. In a conversational chat, `/world_model_test Q-###` loads the question and the relevant record. The session files the answer as it goes and resolves the question (`INTEGRATED <date>` plus a pointer line; the `A:` slot stays the user's) and completes the task; under `/talk` that happens when the user says to file it.

## Checklist: variable check-off lists

Variable items to check off for different purposes, ordered after the task sections and before Writing in `todo.md` and in Google Tasks. Each group is one task (`<Purpose>: <group>`, e.g. `Conference packing: Toiletries`) whose items are Google subtasks and `- [ ]` lines locally; the sync state keeps subtask ids under `subtasks`. Items carry no due date. A trip's packing list is copied from `checklist_travel_full.md`; when the user says which items they never need, strike them from the master too. When the purpose is over, archive the groups and delete them from Google (archive first).

## Writing: article projects

Holds only the articles the user has picked as next or higher-leverage, one task per article, each pointing at its folder in `writing-lib/` (if you keep one) or its position file. The full backlog of drafts and positions stays in those folders, not here. Writing items carry no due date unless the user gives one.

## Work: concrete work items (optional)

A section for keeping concrete work items for your main job or client (evaluations, design, code, reviews, study for the role) apart from the other to-dos. Admin about the work stays in the ordinary sections: hours, invoices, registrations, conversations about your role. Work items keep their `urgency:` and `due:` but are not moved into Today. Rename it to your employer or client if you like, as long as the Google list carries the same name; delete it if you keep work elsewhere.

## Today: daily working set

Today is a small, deliberately curated set of what's committed for the current day:

**Morning (`/morning`, step "Populate Today"):** Today stays short: only what the user commits to for the day (at the morning or the day before) and what has a hard deadline that day. The rest, chores included, stays in Urgent, and the Active items stay where they are. Ad hoc adds during the day go straight into Today too. A task's `urgency`/`category`/etc. fields don't change — only its section.

**Evening (`/evening`, step "Today review"):** For everything still in Today that wasn't marked done during processing:
- Give it one `EOD: not done — ...` line with the reason, replacing any earlier `EOD:` line on the task — pull from the voice note if it addresses the item, otherwise note "no reason captured" and let the summary flag it.
- Move it back to its natural home: `urgency: high` → Urgent, otherwise → Active. It doesn't linger in Today overnight.

This means Today should be empty (or near-empty) at the start of most sessions between the evening review and the next morning's populate step — that's expected, not a bug.

## Desk handoffs

A bot run that leaves work for the desk writes it as a task whose `Next:` starts with `At the desk:` and says what done looks like. The nightly run's handoffs pass (`/nightly-review` §handoffs) does those that need no one present, marks them `Check: done overnight` (never closes them) and reports them in the morning briefing; the rest stay for a desk session the user starts. The user should not have to remember to circle back to what the bots deferred.

## Closing tasks

Only the user closes a task. An agent never archives one on its own judgement that the work is done: a task closed by mistake is gone from every list the user looks at. Only unambiguous things are closed.

**Unambiguous, so the turn that sees it closes it** (archive, push the completion, project lifecycle):

- **The user ticked it in Google.** `python3 .claude/tools/google_workspace.py tasks close-ticked` archives every such task locally and prints what still needs a hand (a project's progress entry and next task, a recurring task's next date). It runs before any task edit and in `/sync`, `/morning` and the nightly review.
- **The user said it is done**, naming the task or leaving no doubt which one, in chat, a voice note or a check-in.

**Everything else is a flag, and the task stays open.** A session that did the work a task names, a meeting held that was the task's point, a deliverable in a commit, a due date long passed with the work visibly moved on, a remark that might mean it: the turn that notices adds one line to the task, after `Next:`:

```
  Check: looks done — <the evidence in one clause> (YYYY-MM-DD)
```

If the user is in the conversation, the turn also asks in its reply. If not, the line waits: `briefing_context.py` lists every flagged task, and the morning and evening check-ins ask about them (`_prompts/protocol_daily_checkin.md`). A yes closes the task; a no removes the line and puts what is still missing into `Next:`. A `Check:` line is local bookkeeping and needs no Google push. The nightly review flags the same way for the whole day's record.

**Close, don't re-aim.** When the user confirms the outcome in the title is met and something is left over, archive the task and make the remainder a new task with its own title and date. An agent that rewrites `Next:` to the remainder keeps a finished task open under a title and a `due:` that no longer describe it; flag it instead and name the remainder in the `Check:` line.

## Phone captures

What the user types into Google Tasks on the phone arrives as a bare title. Every task an agent creates is mapped by its Google id as it is created, so an open Google task that no mapping holds is the user's. `python3 .claude/tools/google_workspace.py tasks new` lists them, and `tasks close-ticked` names them after its own output, so any turn that edits tasks sees them. The nightly run files every one that is left (`/nightly-review`). A task the user adds should not remain an empty, undescribed task.

1. Read the title as written and find what it means in the record: its words in the daily log of the day it was typed and the six days before, in the task files and the archive, in `content/people/` for names, in `content/projects/` and `now.md`.
2. **Already on the list.** When an open local task is the same thing, make no second one: add `Ask: also typed on the phone as "<title>" (<list>), the same task? (YYYY-MM-DD)` to the local task and leave the capture as it is.
3. **Clear from the record.** Write the block in the file of the list the user chose, the title unchanged, marker `*(phone capture, YYYY-MM-DD)*`, the usual metadata, a `due:` where the title or the record names a day, `Notes:` one or two sentences on what it is, ending with the record line it rests on (path and time), and a concrete `Next:`. Push with `google_workspace.py tasks update "<title>" --notes "…"`, which also writes the mapping, so the phone shows the description.
4. **Not clear.** Write the block the same way, `Notes:` saying what the record shows and what it does not, and one line `Ask: <one short question that quotes the title> (YYYY-MM-DD)`. Push notes too (`Not clear yet; a check-in asks.`). The check-ins ask about one `Ask:` line at a time, the oldest first; the answer rewrites `Notes:` and `Next:`, removes the line and pushes.
5. **Ticked before it was filed.** Archive it as done on the tick.

Never rename the user's title, move it to another list, close it or delete it from Google, and never overwrite notes the user typed: put the description below them. A description is a fact with a source or it is a question; sensitive titles (medical, substances, money) get only what the record states.

## Google Tasks sync

Sync is bidirectional, managed by Argus via MCP (workspace-mcp server).

**Pull (session start):** Google Tasks → the three task files
- Completed tasks → archived locally (`tasks close-ticked`, §Closing tasks)
- New tasks → filed and described per §Phone captures
- Moved tasks → section updated

**Push (after edits):** the three task files → Google Tasks
- New local tasks → created in appropriate list
- Section changes → moved between lists
- Edits → updated in Google

**Recurring tasks:** Managed locally in `recurring_tasks.md`. Argus creates instances in both the task list and Google Tasks when due.

**Conflict resolution:** If both sides changed, Argus reports and asks the user.

## Google Calendar

Google Calendar (the account's primary calendar) is read and written live through the same workspace-mcp server and credential as Tasks; the repo keeps no copy of events. `/morning` reads today and tomorrow and places the one thing, Today tasks and any fixed daily habit as blocks; `/evening` removes blocks for tasks that didn't happen. Argus edits only events whose description carries a `ravensnest:` marker line. Rules and modes: `/calendar`.

Recurring *tasks* (`recurring_tasks.md`) and the calendar *rhythm* (`calendar_rhythm.md`) are separate: a task is something to finish, a rhythm event is time held for a habit.

## Relationship to company-lib tasks

The task list contains only the user's tasks, company work included. If you keep a `company-lib/` beside the library, company tasks can carry a `ref:` field with their T-ID from `company-lib/ops/tasks/`; other team members' tasks live in company-lib only. When such a task is marked Done or Dropped here, update the corresponding `T-*.md` file in company-lib, and when one disappears from company-lib, do not delete it here — only the user removes tasks.
