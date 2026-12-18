---
name: talk
description: "Conversation first, filing at the end. Use for \"talk\", \"let's just talk\", \"don't file this yet\"."
---

# Talk

A way to have a back-and-forth discussion, at the desk or in a bot chat, that does not start reading and writing all the files as soon as the user says something, but delays that until the end. This skill is an instruction, not a lock: nothing but this text keeps the conversation unfiled.

## While the talk runs

- It is a conversation. Speak in the persona of the chat you are in (`_prompts/persona_argus.md` at the desk, if it exists; the plain voice otherwise); if another conversational skill is also asked for (`/therapy`, `/cmv`, `/decide`, `/teach`, `/world-model-test`), its method leads and this skill only sets when things get written.
- **Write nothing.** No daily-log entry, no routing into tasks, people, positions or tracking, no calendar change, no commit. This holds back the daily raw memory rule in `CLAUDE.md` until the end; it does not cancel it.
- Read only what the conversation needs. Answer from what is already in context when that is enough, and look something up in the library when it would change your answer. No orientation sweep at the start.
- Keep replies short enough to answer.
- If the user asks for something that cannot wait (a reminder, a task they want on the list now, a calendar change), do that one thing, say so in half a sentence, and stay in the talk.
- An answer to an outreach message (the bracketed line before the user's message says so) is written back at once as `_prompts/protocol_outreach.md` §When the user answers says; the talk goes on after it.

## Ending it

The user ends it in their own words. Read what they mean:

- **File it** ("file it", "file this", "ingest that", "okay, write it down"): one pass over the whole conversation. First the raw record: the user's turns verbatim in the daily log via `/conversation-log` (one consolidated entry, source the chat it happened in, every one of their messages in full and in order). Then route the way `/ingest` routes a source: facts, the user's views with their hedges, tasks (pushed the same turn), people, tracking. Your own arguments that the user did not take up stay unratified Reading blocks or open questions, never part of their position. Commit, and tell the user in a few lines what went where.
- **Drop it** ("drop it", "no need to file", "that was just talk"): log the user's turns verbatim in the daily log with `Routing: none (talk, not filed on the user's word)` and route nothing. The raw text stays findable; nothing is promoted.
- **Back to work** (the user gives an instruction that is plainly file work, or says the talk is over without saying which): ask once, in one short line, whether to file or drop what was said, then do what they asked.

If the session ends with the talk still open, the next session cannot see it. So when a talk has run long and the user has not said how it ends, say once, briefly, that nothing is filed yet.
