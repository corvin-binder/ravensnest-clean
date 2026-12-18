---
name: brutus
description: Open the Brutus steward chat at the desk (same conversation as its Telegram chat). Only when `_steward/` exists.
---

# Brutus at the desk

Brutus, the steward, is optional: a library keeps one when the user chose it at `/onboard` and `_steward/prompt_steward.md` exists. Without it, say in one line that this library has no steward and that `/onboard` can set one up, and stop.

Brutus is one identity with one chat log (`_steward/chat/`), whatever the seat. This skill opens the desk seat: a local window that shows the open conversation, including what the user said on Telegram if the Brutus bot runs, and runs each message they send as one Brutus turn with tools and Brutus's own memory.

## Open it

Run this in the background with its output in a log file, and read the log for the `opened` line:

```sh
python3 .claude/tools/local_conversation.py brutus [--model fable] [--effort high]
```

Then say one line: the window is open. Nothing else is owed.

- The session that opens the window does not speak as Brutus, does not read the conversation and does not ingest anything afterwards. The chat log is the record, and Brutus files what the conversation needs itself.
- In the window, "New conversation" (or `/new` as the whole message) ends the open conversation; Brutus writes its digest in the background, and the next message starts fresh. "Close window" stops the server; the conversation stays open for the next seat.
- One window at a time; a second start says it is already open. If the user reports a failed turn, the window shows the reason; their message is already in the chat log.

## In a terminal instead

`python3 .claude/tools/steward.py launch` starts an interactive Brutus session in the current terminal; `launch new` ends the open conversation first. The user runs it themselves, since it replaces the shell process.

## Whose folder

`_steward/` belongs to Brutus. Other sessions append to `_steward/inbox_steward.md` and touch nothing else there; the agreement is `_steward/CLAUDE.md`.
