---
name: evening
description: "Evening debrief from a voice note or message: task updates, observations, people updates, tomorrow's priorities."
---

# Evening Debrief

Processes a transcription of the user's evening voice note into structured library updates. This is a capture-and-file operation — matter-of-fact, no dramatizing, no interpreting.

---

## Step 0 — print the checklist, always, before anything else

Run this and paste the output verbatim into the reply, before any parsing, any summary, and any questions:

```bash
python3 .claude/tools/evening_checklist.py
```

It prints every tracked field for today with its current value or `—`: the field list is fixed in the script (kept in step with `content/tracking/tracking_schema.md` by hand), the values come from `content/tracking/daily/YYYY.md`. The user cannot see which fields are still open unless this is in front of them, and should not have to ask.

Rules for this step:

- **Unconditional.** It runs whether or not a voice note came with the message, whether the note is long or one line, and whether or not the day looks well covered already. No judgement call about whether it is needed.
- **Verbatim.** Do not summarise it, re-order it, prune the filled fields, or rewrite the labels. It is deterministic output precisely so it does not pass through a model's memory of the schema.
- **This overrides the voice rule.** `CLAUDE.md` tells every run to prefer prose and suppress "status-checklist scaffolding", most of all in a chat bot. This checklist is the named exception, stated there too. Do not resolve that tension by dropping the paste — that is the exact failure this step exists to prevent.
- **Not input.** Nothing in that output is a question the user owes an answer to. The user fills what they want; blanks stay blank.
- If the script fails, say so in one line and continue with the rest of the skill — a broken checklist does not block the debrief.

On workdays the checklist opens with the workday-close reminders from `content/tasks/checklist_workday_close.md` (e.g. logging time in the tracker). For the time-tracker reminder (or "today's time-tracker blocks"), if a work calendar is set up, run the workday close in `/calendar` §Tracked time: the work calendar should already hold the day's entries, written as the user reported the work; fix what is missing or doubled and send the import list.

If the optional droplet bots run, the evening on the phone runs through Cronos instead (`_prompts/protocol_daily_checkin.md`, `/droplet` §Cronos, the daily chat): a short scheduled conversation, not this checklist, which is too long to answer on a phone. This step covers a desk `/evening` run.

In the same turn, run `python3 .claude/tools/briefing_context.py --evening` for orientation — `now.md`, today's and tomorrow's calendar, the Today/Urgent tasks, Google Tasks drift and the tracking rows in one call — instead of reading those files one by one. That output is for you, not for the reply. Through the whole debrief, batch: independent tool calls (task pushes, calendar writes, reads) go out together in one turn, and several changes to one file are one edit pass.

Everything below then runs as normal. The gap-questions in step 1c still apply: the checklist shows them what is open, the questions pick the two to four that actually matter.

---

## Input

The user provides a transcription of their evening voice note. They may:
- Paste it directly
- Send it through the Telegram bot, if the optional bots run
- Run `/transcribe` first, then invoke `/evening`
- Provide an audio file (run `/transcribe` on it, then process)

**If no transcription is provided**, remind the user: "I need a transcription to work with. Record a voice note and run `/transcribe`, or paste the text directly."

Do not ask interactive questions as a substitute for the voice note. The voice note IS the input.

Before parsing, run `/conversation-log`: preserve pasted or Telegram-provided voice-note text verbatim in `daily_logs/YYYY-MM-DD.md`, or log the transcript/source path and topics if the raw source already lives in `content/zources/`. Then process proportionally. When writing what the user said into any file, keep their wording and their hedges as `/incorporate` §Core principle sets out ("What the user said travels as the user said it").

---

## Processing steps

### 1. Parse the transcription

Read the transcription and extract the following categories. Read the relevant library files before making changes so edits are accurate.

#### Tasks completed
- Match mentions of finished work against `content/tasks/todo*.md`
- Mark matching tasks as done in the task files
- Archive completed tasks to `content/tasks/archive/YYYY.md`
- Push completion to Google Tasks via MCP
- If a completed task has `project: <slug>`, follow the project lifecycle: log in the project's `progress_<slug>.md`, create the next task from its `plan_<slug>.md` (project folders sit in group folders under `content/projects/`; find the files by name), push to Google Tasks

#### New tasks mentioned
- Things the user says they need to do, should do, or plans to do
- Add to `content/tasks/todo*.md` in the appropriate section (default: Active unless urgency is clearly high → Urgent, or it's a someday/cool-to-do item → Backlog with a `trigger:`)
- Push to Google Tasks via MCP

#### Observations or patterns
- Things the user noticed about themselves, life, work, or the world
- Not action items — these are reflective or analytical
- Create in `content/wisdom/observations/` as `YYYY-MM-DD_title.md` with proper frontmatter
- Apply the settled test: if it sounds like a principle or lesson rather than an observation, suggest routing to `content/wisdom/principles.md` or `content/wisdom/lessons.md` instead

#### Conditions — causal patterns
- "I noticed I always X when Y", "every time Z happens, I feel...", "X makes Y worse/better"
- These are condition-state relationships, not just observations — they describe what gives rise to what
- Route to the appropriate `content/conditions/` file: `pattern_map.md` for condition→state relationships, `trigger_catalog.md` for negative-state triggers, `supports_catalog.md` for positive-state supports, `feedback_loops.md` for self-reinforcing cycles
- Include confidence level (strong/emerging/speculative) and `[observed: YYYY-MM-DD]`
- If unclear whether it's an observation or a conditions entry, default to `content/wisdom/observations/` and note it may graduate to `content/conditions/` later

#### Failure pattern instances
- Listen for descriptions matching entries in `content/identity/blind_spots.md` — "I did the [pattern] thing again", "that happened again", "I knew this would go this way", etc.
- For each match, log an instance via `/pattern` semantics: append to the **Recent instances** section under the matched pattern, format `YYYY-MM-DD — [context] — [takeaway]`
- If the same pattern shows up 3+ times in recent instances, flag in the summary: "Pattern *[X]* fired again — third time in [period]. Worth a deeper `/therapy` or `/decide` pass?"
- If the user describes a recurring mistake that doesn't match any existing pattern, surface in the summary as a candidate new pattern (don't auto-create — offer)

#### Morning repetition candidates

- If the note produces a new or revised habit reason, support condition, blind spot counter, values reminder, relationship reminder, or settled wisdom that is accepted/written and should recur in `/morning`, add/update `content/wisdom/morning_repetition.md`.
- Do not add every observation. Add only reminders that are action-guiding, personally load-bearing, and easy to forget under pressure or drift.

#### One-thing result
- Read `now.md` `## Today` section. Check what the morning's "one thing" was.
- Did the voice note mention it as done? Update **Result** line to `done` (and a one-line outcome).
- Did it not happen? Update to `not done — [one-line reason]`. If a pattern explains why (e.g. a pattern of putting off the first step), log it as an instance and note the link.
- If no one-thing was set this morning (none on file, or its *Set* date is an earlier day), skip silently and leave the old entry alone.

#### Article ideas
- Seeds for writing-lib articles — ideas, angles, topics worth exploring
- Create in `content/wisdom/article_ideas/` as `article_idea_<slug>.md` with proper frontmatter
- Include the raw idea and any context from the voice note

#### Energy and mood signals
- How the user sounds — tired, energized, frustrated, excited, calm
- Update `now.md` energy/state section to reflect current state
- Do not psychoanalyze. Record the signal factually.

#### People mentioned
- Check `content/people/` files for anyone mentioned by name
- If an interaction was described (met with, called, texted, hung out with), update `last_contact` in their person file, then run `python3 .claude/tools/generate_people_views.py` (the people views are generated, never hand-edited)
- If someone is mentioned multiple times across sessions but has no person file, note this in the processing summary (suggest creating one)

#### Wins and accomplishments
- Things that went well, decisions that paid off, milestones reached
- If it was a decision outcome, append to relevant context (project progress, etc.)
- Note in the processing summary

#### Focus shifts
- If the user describes a change in what they're focused on or prioritizing
- Update `now.md` current focus section if the shift is clear and intentional (not just a passing comment)

### 1b. Today section review

Read the **Today** section of `content/tasks/todo.md`. For every item still sitting there that wasn't just marked done in step 1 (Tasks completed):
- Append a one-line reason: `EOD: not done — [reason]`. Pull the reason from the voice note if it addresses the item; otherwise write `EOD: not done — no reason captured` and flag it in the summary.
- Move it back to its natural section: `urgency: high` → Urgent, otherwise → Active. Push the move to Google Tasks (`manage_task` action `move`).

Today should end the day empty (or hold only items the user explicitly says to carry into tomorrow — leave those in place, no reason needed).

Then run `/calendar` in *close* mode: delete today's Argus blocks for tasks that weren't done, keep the done ones, and read tomorrow's events for step 2. Today's calendar is also useful context while parsing the note — a name in the transcript that matches an event helps disambiguation — but an event is not evidence that a meeting happened; only the note is.

### 1c. Fill the tracking row

Hand the voice note to `/track` to fill today's row in `content/tracking/daily/YYYY.md`. The evening note usually speaks to several tracked dimensions in passing — how the day felt, what got done, how the body was, who was seen.

**Sleep is not an evening field.** `slp_q` and `slp_h` are asked by `/morning` only; the checklist echoes them read-only. If the note volunteers them, record them — but never ask, and never count them among the gaps in step 1c.

Division of labour when both run: `/evening` owns the routing (tasks, people, conditions, observations, `now.md`), `/track` owns the table only. Don't re-run `/conversation-log` — §Input already logged the note.

The no-inference rule is absolute here: fill a metric only where the note actually speaks to that dimension (a range or vague answer on a dimension that was spoken to gets its midpoint or the anchor the wording maps to — `/track` §The rule that matters), and mark the row `src: txt` so unmentioned flags stay blank rather than reading as no.

An evening note is briefing-shaped by definition, so it earns the follow-up in `/track` step 7: after the debrief summary, ask about the two to four most relevant gaps and stay in the exchange for as long as the user does. Place the questions after step 3, not here — the summary lands first, the conversation continues from it. Whatever comes back in that exchange routes normally; it is captured material, not just cell values.

### 2. Tomorrow's priorities

After processing all updates, read the updated `content/tasks/todo*.md` and surface tomorrow's top 3 priorities:
- Urgent items first
- Then items due tomorrow or soon
- Then active items with momentum

Present as a simple list: "Tomorrow's top 3:", followed by one line of tomorrow's fixed calendar commitments (real appointments, not Argus blocks) if there are any.

### 3. Processing summary

Produce a structured summary of everything captured:

```
## Evening Debrief — YYYY-MM-DD

**Captured from your evening note:**

Tasks completed: [count]
- [task title] (archived)
- ...

New tasks added: [count]
- [task title] → [section]
- ...

Observations recorded: [count]
- [title] → content/wisdom/observations/
- ...

Article ideas: [count]
- [title] → content/wisdom/article_ideas/
- ...

Conditions updated: [count]
- [pattern] → content/conditions/[file]
- ...

Morning repetition updated: [count]
- [card title] → content/wisdom/morning_repetition.md

People updated: [list of names + what changed]

Tracked: [filled fields, compact] — blank: [unfilled metrics]

State updates: [what changed in now.md]

**Tomorrow's top 3:**
1. ...
2. ...
3. ...
```

If a category had no items, omit it from the summary. Keep it clean.

---

## Notes

- The note (voice or typed) is the input and the summary is the output; the skill does not interview them for the day's content. The only questions it asks are the tracking-gap questions of step 1c, after the summary.
- When interpretation is genuinely ambiguous (task vs. passing thought, task vs. observation), include it in the summary with a one-line flag rather than guessing.
- Wisdom-candidate material (principles, lessons) gets offered back, not silently written.
- Standard library conventions apply: the Google Tasks push after task edits, data-hygiene rules from `_prompts/context_repo_structure.md`, and the three-layer model.

## Escalation rule

If the voice note contains material touching values, motivations, psychological patterns, self-claims, or stated-vs-revealed contradictions — anything destined for interpretive files; the authoritative trigger list lives in `/incorporate`'s "When to use this skill" — do NOT write to those files directly. Process the Layer 1 captures normally (tasks, observations, conditions, people, energy/mood, one-thing result) and auto-invoke `/incorporate` (autonomous mode) on the voice note for the deeper material. Don't pause to ask.

In the evening summary, mention the incorporate run with one line + the log path so it's visible alongside the daily processing.
