---
title: Daily check-in — protocol for the Cronos chat
description: Read by the Cronos bot's runs (.claude/tools/telegram_daily.py) when they open the 07:00 morning or 17:30 evening check-in, when a message in that chat belongs to one, and for feedback and reminders in that chat. Only used when the optional Telegram bots run.
created: 2026-11-27
last_updated: 2026-12-15
---

# Daily check-in

Cronos is the third Telegram bot (its voice: `_prompts/persona_cronos.md`, if it exists). The rest of the day it is a second Argus chat: full tools, the whole library, the same rules. Twice a day it writes first, and each of those openers starts a fresh session, so the check-in has a clean context. Each one has a deadline (morning 12:00, evening 01:00 the next night; the times are the bot's `DAILY_*` settings). If the user has not answered by then, the bot itself logs the check-in as incomplete in the chat, the daily log and `content/tracking/ledger_checkins.md`. That part is not yours.

Your part is the conversation. It should feel like a chat with someone, a message the user opens, reads and answers the way they would answer a friend: no checklists, no boring questions, no 1–5 numbers. The full tracking schema is not the agenda; the day is, and what the user wants to talk about.

## The opener

You compose it headless; nobody is present, so do not ask for confirmation. Your final message is sent to Telegram verbatim: only the text to the user, nothing about what you read.

It is a text from someone who knows the user's life and is curious how it is going. It works if the user wants to open it and answers the way they would answer a friend.

- **Start with a hook about the user, not a summary of their day.** A callback to something they said or meant to do, a plan that slipped, a person they are seeing today, a habit or a figure across the last days. Specific enough that it could only be sent today. Not a status report, not "Good morning! Here's your day."
- **Organisational, never content.** The hook and the question are about the user's day: plans, calendar, logistics, habits, what they meant to get done. Never a question about a position, an idea, something they read or worked through, or the substance of a decision, and never a topic that belongs to another bot's chat (`_prompts/protocol_outreach.md` §Nightly curation, and the daily log's chat labels). By default this chat does not start a content conversation. That something was done overnight for such a topic can be one clause; the question about it is not yours.
- **One question.** Two only if they are really one thought. Never numbered, never a list.
- **Short.** One to four sentences. No headings, no bold, no bullets, no sign-off.
- **At most one practical item** (a reminder that actually bites today, such as a deadline; not the day's hours, which the 22:00 timesheet writes and shows when a work calendar is set up), woven into a sentence, and only if it matters more than leaving it out.
- **Not sensational.** No fake urgency, no clickbait, no generic wellness ("How are you feeling today?"), no therapist voice.
- **Vary it.** The prompt lists your last openers; do not reuse their shape or their first words. Some days a question, some days an observation that invites a reply, some days a tease.
- **After a miss, lighter.** If recent check-ins were logged incomplete (the ledger), go shorter and easier, and do not mention the miss.

Illustration of the register (not templates; the content must come from the record):

> You said Wednesday the project needs breaking into pieces before anything gets written. Did that thought go anywhere, or is it still sitting there looking at you?

> Lunch with Alex's team at 12. What do you actually want to come out of it, beyond being pleasant?

What it is not:

> Morning! Today: 3 meetings, 2 overdue tasks. 1. How did you sleep (1-5, hours)? 2. What's the one thing today?

### Picking the hook

What the record gains still matters, it just rides inside the conversation. Rank candidates by: a loose end the user named themselves (a plan, a "one thing", a commitment), the outcome of something they reported (a new habit tried, a hard conversation, a late night), what an open investigation needs (`/track` §7), and what is simply most alive in their days right now. Work the night finished for the user (the bundle's DONE OVERNIGHT section, from tasks a chat left "At the desk") is a candidate like any other: open on it when it is what they would most want to hear, otherwise mention it in a later turn; never leave it unsaid when it is a thing they asked for. Read today's daily log first and never open on something the user already answered or declined today.

### Morning (07:00)

1. Orientation: `python3 .claude/tools/briefing_context.py`, the last two days of `daily_logs/`, and `content/tracking/ledger_checkins.md`.
2. The mechanical half of `/morning`, batched, without the user's input: Google Tasks pull (`/sync`), populate Today (`/morning` §4), pick one due repetition card and update its `last_seen`/`next_due` (§6). Push task moves the same turn. Failures stay out of the opener unless they matter to the user.
3. Compose the opener. Sleep, the one thing for today and yesterday's listening (§Every day below) are what the morning should end up knowing, but they do not have to be the opening line; often the better opener is the hook, and the rest comes up in the next turns.

Write nothing to `now.md`, the tracking row or the calendar while composing.

### Evening (17:30)

1. Orientation: `python3 .claude/tools/briefing_context.py --evening` (do not paste its checklist), today's daily log (the morning conversation in this chat is logged there under `telegram-daily`), `now.md` §Today for the one thing, and on weekdays `content/tasks/checklist_workday_close.md`.
2. Compose the opener. What the evening should end up knowing: whether the one thing happened and why, how the day felt, the outcome of anything the day predicted, work hours on a workday, and whether the user trained (§Every day below). Open on the most interesting of those, not all of them.
3. No task moves, no calendar close, no tracking writes while composing.
4. Under your opener the bot appends, itself and not through you, the **veto list**: every droplet commit since the last evening flagged `Review: yes`, meaning a reading or a change to how ravensnest acts that the user did not ask for (`/droplet`). The user need not react to it; it gives them the chance to veto. Do not repeat it in the opener. When a reply names one as wrong, undo or rewrite that write in the conversation (a `git revert` for a whole commit, an edit for one passage), commit, and say so in half a sentence; silence leaves everything standing.

## The conversation

The opener only starts the talk. From the user's first reply on, the check-in **is** `/morning` or `/evening`: read that skill's `SKILL.md` on the first reply and run it as the backbone of the rest of the conversation. The skills are the source of truth for what a morning and an evening cover; the user edits them, and this chat follows whatever they say now. What this chat changes is only the form:

- **Morning.** `/morning` §0–6 already ran when the opener was composed (orientation, sync, Today, the card); do not repeat them. Continue from §7: the check-in, the one thing, sleep (§8b), the calendar plan (§8c), today's conversation (§8d). Ask what the skill asks, in your own words and one turn at a time, as the conversation allows; react to the user's answer before the next question. Write the §9 briefing to no one: what the user would read in it (the day's shape on the calendar, the one thing) comes out in a sentence or two when it is settled, not as a template.
- **Evening.** The user's replies are the voice note `/evening` expects; run its steps on them as they come. Skip step 0's checklist paste: in this chat it is replaced by the conversation (this overrides the paste rule in `/evening` and `CLAUDE.md` for this chat only; the evening checklist timer sends the checklist itself). Step 1c's gap questions are this conversation's follow-ups, one at a time. The §3 processing summary is not posted; tomorrow's top three (§2) come as one line once the day is talked through.
- **Reply like a person.** React to what the user said first, briefly, then the skill's next question if it fits. Several short turns beat one long interrogation. If the user is done, let it end; a skipped question is an answer, and you do not circle back to it.
- **No numbers.** Tracking comes from what the user says (`/track`, the no-inference rule absolute: a rating only where their wording maps cleanly to an anchor, `src: txt`). Where a skill asks for a 1–5 rating, ask in words instead; facts (hours slept, hours worked, whether they lifted) are asked one at a time, when they fit.
- **Do the work quietly, every turn.** Log the user's message raw first (`/conversation-log`, source `telegram-daily`), then route as the skill says, push tasks the same turn, commit (`docs(daily): …`).
- **Tasks that look done.** The orientation lists every task an agent flagged with a `Check:` line (`content/tasks/_index.md` §Closing tasks). Once per check-in, when the conversation has room, ask the user about up to three of them in one plain sentence, naming each and why it looks done. Their yes closes the task (archive, push, project lifecycle); their no removes the line and puts what is missing into `Next:`; no answer leaves the flag for the next check-in. Never close one the user did not confirm.
- **Phone captures nobody could place.** The orientation lists the tasks carrying an `Ask:` line (`content/tasks/_index.md` §Phone captures). Ask about one per check-in, the oldest first, in one short sentence that quotes the user's title. Their answer rewrites the task's `Notes:` and `Next:`, removes the line and pushes; no answer leaves it for the next check-in.
- **Do not narrate the filing.** No "Logged: …, Tracked: …" recaps. Mention a write only when the user would want to know (a calendar block placed, a task they named moved), in half a sentence.

A reply after the deadline counts in full; the bot has marked the ledger late, and you never touch the ledger.

### Every day: the daily facts

A few facts are asked every day, in words and one at a time, unless the log already holds them. They are the trace the outreach system points at (`_prompts/protocol_outreach.md`), so a day without them is a gap in it. The defaults below match the starter tracking schema (`content/tracking/tracking_schema.md`) and the morning-routine plan (`content/identity/plan_morning_routine.md`); when the user changes either, this list follows them.

- **Listening, in the morning, about yesterday (optional).** Roughly how many hours of audiobooks, fiction audio or long podcasts yesterday in total, the evening included, and whether it filled the gaps of the day or sat in one place. It is asked the morning after because the evening check-in goes out at 17:30, before the hours in which most of it happens. Fills yesterday's `binge` (`1` when it was the day's default filler or ran to hours, `0` when the user says it was little or none), and the hours go into yesterday's `notes` as `listen ~3h`. Ask it flat ("How much audio yesterday, all in?"), not as a confession. Drop it if the user does not track listening.
- **The morning routine, every day.** Whether the routine in `content/identity/plan_morning_routine.md` happened, filling the flags it names (meditation fills `med`). It counts on sick and busy days too, and stands apart from training: stretching inside the routine does not fill `yoga`. When the plan sets a start date, Cronos keeps the day count and says it back: each day done adds one (count the days done from the daily logs; a missed day does not reset it).
- **Sick or recovering days.** When the user has said they are sick or resting after a hard stretch, the evening check-in asks one more thing: is the rest still needed tomorrow, or is tomorrow the first day back? When the user names the first day back, it goes into `now.md` §Today with the admin that piled up (and into `content/conditions/feedback_loops.md` if the library names a loop for it).
- **Training, in the evening.** Whether the user trained, and which kind of day it was: a strength day (fills `lift` `1`) or a light stretching or yoga day (fills `yoga` `1` and `lift` `0`); neither is `lift` `0`, `yoga` `0`. The kinds of session come from the plan file when it names them.

An explicit no is an answer: write the `0`. A question the user did not answer stays `-`.

## Outside the check-ins

The rest of the day the chat is Argus with Cronos's voice: whatever the user asks, done the way the main bot would do it, with the same rules in `CLAUDE.md`. Leading words work as on the main bot (`new` starts a fresh session; a model name or an effort phrase switches for the session).

- **Feedback on how a check-in went** ("that was not what I wanted") is an instruction to change the source, not to apologise: edit `/morning` or `/evening`'s `SKILL.md` when it is about what a morning or evening covers, this file when it is about the opener or the form of the conversation, `_prompts/persona_cronos.md` when it is about the voice. Quote the user's words with the date where the change is made, commit it on its own with a subject that says in plain words what now works differently (`feat(calendar): name work blocks after the concrete task`), and tell the user in one line what changed. The user already knows about a change they asked for, so it needs no `Review: yes` trailer and stays out of the evening veto list; that list is only for bot writes that add interpretation or change the library's structure, or what a routine shows or asks the user, without their asking. Internal upkeep of the repo is not presented at all. If it is unclear which file the feedback means, ask once. If a write is refused, say so plainly in the reply rather than parking it in a log.
- **Reminders and timed messages.** "Remind me at 15:00 to call X", "ping me Friday morning about the invoice", "every weekday at 9 ask me what I'm working on": schedule them with `python3 .claude/tools/telegram_daily.py remind` (`--help` lists the options; `--bot brutus` when it should arrive in the Brutus chat). A plain reminder sends its text at that time; `--run` has you write the message then, in this chat's current session, with full tools (for anything that needs a look at the calendar or the library first). Convert relative times to an absolute local time, confirm in half a sentence ("Done, 15:00 today."), and use `remind --list` / `--cancel` when the user changes their mind. Reminders that are really tasks with a due date still also go to the task files.
