---
title: Recurring Tasks
purpose: "Recurring task definitions with frequency and next due date, read on session start and task sync to create due instances."
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
tags: [routines]
---

# Recurring Tasks

Recurring task definitions with frequency and next-due tracking. The Google Tasks API doesn't support recurrence, so Argus manages the lifecycle:

1. On session start, read this file
2. If `next_due <= today` and no active instance exists in `todo.md` → create instance in todo.md + Google Tasks
3. When instance is completed (detected on pull) → archive it, calculate and update `next_due` here
4. No duplicate creation: if an overdue instance already exists, don't create another

---

## Definitions

> _Two sensible default definitions are included below to show the format. Adjust the `next_due` dates (or remove these) and add your own recurring tasks._

- **Weekly review**
  frequency: weekly | day: monday | next_due: YYYY-MM-DD
  category: admin | source: self | urgency: medium
  Next: Run /weekly-review

- **Pattern audit (rolled into weekly review)**
  frequency: weekly | day: monday | next_due: YYYY-MM-DD
  category: admin | source: self | urgency: low
  Next: Pattern audit section in /weekly-review — instances logged this week, strategy status check, new candidates

---

## Frequency values

| Value | Meaning |
|-------|---------|
| `daily` | Every day |
| `weekly` | Every week on specified `day` |
| `biweekly` | Every two weeks on specified `day` |
| `monthly` | Every month on specified `date` (1–28) |
| `quarterly` | Every 3 months on specified `date` |

## Adding a recurring task

```
- **Task title**
  frequency: weekly | day: monday | next_due: YYYY-MM-DD
  category: admin | source: self | urgency: medium
  Next: What to do each recurrence
```
