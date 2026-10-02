# content/zources/

Raw input dropzone. Drop unprocessed sources here — voice notes, transcripts, exported chats, pasted text, anything you want worked into the library.

- Files in the root of `content/zources/` are **pending**.
- Process them into the library (via `/incorporate`, `/ingest`, `/debrief`, etc.).
- Move finished sources to `content/zources/processed/` when done.

Audio is transcribed first with `/transcribe` (see `.claude/tools/transcribe.py`). This folder is the staging area, not a permanent store — the durable knowledge ends up in `content/identity/`, `content/history/`, `content/people/`, `content/wisdom/`, and the rest.
