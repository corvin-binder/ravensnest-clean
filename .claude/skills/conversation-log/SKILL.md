---
name: conversation-log
description: Append the user's substantive input verbatim to daily_logs/YYYY-MM-DD.md before routing it elsewhere.
---

# Conversation Log

Maintain the raw reference layer for "what was talked about when." This is a lightweight append-only corpus, not an interpretation surface.

## Trigger

Use whenever the user shares substantive information or user-authored text is about to be ingested:
- Day dumps, plans, tasks, completions, reminders
- People updates, interactions, relationship context
- Mood, energy, focus, body, health, or current-state signals
- Reflections, patterns, lessons, uncertainties, questions
- Preferences about how this repo or the agent should work
- Answers in `_questions_library.md` before `/ingest` integrates them
- `/morning`, `/evening`, `/debrief`, `/ingest`, and `/incorporate` inputs, including text received through the Telegram bot
- Original user-authored text that will be summarized, interpreted, or routed into structured files

Do not log:
- Purely mechanical commands with no new information
- Secrets, credentials, tokens, private keys, or `.env` contents
- Long third-party articles or documents pasted for analysis; store or reference them through `content/zources/` instead
- Assistant/tool output unless the user explicitly wants it preserved

For user-authored long transcripts or notes, preserve the original text verbatim in the daily log when it came through chat or Telegram. If the full raw source already exists as a file in `content/zources/` or `content/zources/processed/`, the daily log may store the path, timestamp, and topics instead of duplicating the whole file, but the raw text must remain greppable somewhere in the repo.

## Destination

One file per local date:

`daily_logs/YYYY-MM-DD.md`

If the file does not exist, create it with standard frontmatter:

```markdown
---
title: Daily Log - YYYY-MM-DD
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Daily Log - YYYY-MM-DD
```

Update `last_updated` on every append.

## Entry Format

Use local time with offset, read from the clock (`TZ="${RAVENSNEST_TZ:-UTC}" date '+%H:%M %z'`, your time zone), never estimated. Keep the summary compact; the raw note is never shortened, excerpted or tidied, because it is the only copy of what the user said.

```markdown
## HH:MM +ZZZZ - <source> - <short title>

Tags: names first (people, project slugs), then one to three domains, all from `_tags.md`
Routing: task/person/now/wisdom/conditions/incorporate/none

<Brief neutral summary, one to three sentences.>

Raw user note:

> <verbatim user-provided content>
```

Use source labels such as `chat`, `telegram`, `questions`, `morning`, `evening`, `debrief`, `ingest`, or `incorporate`.

For answered question batches, preserve the question heading, prompt, target, and answer text:

```markdown
Raw answered question:

> ### Q-011 ANSWERED — Current focus and state -> `now.md`
> Main work right now...
>
> A: <verbatim answer>
```

For long multi-message dumps, either:
- append each substantive chunk as its own entry, or
- append one consolidated entry if the chunks are part of the same capture.

## Routing Rule

Log broadly, promote narrowly.

The daily log is enough for reference and search. It does not itself justify edits to `content/identity/`, `content/wisdom/`, `content/conditions/`, `content/people/`, `now.md`, or `content/tasks/todo*.md`. After logging, route content through the normal workflow: tasks to `content/tasks/todo*.md`, people facts to `content/people/`, state to `now.md`, patterns to `content/conditions/`, and self-model-shifting material through `/incorporate`.

If a mention is ambiguous, preserve it in the daily log and summarize it as a candidate rather than promoting it.
