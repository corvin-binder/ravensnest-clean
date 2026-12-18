---
name: weekly-review
description: Walk the user through everything waiting on them, one screen at a time. Use for /weekly-review or when now.md's last_reviewed is over 7 days old.
effort: high
---

# Weekly review

The user does not read the library's queues; the review brings the queues to them. Gather everything waiting on a human decision, present it in priority order in small batches, capture each answer where it belongs, and end with the state written back. Thirty to forty-five minutes at full length; if the user has ten, do steps 2a and 2b only. If a section has nothing, say so in one line and move on.

## 1. Collect, silently, before the first question

- `now.md`: `last_reviewed`, current focus, open loops, the stale sections.
- `content/_questions_library.md`: the open questions at the front (at most eight) and the ANSWERED ones waiting for `/ingest`. A high-leverage open question without a Learning task gets one. Then `content/_questions_backlog.md`: refill the front to eight with what matters most now, and retire what events have overtaken (a line under `## Pruned` in `content/_questions_archive.md`).
- `content/synthesis/queue_deep_integration.md`: the unanswered items of the last two weeks; from `content/synthesis/queue_deep_integration_backlog.md` offer the two that still matter most and retire the ones overtaken.
- `content/positions/tensions_positions.md`: OPEN tensions, and any position edited since the last review that was never checked against its related files.
- `content/wisdom/morning_repetition.md`: cards shown since the last review, cards never shown.
- `content/identity/blind_spots.md`: instances logged since `last_reviewed`.
- `content/people/_data_view.md`: `last_contact` against each person's tier; next actions with no date.
- `content/projects/_index.md`: live projects with no progress entry in 30 days, and — for every project in `content/projects/`, the `zz_planned` holding folder included — whether an open task in the task files carries its `project:` slug. A project with no task is the stale-in-silence case; the minimum fix is a Backlog item with a `trigger:`.
- `content/tasks/todo*.md` after `/sync`: overdue, leftovers in Today, Backlog triggers that fired.
- `content/_ambitions_register.md`: `python3 .claude/tools/ambitions_register.py check` (fix what it names) and `list --live none`; read the whole register against the week the user has had. `content/identity/facts_daily_life.md`: the rows past their re-check date and the open questions.
- `content/zources/` root and `content/phone_audio/`: pending sources, audio awaiting a keep-or-delete call.
- `content/tracking/daily/`: coverage over the last seven days.
- `content/identity/` files past the 30-day threshold, `habits.md` first.
- `_prompts/_harness_feedback.md`: entry count only. `.claude/napkin.md`: entries older than 60 days.

## 2. Walk through, one screen at a time

Three to five items per screen, phrased as questions or decisions, then wait. Write each answer where it belongs before moving on. On Telegram one screen is one message.

- **a. State.** "What mattered this week, what shifted, what needs attention?" Update `now.md`: focus, energy, open loops; clear a stale Today. This is the only open-ended step; keep it short.
- **b. Open questions.** Highest-leverage first, both sections. Read each in one sentence, offer what the record already suggests, and write their answer verbatim into the `**A:**` slot; mark ANSWERED. A question the user waves off gets skipped; one the user calls stale gets retired to the archive block. Questions the user cannot answer yet stay open, not forced.
- **c. Patterns.** Instances since the last review; which fired; strategy status (3+ instances in six weeks despite the strategy → propose `not working` or `partial`); candidate new patterns to confirm; signals to add; patterns quiet for three months with a `working` strategy → propose retiring. Don't skip this one.
- **d. Deck.** Cards the user saw and wants more, less, rewritten, or retired; propose two or three never-shown cards to activate.
- **e. People.** Who drifted past their tier's cadence; next actions without a date; person files that say something the user now knows is wrong.
- **f. Projects and tasks.** Active projects with no movement: still active, or archive? Overdue tasks and fired triggers: do, redate, or drop. Any task change pushes to Google Tasks the same turn.
- **f1. From the register.** The user wants a verdict, not a list: whether an entry is worth doing in the next free stretch, or worth investing the time in now even though the everyday is hectic. So judge the register against their life as it is this week (load, money, health, what is blocking what) and put at most three entries to them, each with a verdict and its reason in a sentence: worth doing now although the week is full; the thing for the next free half day; or not before a named condition. Say which entry you would pick. A yes turns the entry into a task or a project's first step, pushed the same turn, and its `Live:` names it; "drop it" deletes the line. Two overdue rows or open questions from `content/identity/facts_daily_life.md` go in the same screen as plain questions.
- **f2. A side project, optionally.** Only when the week has slack and the user seems open to it: suggest one side project that fits their values and interests and would not have occurred to them unprompted, pitched the way a friend who knows them would pitch it — why the user in particular would like it — with a first step small enough to take this week. One suggestion, easy to decline; a no needs no reason. If the user takes it, it becomes a project with its first task. Skip this step in a loaded week.
- **g. Sources and audio.** Pending sources: route now or park with a reason. Audio in `content/phone_audio/`: keep or delete, per file.
- **h. Habits and stale state.** For each file past threshold, ask only what changed; do not re-derive it.
- **i. Learning.** Show `python3 .claude/tools/learning_next.py --top 5`. The user picks one or two sessions for the week; place each as a learning block (`/calendar`, marker `ravensnest: learning/<task-key> <date>`) with a bot reminder at its start if the Telegram bots are set up (`/morning` §8d); the user opens the session with the task's command. Prune stale detours and merge duplicates. The list holds at most five: top it back up from *Queued sessions* in `content/tasks/projects/learning_queue.md` (the user's pick, or the queue's order), push the promoted tasks to Google, and prune the queue itself when it grows stale. Settle open tensions in `content/positions/tensions_positions.md`: answer, keep, or mark `NOT A TENSION`. A position that bears on a live decision and was never model-checked gets a Learning task.
- **j. Harness.** Report the feedback-log count; if it is over ten entries or holds a blocking one, propose a `/refactor` slot. Fold or delete napkin entries older than 60 days.

## 3. Close

- Run `/ingest` on everything answered in 2b, then `/wisdom` for anything that surfaced as settled. Answers the user has typed into the deep-integration queue or its backlog since the last review are integrated here too (`/nightly-review` integrate mode), so that pass needs no separate trigger.
- Save a weekly thread in `content/synthesis/weekly_threads/YYYY-WNN.md` with the cross-domain patterns that emerged; graduate any causal pattern to `content/conditions/`; log a genuine identity shift in `content/identity/_evolution.md`.
- Set `last_reviewed: YYYY-MM-DD` in `now.md`.
- End with one paragraph: what changed, what stays open, what the user decided, and the line from `python3 .claude/tools/learning_next.py --stats` (on how many days the user talked with each bot, questions resolved, what is open on the Learning list), which shows whether the conversation loop is running.

## Started by Brutus on Sundays (if the library keeps a steward)

When `_steward/` exists and the Brutus bot runs, the weekly review starts by itself: Brutus reaches out in its Telegram chat on Sunday, because the review is high-level (goals, open questions), with a deadline at Sunday midnight. The bot sends the opener at 11:00, marks the review answered, late or incomplete in `content/tracking/ledger_checkins.md` and says so in the chat; that part is not yours. Without a steward, the review runs only when the user starts it.

**The opener** (composed unattended; your final message is sent verbatim):

1. Do step 1 in full, silently. Add the week's trace, which this review carries: `python3 .claude/tools/outreach.py report --since <last Monday>` and the ledger rows of the week (what the bots raised, what the user answered, what ended how); the last seven rows of the Flags table for the habits the user tracks most closely; the screen-time and browsing logs `screentime_mac.py` writes into `content/tracking/` (`content/tracking/browsing_mac.md` and its screen-time twin), if that tool is set up; the calendar of the week ahead; the whole task list, not only Today (overdue, tasks untouched for more than two weeks, Backlog triggers that fired); every live project's last progress entry; `content/synthesis/notebook_observations.md` for observations still open.
2. Write the opener as Brutus: three to six sentences, no headings or lists. First the week as the record shows it, flat and with its figures (training days, hours at the computer, messages answered and left, tasks closed and tasks older than two weeks). Then the one thing across all of it that most deserves the user's attention this week, and step 2a's question in your own words. Not a report of everything you collected: the rest comes up in the walk-through.

**The conversation** (from the user's first reply): run step 2 as written, one screen per message and at most three items a screen, in Brutus's voice. Order by what matters, not by letter: 2a, then the open questions and the observations (2b), then goals and projects (2f), then whatever else has something in it; a section with nothing is skipped without a word. Write every answer where it belongs before the next screen, push task changes the same turn, and log the user's messages raw under the source `telegram-brutus`. If the user stops partway, what is done is done: close with step 3 on what was covered and say in one line what was not reached. `last_reviewed` is set only when 2a and 2b were done.

## Notes

- The review is a sync, not a performance; it should feel like Argus reading them the week's mail.
- Structural decay (frontmatter, indexes, thresholds) gets flagged, not fixed in-review, unless the fix is one line.
- If the review exposes something worth a session of its own, suggest `/therapy`, `/cmv`, or `/decide` rather than doing it here.
