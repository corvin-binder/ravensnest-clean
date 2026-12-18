---
title: Morning Repetition Deck
purpose: "The spaced repetition deck /morning draws cards from, with its protocol, curated monthly by /morning-deck."
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
tags: [routines]
---

# Morning Repetition Deck

Short, recurring reminders for `/morning`: personally load-bearing wisdom, habit reasons, and failure-pattern counters worth seeing before the day starts.

This is not a quotes file. It is a spaced repetition deck for practical self-orientation. Items should be brief enough to appear in a morning briefing without becoming a sermon.

---

## Protocol

### Integration

This deck is part of the wisdom layer. Whenever new material is integrated into `content/wisdom/`, `content/identity/habits.md`, `content/identity/blind_spots.md`, `content/identity/values_and_goals.md`, or `content/conditions/`, check whether it should create or update a morning repetition card.

Add a card only if the material is:

- personally load-bearing
- useful to see before the day starts
- easy to forget under pressure or drift
- action-guiding or attention-guiding

Do not add every principle, lesson, or pattern. The deck is a recurrence surface, not a second index.

### Morning selection

Each `/morning`, select 2-3 active cards for the **Daily repetition** section.

Rank candidates by:

1. `next_due <= today` or `last_seen: never`
2. Higher `priority`
3. Overdue by more days
4. Context match with `now.md`, `content/tasks/todo.md`, due work, relationship context, or pattern flags
5. Variety across tags and source files

Avoid showing the same card within 3 days unless it is priority 5 and explicitly due. Do not fill the whole briefing with one domain: if meditation, exercise, and relationship cards are all due, prefer variety over perfect score ordering.

After selecting a card, update:

- `last_seen: YYYY-MM-DD`
- `next_due: YYYY-MM-DD` using `interval_days`

Leave `interval_days` and `priority` unchanged unless the user gives feedback.

### Feedback

If the user responds to a card, update that card immediately:

- **"more", "important", "keep close", "this matters now"**: raise `priority` by 1 up to 5; shrink `interval_days` by ~40%, minimum 3; add a feedback note.
- **"less", "stale", "not now", "I know this"**: lower `priority` by 1 down to 1 or grow `interval_days` by ~80%; add a feedback note.
- **"retire", "not useful", "not for morning"**: set `status: dormant`; add a feedback note.
- **"wrong", "off", "revise"**: set `status: needs_revision`; add a feedback note with the correction.
- **A new reason or wording lands better**: rewrite `brief` or `why` and keep the source pointer.

### Monthly review

About once per month, run `/morning-deck` to reconcile this deck against the current repo:

- add cards for newly integrated wisdom, habit reasons, supports, blind spot counters, and condition patterns that should recur
- revise cards whose source files changed
- merge near-duplicates
- move stale or overly familiar cards to `status: dormant`
- keep active cards roughly in the 15-35 range

The recurring task lives in `content/tasks/recurring_tasks.md`.

### Priority guide

- `5`: core operating reminders; should recur every 3-14 days.
- `4`: important recurring reminders; every 10-30 days.
- `3`: useful periodic reminders; every 30-60 days.
- `2`: occasional reminders; every 60-120 days.
- `1`: rare or experimental; only surface when strongly context-matched.

### Card format

```text
### R-000 - Title
status: active
priority: 4
interval_days: 21
last_seen: never
next_due: YYYY-MM-DD
tags: [domain, habit, pattern]
source: path.md; path.md
brief: One sentence suitable for the morning briefing.
why: One sentence explaining why this matters in the user's actual system.
prompt: Optional short question or action cue.
feedback:
- YYYY-MM-DD - note
```

---

---

## Review History

<!-- One line per /morning-deck pass: date, what changed, resulting active-card count. -->

- YYYY-MM-DD - Deck created.

---

## Deck

<!-- Cards go here, newest R-number last. Copy the card format above. -->

### R-001 - <Title>
status: active
priority: 3
interval_days: 21
last_seen: never
next_due: YYYY-MM-DD
tags: [domain]
source: <path.md>
brief: One sentence suitable for the morning briefing.
why: One sentence explaining why this matters in the user's actual system.
prompt: Optional short question or action cue. feedback:
