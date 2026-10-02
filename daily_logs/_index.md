---
title: Daily Logs Index
created: 2026-08-20
last_updated: 2026-08-20
---

# daily_logs/

Append-only raw memory. One file per local date: `YYYY-MM-DD.md`.

This is the **reference layer**, not an interpretation surface. It preserves what was actually said, in the user's own words, before anything routes it anywhere else. Written by `/conversation-log`, which runs before or alongside `/morning`, `/evening`, `/debrief`, `/ingest`, and `/incorporate`.

**Log broadly, promote narrowly.** A mention landing here does not change `content/identity/`, `content/wisdom/`, `content/people/`, `content/conditions/`, `now.md`, or `content/tasks/` — those change only when their own workflow justifies it. The value of this folder is search, chronology, and later frequency analysis: *"what did I do that day?"* and *"how often did this come up?"*

## What goes in

- Day dumps, plans, tasks, completions, reminders
- People updates, interactions, relationship context
- Mood, energy, focus, body, health, current-state signals
- Reflections, patterns, lessons, uncertainties, questions
- Preferences about how this repo or the agent should work
- Answers written into `content/_questions_library.md`, before `/ingest` integrates them
- Any original user-authored text that will be summarized, interpreted, or routed

## What stays out

- Agent output. This is a record of user input, not of replies.
- Full transcripts of processed audio — those live in `content/zources/`. Log a pointer instead.
- Anything already captured verbatim elsewhere; reference the path.

## File shape

```markdown
---
title: 2026-08-20
date: 2026-08-20
---

## 09:14 — morning
<the user's own words>

## 17:02 — /debrief (call with X)
<the user's own words>
```

Timestamped sections, newest appended at the bottom. Tag each with its entry point so the chronology stays readable.

## chats/

Full transcripts of chat-bot conversations (`.claude/tools/telegram_chat.py`), agent turns included, one file per chat, each referenced from its day's log. They are logged, not ingested: the user sends `/ingest` in the chat when one should be filed, which moves the transcript to `content/zources/`.
