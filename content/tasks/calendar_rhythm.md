---
title: Calendar Rhythm
purpose: "The user's standing habit series and flexible habits for Google Calendar, which /calendar reconciles the calendar against and /morning plans from."
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
tags: [routines]
---

# Calendar Rhythm

The standing shape of the week, as it should appear in Google Calendar. This file is the *definition*; the calendar holds the events. `/calendar rhythm` reconciles the two, and `/morning` adjusts today's instances. Nothing about individual events is stored here: there is no calendar mirror in the repo.

The `USER_GOOGLE_EMAIL` account, primary calendar, time zone from `RAVENSNEST_TZ`. Every event created from this file carries the marker line `ravensnest: rhythm/<id>` in its description, which is how Argus finds it again and the only thing that allows Argus to edit it. Habit facts and history live in `content/identity/habits.md`.

The entries below are examples. Replace them with your own, or mark them `proposed` until the times are decided.

---

## Standing series

Recurring events in Google Calendar. Change a definition here, then run `/calendar rhythm`.

- **Morning routine**
  id: morning-routine | status: proposed | days: MO,TU,WE,TH,FR | start: 08:00 | end: 08:45 | busy: yes
  Details: Short movement session, shower. Cuts: Short = 30 min, Minimum = 10 min.

- **Argus start-of-day**
  id: argus-start | status: proposed | days: daily | start: ? | end: ? | busy: yes
  Details: /morning — check-in, one thing, day plan.

- **Weekly review**
  id: weekly-review | status: proposed | days: SU | start: 18:00 | end: 18:30 | busy: yes
  Details: /weekly-review.

- **Evening debrief**
  id: evening-debrief | status: proposed | days: daily | start: 21:30 | end: 21:45 | busy: no
  Details: Evening voice note, then /evening.

## Flexible habits

No standing event. `/morning` places one block in a free gap of the day when it plans the calendar.

- **Walk**
  id: walk | status: proposed | days: daily | duration: 30 | window: 11:00–18:00 | busy: no
  Details: Outside, no screen.

## Day window

`/morning` places focus and task blocks only inside **09:00–18:00**, and leaves at least a third of the free time in that window unplanned.

---

## Field reference

| Field | Meaning |
|---|---|
| `id` | Stable key, used in the marker `ravensnest: rhythm/<id>` (series) or `ravensnest: flex/<id> YYYY-MM-DD` (flexible). Never rename; retire and add instead. |
| `status` | `active` — exists in the calendar. `proposed` — not created until the open fields are filled and the user confirms. `retired` — series ended (RRULE `UNTIL` set to the retirement date; past instances stay). |
| `days` | `daily` or RFC 5545 weekday codes (`MO,WE,FR`). |
| `start` / `end` | Local time in the user's time zone. `?` means not yet decided. |
| `busy` | `yes` → shows as busy; `no` → transparent (free). |
| `duration` / `window` | Flexible habits only: block length in minutes and the span it may be placed in. |
| `Details` | Event description, above the marker line. |
