---
title: Personal Todo
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Personal Todo

Master task list — your personal (and optionally company) tasks. Syncs bidirectionally with Google Tasks via MCP.

Each section maps to a Google Tasks list. Tasks are matched by title across systems.

> _Empty to start. Add tasks under the right section using the format at the bottom. One example task is shown under Active — replace or delete it. Delete this note as you go._

---

## Today

*What you intend to do today. Items are promoted here from Urgent/Active during `/morning`, or land here from a quick-capture on the phone. Anything still sitting here at the evening review gets swept back.*

---

## Urgent

---

## Active

- **[Example task title]**
  due: YYYY-MM-DD | category: personal | source: self | urgency: medium
  Next: [the concrete next action]

---

## Backlog

---

## Learning

---

## Blocked

---

## Format reference

```
- **Task title** [[optional_note_link]]
  due: YYYY-MM-DD | category: work | source: company | urgency: high | ref: T-YYYY-MMDD-NNN
  Next: Concrete next action
```

**Sections:** Today (intended for today), Urgent (active + high urgency), Active (active, non-high), Backlog (waiting on a trigger), Blocked (with blocker noted)

**Backlog items carry `trigger:` instead of `due:`** — a revisit signal, not a deadline. See `_index.md`.

**Metadata fields:** due, category, source, urgency, ref (company-lib ID), project (slug, for project-originated tasks)

**Rules:**
- When done: move to `archive/YYYY.md`, note outcome; update company-lib if applicable
- When dropped: move to archive with reason
- Company tasks (source: company) mirror from a company repo. Ref field tracks the T-ID.
- Project tasks (source: project): on completion, log outcome in `content/projects/<slug>/progress_<slug>.md`, then create next task from `content/projects/<slug>/plan_<slug>.md`
- Google Tasks sync: pull before task triage, push after every edit to this file
