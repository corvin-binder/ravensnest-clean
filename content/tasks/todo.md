---
title: Personal Todo
purpose: "The front of the task list: what is committed for today, what is urgent, the Learning sessions and the check-off lists. Read at every day start and day close; Active, Work, Blocked and Writing are in todo_active.md and waiting items in todo_backlog.md. Each section mirrors one Google Tasks list."
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
tags: [routines]
---

# Personal Todo

The task list is three files, and each section is one Google Tasks list. This file is the part that is read every day; `todo_active.md` holds what is in progress without being urgent, `todo_backlog.md` what waits on a date or a condition. A task lives in exactly one section, and moving it between sections moves it between files. Format, sync and the daily Today cycle: `_index.md` in this folder.

> _Empty to start. Add tasks under the right section using the format at the bottom. One example task is shown under Urgent — replace or delete it. Delete this note as you go._

## Today

*Curated daily working set: only what you commit to for the day and what has a hard deadline that day. Filled at `/morning` (or the evening before), reviewed at `/evening`; anything still here then moves back to Urgent or Active.*

---

## Urgent

- **[Example task title]**
  due: YYYY-MM-DD | category: personal | source: self | urgency: high
  Notes: [the facts needed to do it]
  Next: [the concrete next action]

---

## Learning

*At most five open sessions: topics for a conversation of their own (a model check, something to learn, discuss or challenge). More wait under Queued sessions in `projects/learning_queue.md`. See `_index.md` §Learning.*

---

## Checklist

*Variable check-off lists for a purpose: packing for a trip and the like. Each group is a Google task with its items as subtasks; reusable masters live beside this file (`checklist_travel_full.md`). When a list's purpose is over, archive it.*

## Format reference

```
- **Task title** [[optional_note_link]]
  due: YYYY-MM-DD | category: work | source: self | urgency: high
  Notes: the facts needed to do it
  Next: Concrete next action
```

Backlog items use `trigger:` (a revisit date, or a condition) instead of `due:` — see `_index.md`.

**Sections:** Today (curated daily working set, filled each morning, reviewed each evening), Urgent (active + high urgency), Learning (topics for a conversation of their own: model checks, things to learn, discuss or challenge), Checklist (variable check-off lists, e.g. a trip's packing). In `todo_active.md`: Active (active, non-high), Work (optional, concrete work items), Blocked (with blocker noted), Writing (article projects picked next; always last). In `todo_backlog.md`: Backlog (waiting on a trigger).

**Metadata fields:** due, category, source, urgency, project (slug, for project-originated tasks), trigger (Backlog only), prep (high-stakes situations), ref (company-lib ID, only if you keep a company-lib)

**Rules:**
- When done: move to `archive/YYYY.md`, note outcome. Only the user closes a task; anything else that makes one look done gets a `Check:` line (`_index.md` §Closing tasks)
- When dropped: move to archive with reason
- Project tasks (source: project): on completion, log outcome in `content/projects/<slug>/progress_<slug>.md`, then create next task from `content/projects/<slug>/plan_<slug>.md`
- Google Tasks sync: pull (`google_workspace.py tasks close-ticked`) before task triage, push after every edit to the three files
