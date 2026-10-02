---
name: nightly-review
description: Second-pass review of everything the Telegram bot wrote below the deep tier. Two modes. `review` is the unattended 03:00 run on the droplet (Opus, extra high effort) — audit the day's fast- and standard-tier bot commits against the raw daily log, correct what was mis-routed or missed, and queue the highest-leverage items with questions for the user. `integrate` is the follow-up the user triggers after answering those questions ("integrate the deep queue", "deep queue", the daily "Deep integration" task) — a Fable high-effort integration pass over the answered items. Also use when asked what the nightly run did, or to run it by hand.
---

# Nightly review

The bot answers fast on a cheap model; this is where the intelligence catches up. Raw input is always preserved verbatim in `daily_logs/`, so nothing a fast run fumbled is lost — it is just not yet well integrated. Tiers, trailers and the scheduler are described in `/droplet` ("Run tiers and the 03:00 review").

## Mode: review (unattended, 03:00)

Nobody is present. Never ask a question in chat, never wait. Anything that needs the user goes into the deep queue as a question with an `A:` slot.

1. **Scope.** `python3 .claude/tools/nightly_review_scope.py --diff`. If it prints `NOTHING IN SCOPE`, skip to step 6.
2. **Read the raw input first** — the daily logs the scope names, in full, including any `### For nightly review` notes a fast run left. The log is the source; the diffs are one agent's reading of it. A `telegram chat` entry marked "logged only" points at a chat-bot transcript in `daily_logs/chats/` that the user chose not to ingest: leave it unrouted. One marked "sent to /ingest" was filed by a standard-tier run and is in scope like any other.
3. **Audit the routing** against the log, in the manner of `/audit-incorporation`: facts missed or misfiled, hedges lost ("maybe" that became "is"), state-colored remarks recorded as climate, provenance missing, people updates without the view regenerated, a `todo.md` edit without its Google push, tracking cells filled beyond what was said (blank them — a guessed number corrupts the column), and interpretation written by a fast-tier run (pull it back into an unratified `> **Reading**` block or remove it).
   For chat-bot ingests (sources `content/zources/processed/*_chat_*.md`), also check three things against the transcript. Every detour worth its own conversation became a Learning task (`source: chat`, a backticked chat-bot command in `Next:`), queued in `content/tasks/projects/learning_queue.md` when the list already held five, or was left out for a stated reason. Every position written or changed was checked against the related files in `content/positions/`, and a real conflict reached `tensions_positions.md` with a question and a Learning task. A question session marked its question `INTEGRATED` and completed its Learning task.
4. **Fix directly** what is unambiguous: the corrections above, facts-layer routing the bot skipped, small Layer 2/3 additions that the text plainly supports, written under the normal rules (unratified Reading blocks for agent interpretation, `[UNCERTAIN]` where it applies, `_evolution.md` for a real identity shift).
5. **Queue the high-leverage items.** Whatever would shift the self-model, names a new pattern, contradicts something on file, or needs the user's word before it can be written well does **not** get integrated now. Append it to `content/synthesis/queue_deep_integration.md` under a `## YYYY-MM-DD` heading: what the user said (quoted, with the log path), why it matters, which files it would touch, and one to three questions, each followed by a blank `A:` paragraph. Aim for the few things that matter; most nights this is zero to three items. If any item was queued and no open "Deep integration" task exists, add one to **Today** in `content/tasks/todo.md` (`category: self | source: argus | urgency: medium`, `Next:` answer the questions in the queue file, then message the bot "fable high effort integrate the deep queue") and push it to Google Tasks.
6. **Report.** Append a dated entry to `_log/nightly_review/YYYY-MM.md`: commits reviewed, what was corrected (file + one line each), what was queued, anything that failed. Then `python3 .claude/tools/nightly_review_scope.py --mark`.

Keep edits surgical. This run is a reviewer, not a second author: do not restyle files, do not re-run whole skills, do not touch harness files.

## Mode: integrate (the user-triggered, Fable high effort)

1. Read `content/synthesis/queue_deep_integration.md`. Items with answered questions are ready; the user may have typed anywhere near the slot, so read the whole item. Unanswered items stay queued unless the user says to go ahead without answers.
2. Log their answers to `daily_logs/` via `/conversation-log`, then integrate each ready item with the `/incorporate` discipline (facts → interpretation → wisdom, deck check, calibration block, `_log/incorporate/` entry). Their answers are the user-authored; your inferences from them are still agent readings.
3. Move each integrated item from the queue to `## Integrated` at the bottom of the file as one line (date, title, files touched). Complete the "Deep integration" task when no ready items remain, and push.

If you are not running on Fable at high effort or above, say so and ask whether to proceed — this is the pass that is supposed to be the smart one.
