---
name: morning-deck
description: "Monthly curation of the morning repetition deck in content/wisdom/morning_repetition.md. Use when the recurring task calls for it, the user asks to update the deck, or wisdom, identity, habits, blind spots, or conditions changed a lot."
model: opus
effort: high
---

# Morning Deck Review

Curate `content/wisdom/morning_repetition.md` so the daily repetition section in `/morning` stays current, useful, and non-repetitive.

This is a maintenance pass, not a new daily ritual.

---

## Inputs

Read, in order:

1. `content/wisdom/morning_repetition.md`
2. `content/wisdom/_index.md`, `content/wisdom/principles.md`, `content/wisdom/perspectives.md`, `content/wisdom/lessons.md`, and `content/wisdom/reminders/`
3. `content/identity/habits.md`, `content/identity/blind_spots.md`, `content/identity/values_and_goals.md`
4. `content/conditions/supports_catalog.md`, `content/conditions/feedback_loops.md`, `content/conditions/pattern_map.md`, and `content/conditions/trigger_catalog.md`
5. `now.md`, recent `content/synthesis/weekly_threads/`, and recent `_log/incorporate/` entries when relevant
6. Any `feedback:` notes already on deck cards

Missing optional files are fine; skip them.

---

## Review Criteria

The deck should contain reminders that are:

- personally load-bearing for the user
- action-guiding or attention-guiding in the morning
- easy to forget under pressure, drift, comfort, or busyness
- grounded in current repo content
- short enough to appear without turning `/morning` into an essay

Do **not** add every wisdom entry. The test is: would seeing this every few weeks plausibly change what happens today?

Target deck shape:

- 15-35 active cards
- no more than 5 new active cards per monthly review unless the user asked for a rebuild
- priority 5 cards reserved for genuinely core operating reminders
- similar cards merged rather than proliferated
- stale or overly familiar cards moved to `status: dormant`, not deleted

---

## Workflow

### 1. Audit Existing Cards

For each active card:

- Verify its `source:` still supports the card.
- Tighten `brief`, `why`, or `prompt` if current wording is vague, inflated, or too long.
- Adjust `priority` and `interval_days` based on user feedback, current importance, and recent recurrence.
- Set `status: needs_revision` if the source no longer supports the formulation.
- Set `status: dormant` if the card is still true but not useful as a morning reminder.

Do not reset `last_seen` or `next_due` during monthly review unless changing interval makes the existing due date nonsensical. If you do adjust `next_due`, leave a `feedback:` note.

### 2. Find Missing Cards

Scan the inputs for newly integrated or underrepresented material:

- new settled wisdom
- new or refined habit supports
- blind spot counters with active strategies
- condition/support patterns with high leverage
- values or commitments that need periodic re-contact
- recurring issues surfaced in recent reviews or incorporation logs

Add or update cards only when the reminder passes the review criteria.

Also check `content/positions/` for **promotion to wisdom**. A position that has held through at least two tests, and that the user now states without being argued into it, is proposed as a wisdom entry, and may earn a card. Wisdom is reserved for what they reflexively endorse (`content/positions/_index.md`), so promotion needs their yes. The reverse too: a wisdom entry they argued against in a recent session gets flagged, not quietly edited.

### 3. Preserve Variety

Check tag distribution. Avoid letting the deck collapse into one domain. A healthy deck should usually include some mix of:

- habits / health / routine
- work execution and planning
- relationships and communication
- values and integrity
- introspection / emotional clarity
- recovery / energy

### 4. Record The Review

Update `last_updated` in `content/wisdom/morning_repetition.md`.

Append a brief item under `## Review History`:

```text
- YYYY-MM-DD - Reviewed against current wisdom, identity, and conditions files. Added X, revised Y, made Z dormant. Notes: ...
```

If the review was triggered by a recurring task, follow the normal task completion and recurring-task lifecycle: mark/archive the task in `content/tasks/todo.md`, push to Google Tasks, and update `content/tasks/recurring_tasks.md` with the next due date.

### 5. Report

Summarize:

- cards added
- cards revised
- cards retired/dormant
- any repo sources that look stale or contradictory

Keep the summary short. The deck itself is the artifact.
