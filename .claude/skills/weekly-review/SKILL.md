---
name: weekly-review
description: "Weekly review — walk the user through everything waiting on them (open questions, deck feedback, patterns that fired, stale state, pending sources, task triage) one screen at a time and write the outcomes back. Use for /weekly-review, 'weekly review', or when last_reviewed in now.md is more than 7 days old."
model: opus
effort: high
---

# Weekly review

The user does not read the library's queues; the review brings the queues to them. Gather everything waiting on a human decision, present it in priority order in small batches, capture each answer where it belongs, and end with the state written back. Thirty to forty-five minutes at full length; if they have ten, do steps 2a and 2b only. If a section has nothing, say so in one line and move on.

## 1. Collect, silently, before the first question

- `now.md`: `last_reviewed`, current focus, open loops, the stale sections.
- `content/_questions_library.md`: every OPEN question in both sections (library content, harness and repo), and the ANSWERED ones waiting for `/ingest`. A high-leverage open question without a Learning task gets one.
- `content/positions/tensions_positions.md`: OPEN tensions, and any position edited since the last review that was never checked against its related files.
- `content/wisdom/morning_repetition.md`: cards shown since the last review, cards never shown.
- `content/identity/blind_spots.md`: instances logged since `last_reviewed`.
- `content/people/_data_view.md`: `last_contact` against each person's tier; next actions with no date.
- `content/projects/_index.md`: live projects with no progress entry in 30 days, and — for every project in `content/projects/` and `content/projects/zz_planned/` — whether an open task in `todo.md` carries its `project:` slug. A project with no task is the stale-in-silence case; the minimum fix is a Backlog item with a `trigger:`.
- `content/tasks/todo.md` after `/sync`: overdue, leftovers in Today, Backlog triggers that fired.
- `content/zources/` root and `content/phone_audio/`: pending sources, audio awaiting a keep-or-delete call.
- `content/tracking/daily/`: coverage over the last seven days.
- `content/identity/` files past the 30-day threshold, `habits.md` first.
- `_prompts/_harness_feedback.md`: entry count only. `.claude/napkin.md`: entries older than 60 days.

## 2. Walk through, one screen at a time

Three to five items per screen, phrased as questions or decisions, then wait. Write each answer where it belongs before moving on. On Telegram one screen is one message.

- **a. State.** "What mattered this week, what shifted, what needs attention?" Update `now.md`: focus, energy, open loops; clear a stale Today. This is the only open-ended step; keep it short.
- **b. Open questions.** Highest-leverage first, both sections. Read each in one sentence, offer what the record already suggests, and write their answer verbatim into the `**A:**` slot; mark ANSWERED. A question they wave off gets skipped; one they call stale gets retired to the archive block. Questions they cannot answer yet stay open, not forced.
- **c. Patterns.** Instances since the last review; which fired; strategy status (3+ instances in six weeks despite the strategy → propose `not working` or `partial`); candidate new patterns to confirm; signals to add; patterns quiet for three months with a `working` strategy → propose retiring. Don't skip this one.
- **d. Deck.** Cards they saw and want more, less, rewritten, or retired; propose two or three never-shown cards to activate.
- **e. People.** Who drifted past their tier's cadence; next actions without a date; person files that say something they now know is wrong.
- **f. Projects and tasks.** Active projects with no movement: still active, or archive? Overdue tasks and fired triggers: do, redate, or drop. Any task change pushes to Google Tasks the same turn.
- **f2. A side project, optionally.** Only when the week has slack and the user seems open to it: suggest one side project that fits their values and interests and would not have occurred to them unprompted, pitched the way a friend who knows them would pitch it — why they in particular would like it — with a first step small enough to take this week. One suggestion, easy to decline; a no needs no reason. If they take it, it becomes a project with its first task. Skip this step in a loaded week.
- **g. Sources and audio.** Pending sources: route now or park with a reason. Audio in `content/phone_audio/`: keep or delete, per file.
- **h. Habits and stale state.** For each file past threshold, ask only what changed; do not re-derive it.
- **i. Learning.** Show `python3 .claude/tools/learning_next.py --top 5`. The user picks one or two sessions for the week; place each as a learning block (`/calendar`, marker `ravensnest: learning/<task-key> <date>`). Prune stale detours and merge duplicates. The list holds at most five: top it back up from *Queued sessions* in `content/tasks/projects/learning_queue.md` (the user's pick, or the queue's order), push the promoted tasks to Google, and prune the queue itself when it grows stale. Settle open tensions in `content/positions/tensions_positions.md`: answer, keep, or mark `NOT A TENSION`. A position that bears on a live decision and was never model-checked gets a Learning task. Chats from the week still logged but not filed: file one or let it stay logged.
- **i. Harness.** Report the feedback-log count; if it is over ten entries or holds a blocking one, propose a `/refactor` slot. Fold or delete napkin entries older than 60 days.

## 3. Close

- Run `/ingest` on everything answered in 2b, then `/wisdom` for anything that surfaced as settled.
- Save a weekly thread in `content/synthesis/weekly_threads/YYYY-WNN.md` with the cross-domain patterns that emerged; graduate any causal pattern to `content/conditions/`; log a genuine identity shift in `content/identity/_evolution.md`.
- Set `last_reviewed: YYYY-MM-DD` in `now.md`.
- End with one paragraph: what changed, what stays open, what they decided, and the line from `python3 .claude/tools/learning_next.py --stats` (sessions held, filed, questions resolved).

## Notes

- The review is a sync, not a performance; it should feel like Argus reading them the week's mail.
- Structural decay (frontmatter, indexes, thresholds) gets flagged, not fixed in-review, unless the fix is one line.
- If the review exposes something worth a session of its own, suggest `/therapy`, `/cmv`, or `/decide` rather than doing it here.
