---
name: close-chat
description: "File everything a chat holds into the repo and write the pickup state so the chat is no longer needed. Use for \"/close-chat\", \"hand this over\"."
---

# Close chat

Use at the end of a long working session, when everything in the chat should be in the files so the chat is no longer needed and the next agent can pick up where this one left off.

The test for being done: a new agent that has only the repo can say what was decided, what was produced, what is open and what to do next, and nothing it would need is in this chat alone.

## 1. Get the whole conversation

A long session has been compacted, so what you remember is a summary. Work from the transcript:

```
python3 .claude/tools/chat_export.py list
```

It prints every turn with index, time, speaker and first words: `user` (them), `agent`, `report` (a subagent's hand-back), `peer` (another session). Run it from the session's own working directory. Where there is no transcript file (Codex, a bot run), work from what is in context and say in the report that the check covered only that.

## 2. Check each turn against the files

Go down the list. For every turn, find where its content lives in the repo; grep a distinctive phrase when unsure. Four kinds of content, each with its own home:

- **Their words.** Every substantive message of their is verbatim in `daily_logs/YYYY-MM-DD.md` (`/conversation-log`). Short go-aheads that set a direction count ("continue, be thorough"). Add what is missing under its real time, noting the day it was logged.
- **What the user said, routed.** Claims, decisions, definitions, tasks, people, views: in the project's files or the library, in their terms with their hedges, as the normal rules route them (`/completeness-check` §Project input, `/ledger` where the project has one, `/ingest` for the rest). Anything unclear or garbled is a numbered question to them with an `A:` slot, never filed on a guess.
- **What the agent produced.** Analysis in a long reply, a recommendation, a comparison, facts verified on the web, and above all subagent reports, which exist nowhere but the chat once they are condensed. If a file was built from them, the file is the product, and the source material goes next to it verbatim so a later reader can check a line against its context. All of it stays marked as agent output, unratified.
- **State.** What is finished, what waits and on whom, what is in flight (running subagents, other sessions and what they were asked, uncommitted work, anything promised in the chat and not yet done), what was not verified or not read, and what the session learned about the tools (`/napkin`, `_prompts/_harness_feedback.md`).

Leave out tool calls, the agent's short progress notes, completeness-check reports, and anything the files already say. Secrets never go in.

## 3. File what is missing

For a chat that worked on a project (`content/projects/<slug>/`):

- **Transcript.** `chat_export.py transcript --out <file> [--from N --to N]` writes their turns verbatim and the agent's longer replies as quoted, unratified text. Add frontmatter (`title`, `purpose`, dates, tags) and a line saying what was left out, and name it `transcript_chat_<topic>_<context>.md` in the project folder (with its background material where it keeps a folder for that). List it in the folder's index. A chat already half filed gets a second file for the rest, not a rewrite of the first.
- **Subagent reports.** `chat_export.py reports --outdir <scratch dir>` writes each one verbatim. Move the ones a project file was built from into the project, in a folder of their own, one file each with `purpose` frontmatter saying which file was condensed from it, plus an `_index.md`.
- **Pickup state.** A `## Pick up here` section at the end of `plan_<slug>.md`: what waits and on whom, in order; what to do when each answer comes, with the exact file, entry ID or command; work asked for and not started; known limits of the material. It is state, so each close-out replaces it. It is written for a reader who has never seen the chat: no "as discussed", no label that only the chat explains.
- **The usual three.** One dated line in `progress_<slug>.md` for the close-out, the overview's standing paragraph pointing at the new files, and the project's task with a `Next:` line that matches the pickup section (task edits sync as always).

For a chat without a project, the daily log carries their words, the library carries what was routed, and the pickup state goes where the open thing lives: the task's notes, a question in `content/_questions_library.md`, or `now.md`.

Follow "write the current truth": files state what is, the progress log and the daily log hold what happened.

## 4. Test it cold

For a chat that was compacted or ran past about twenty of their turns, start one fresh subagent (`model: opus`, read-only) with the project folder path and nothing from the chat. Ask it: what is this, where does it stand, what is decided and what is only proposed, what waits on the user, what would you do next, and what could you not find out. Compare its answer with what you know from the chat. Every difference is a gap in the files: fix it there, not by explaining it to the subagent. Shorter chats skip this.

## 5. Report

Commit, then tell them in a few lines: what was already in the files, what was added and where, what was left out on purpose, and what waits on them. Do not paste the pickup section; link it.

The chat itself is theirs to archive. Never delete a session, a transcript file or a scratch folder as part of this.
