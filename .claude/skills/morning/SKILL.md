---
name: morning
description: "Morning briefing ritual — day start with task sync, state check, priorities, spaced-repetition cards, and a sleep question for /track. Use when starting the day, saying 'good morning', or wanting a full briefing rather than the mechanical /startup sync."
---

# Morning Briefing

This is the primary session-start skill for intentional day-starts. It wraps the mechanical sync in a structured briefing with spaced-repetition reminders and rotating life-system nudges.

**When to use this vs /startup:** Use `/morning` when starting the day with intention. Use `/startup` when you just need the mechanical sync and want to get straight to work.

---

## Fixed components

### 0. One-call orientation

Run `python3 .claude/tools/briefing_context.py` first. It prints, in one call, what steps 1–6 would otherwise read file by file: the napkin, `now.md`, the calendar, task drift, the Today and Urgent sections plus every overdue or near-due task, recurring tasks, recent tracking rows, the repetition cards that are due, and the detection signals of every blind spot. Work from that output; open a file only to edit it or when the bundle says something is not shown. If the script fails, fall back to the steps as written.

Speed is part of the ritual. Independent tool calls go out together in one turn (all task moves, all calendar writes, all deck updates), and several changes to one file are one edit pass, not one edit per item.

### 1. Napkin

Read `.claude/napkin.md`, internalize silently, curate per the `/napkin` skill's rules, and write it back if changed.

### 2. Google Tasks sync (pull)

Run `/sync`. This is the full bidirectional sync defined in `.claude/skills/sync/SKILL.md`. If MCP tools are unavailable, run its local maintenance section and note pending cloud changes in the briefing.

### 3. Current state

Read `now.md`. Internalize current focus, mode, energy, open loops. Note `last_reviewed` for the review nudge (same rule as startup: if >7 days, mention it).

### 3b. Calendar (read)

Run `/calendar` in *read* mode for today and tomorrow. Keep the events in mind for steps 4–5 and the briefing: fixed commitments shape what Today can hold, and an event in the next two days that looks high-stakes (interview, investor, hard conversation) with no matching `prep: done` task is a prep flag. If the calendar tools are unavailable, say so in the briefing and skip steps 3b and 8c.

### 4. Populate Today

Read `content/tasks/todo.md`. Move into the **Today** section (in `todo.md`, then push each move to Google Tasks via `manage_task` action `move` to the Today list — the task ID is preserved; see `/sync`):
- Every item currently in **Urgent**
- Any **Active** item due today or within the next 1-2 days

When disconnected, make the same local section changes and record them in `pending_push` without inventing cloud IDs.

If Today already has leftover items (evening review didn't run, or they were deliberately kept overnight), leave them — don't double-move.

While reading, also identify (for the briefing, not for moving into Today):
- Overdue tasks (due before today, any section)
- Tasks with upcoming deadlines (next 2-3 days) not yet close enough to pull in
- Anything tagged `prep: needed` due in the next 2 days — flag for `/prep`

Later, if the check-in (step 7) or one-thing (step 8) surfaces a same-day commitment that isn't already in `todo.md`, add it directly to Today rather than another section.

### 5. Pattern match against today

Read `content/identity/blind_spots.md`. For each pattern, check the **Detection signals** against today's task list, calendar items, energy notes from `now.md`, and recent debriefs. If any pattern's signals match today's context, flag it explicitly in the briefing — not as a random rotation but as a context-keyed warning.

Example: "*Over-commitment* signal active — three deadlines this week, nothing declined yet."

If no signals fire, skip silently. This replaces random "blind spot watch" rotation when a real match exists; the rotated nudges still apply otherwise.

### 6. Daily repetition deck

Read `content/wisdom/morning_repetition.md`. Select 2-3 active cards for a **Daily repetition** section, following the protocol in that file:
- Prefer cards that are due (`next_due <= today`) or never seen.
- Rank by priority, overdue-ness, context match, and variety across domains.
- Avoid repeating the same card within 3 days unless it is priority 5 and explicitly due.
- Keep each surfaced card to a title plus one sentence of reminder and, where useful, one short prompt.

After selecting cards, update each selected card in `content/wisdom/morning_repetition.md`:
- `last_seen: YYYY-MM-DD`
- `next_due: YYYY-MM-DD` using its current `interval_days`

If the user gives feedback on a card later in the session ("more", "less", "retire", "wrong", "this matters now", better wording, etc.), update that card's `priority`, `interval_days`, `status`, `brief`, `why`, or `feedback` notes according to the deck protocol.

If the file is missing, skip this component silently and continue with the rest of the briefing.

### 7. Check in

Ask: **"How are you feeling today? Any shifts?"**

When the user answers, run `/conversation-log` first: preserve the raw check-in text under source `morning` (or `telegram` if that is the interface) before summarizing it into `now.md`.

Based on the answer, update `now.md` energy/state section if warranted. If the user waves it off, move on without pressing.

### 8. The one thing

Ask: **"What's the one thing that has to happen today?"**

Wait for an answer. Run `/conversation-log` first: preserve the raw one-thing answer under source `morning` (or `telegram` if applicable). Then write it into `now.md` under the `## Today` section, replacing whatever was there (yesterday's). Set the **Result** line back to `*(not yet)*`. Keep it to one sentence — if the user names three, ask them to pick the one.

If the user can't or won't pick one, note `*(not picked — open day)*` and move on. Don't push.

### 8b. Tracking

Two things, both small.

**Sleep.** Ask: **"How did you sleep — quality 1-5, and roughly how many hours?"** `slp_q` and `slp_h` are asked here and nowhere else: the night belongs to the morning that ended it, and at bedtime — or a day later — the answer is reconstruction. The evening checklist echoes the two fields read-only and never asks for them, so if this step is skipped they stay blank for that night. Hand the answer, plus the check-in text from step 7 (which usually speaks to `mood` and `ener`), to `/track` for today's row. Skip the question without comment if the check-in already answered it.

**Yesterday's gaps.** Read the last row of `content/tracking/daily/YYYY.md`. If yesterday's row has blanks worth closing, ask about the two or three that matter most, per the ranking in `/track` step 7 — the outcome of something they logged, whatever an open investigation needs, the columns starving for data. Yesterday is still inside honest recall; anything older gets asked about as fact only (flags, sleep hours), never as a rating.

Ask these as part of the conversation, not as a list appended to the briefing, and drop them the moment they move on.

Apply the no-inference rule from `/track`: rate only what was actually said, against the anchors in `content/tracking/tracking_schema.md`.

### 8c. Plan the day on the calendar

Once the one thing is set (or explicitly left open), run `/calendar` in *plan* mode: it checks today's standing rhythm events, adjusts today's routine instances to anything the check-in said (a short morning, a different session), and places the one thing, the Today tasks and any flexible habits into free gaps. Don't ask for approval first — the user moves blocks in the app, and the next run respects their times. If they name a same-day appointment during the check-in, add it with *add* mode.

### 8d. Today's conversation

One offer, never the session itself: the briefing is not the place to run a model check or answer a question. Run `python3 .claude/tools/learning_next.py --top 1` and name the pick in one line with its reason, then ask whether to put it on the calendar today as a dedicated block, which the chat bot (if set up) opens when it starts; for a desk session, one whose command is not a chat-bot mode, the bot only sends a reminder. On a yes, have `/calendar` create the block (default 45 minutes in a free slot the user agrees to), description = the task's Next, then the marker `ravensnest: learning/<task-key> YYYY-MM-DD`. On a no, drop it: no second offer, no Today entry.

### 9. Morning briefing

Produce a structured briefing:

```
## Morning Briefing — YYYY-MM-DD

**One thing:** [the user's answer from step 8]

**Current focus:** [from now.md]
**Energy/state:** [from now.md, updated if user responded to check-in]
**Tracked:** slp_q [n] · slp_h [n] — yesterday still blank: [fields, or omit the line]

**Daily repetition:**
- [card title] — [brief/prompt]
- ...

**Today's priorities:** *(contents of the Today section after step 4)*
- [ ] ...
- [ ] ...

**Calendar:** *(after step 8c — compact timeline, real appointments first-class, Argus blocks marked; unscheduled Today tasks named)*
- 08:00–08:45 Morning routine
- ...
- Tomorrow: [fixed commitments only]

**Today's conversation:** [the Learning pick and the answer: block at HH:MM, or not today]

**Overdue / needs attention:**
- ...

**Pattern flags (context-matched):**
- [pattern title] — [why it fired today]
- (omit section if nothing matched)

**Prep needed:**
- [task] — due [date] — run /prep when ready
- (omit if none)

**Sync result:** [tasks completed, added, moved, conflicts]
**Recurring tasks created:** [if any]

[Rotating nudge(s) — see below]
```

---

## Rotating optional components

Each morning, pick **1-2** of the following by current relevance. Mention them briefly at the end of the briefing as light nudges. Do not force engagement — the user can pick up on them or ignore them.

Pick for variety and current relevance; recurrence tracking is the deck's job. Do not duplicate the daily repetition deck; the deck is now the main surface for wisdom, lessons, habit reasons, and failure-pattern counters.

### Options

1. **Reach out** — Read `content/people/_data_view.md`. Find someone whose `last_contact` is notably old relative to their closeness tier. Suggest reaching out. ("It's been a while since you talked to [name] — worth a message?")

2. **Habit check** — Pick one habit from `content/identity/habits.md`. Ask briefly how it's going. ("Quick check: how's [habit] going?")

3. **Open question** — Surface one OPEN question from `content/_questions_library.md` that has no Learning task (the high-leverage ones are answered in their own session, via step 8d). Invite the user to answer it if they have a moment. ("There's an open question waiting: [question]. Got thoughts?")

4. **Stale project** — Read `content/projects/_index.md`. Find a live project (top level, not `zz_planned/` or `zz_finished/`) that hasn't had a `progress.md` entry recently. Mention it. ("[Project] hasn't had movement in a while — still live, or does it belong in `zz_planned/`?")

5. **Blind spot watch** — Only if step 5 produced no context-matched flags. Pick one item from `content/identity/blind_spots.md`. Flag it for the day. ("Watch for this today: [blind spot]")

---

## How it works in practice

- The first message of the day doesn't get a reply until the fixed components (1-6, including 3b) have run — the check-in, one-thing, calendar plan, and briefing (7-9) *are* the response. Keeps the ritual intact.
- Missing optional files are fine — skip that component silently rather than erroring.
- Any edit to `content/tasks/todo.md` (recurring instances, etc.) pushes to Google Tasks right after — easy to forget otherwise.
- Morning answers, including Telegram bot messages, are raw inputs; preserve them in `daily_logs/YYYY-MM-DD.md` before distilling them into `now.md`.
- Feedback on a daily repetition card updates `content/wisdom/morning_repetition.md` immediately so the deck learns what should recur, fade, or be rewritten.
- Briefings are scannable in 30 seconds. This is a kickoff, not a report.

If something about this ritual feels rote or off while you're running it, log it in `_prompts/_harness_feedback.md` — we refactor the morning skill too.
