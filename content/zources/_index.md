---
title: Zources Index
purpose: "Where raw sources land and how far each has been worked through; read by /ingest, /incorporate, /transcribe and /weekly-review."
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Zources

Raw source inputs: transcripts, pasted notes, documents, exported chats, anything you want worked into the library. The body of a source stays as delivered; a calibration block or a short note above it may record stated context and limitations.

Three folders, by how far a source has been worked through. Most sources are not worth an intense pass, so a source that did not get the thorough one sits in its own folder until it does.

- **Root is pending.** A file here has been saved and not yet routed. `/weekly-review` lists what is waiting.
- **`processed/` is routed in conversation.** A bot capture, a chat, `/ingest` or `/local-conversation` filed what it needed and moved the source here. Nobody has given it a full pass, so this folder is the backlog for a deeper one.
- **`integrated/` had the full pass.** `/incorporate`, or a deep pass done to its standard, moves a source here from the root or from `processed/`; its `_log/incorporate/` entry says what it changed.
- **Two markers in the frontmatter**, written by whatever moves a source out of the root, and updated when a deeper pass moves it on:
  - `authorship: own | mixed | external`: `own` is the user's original content (their voice notes, their writing, their side of a chat with an agent), just a different kind of valuable; `mixed` is a conversation with other people in which the user speaks (a call, a group chat); `external` is someone else's material (an article, a doctor's report, a forwarded document).
  - `integration: conversation | full`: matches the folder.
- **Citing.** Library entries cite a source as `[src: YYYY-MM-DD <filename>]`, without the folder, so a move between folders breaks no citation; a backticked path to a source is updated when it moves.
- **Naming.** `YYYY-MM-DD_<descriptive_slug>.md` with frontmatter `title`, `date`, `type`, `source_audio`, `tags`, plus the two markers once routed. A raw `transcript_<stem>.md` name is replaced when the transcript is filed.
- **Audio** lands in `content/phone_audio/` (gitignored), is transcribed with `/transcribe` and deleted once the transcript is verified saved, unless someone is owed the recording (`CLAUDE.md`, audio rule). This folder is a staging area, not a permanent store: the durable knowledge ends up in `content/identity/`, `content/history/`, `content/people/`, `content/wisdom/`, and the rest.
