---
name: transcribe
description: Transcribe audio with transcribe.py into content/zources/ and delete the audio once saved. Use whenever audio needs transcription.
model: sonnet
effort: low
context: fork
background: false
---

# Transcribe Audio

In Claude Code this runs as a forked subagent on Sonnet: it gets this file and the caller's arguments, none of the conversation, and only its final message goes back. The caller keeps its own model and routes the content afterwards. In Codex the same steps run inline.

## Input

The arguments name one or more audio files, and may add: `keep audio` (someone is owed the recording), a writing-lib project folder, a language, an expected speaker count, a line of context for `--prompt`. If no file is named or a named file does not exist, stop and say so.

## Where the audio is

Recordings in `content/phone_audio/` are gitignored and never committed, so they exist only in the checkout they were dropped into, which is the primary one. In a Claude app session the cwd is a linked worktree and will not contain them. If a named file is not under the cwd, look for the same relative path under the primary checkout (`git rev-parse --path-format=absolute --git-common-dir`, then its parent folder), transcribe it from there, write the transcript into the cwd's `content/zources/`, and delete the audio in the primary checkout. Any other large recording follows the same rule: the turn-end sync leaves files over 50 MB out of its commit, because GitHub rejects files over 100 MB.

## Script path

`<repo_root>/.claude/tools/transcribe.py`, where `<repo_root>` is the cwd or its nearest ancestor containing `.claude/`. Sibling repos in this tree (e.g. a neighbouring writing repo) keep their own in-sync copy under their own `.claude/tools/`; use whichever sits under the current repo root. If it is not there, say so rather than guessing a path.

## Invocations

Single file — transcript saved next to input as `transcript_<stem>.md`:
```bash
python3 <script> <audio_file>
```

Batch — runs in parallel, one output per input:
```bash
python3 <script> <audio1> <audio2> <audio3>
```

Route output to a project folder:
```bash
python3 <script> <audio> --output-dir active_projects/<topic>/
```

## Ravensnest input routing (personal voice notes)

A voice note delivered as personal input (dropped in `content/phone_audio/`, the repo root, or handed over in `/ingest`) is a disposable source. After the script produces `transcript_<stem>.md`:
1. **Rename + move** the transcript into `content/zources/` as `YYYY-MM-DD_<descriptive_slug>.md` (date = recording/delivery date; slug = a few words on the content, matching existing `content/zources/` names). Never keep the raw `transcript_<stem>.md` name.
2. **Add frontmatter**: `title`, `date`, `type: voice_note`, `source_audio` (original filename), `tags: [...]` (one to three domains, then the people and projects it is about, from the vocabulary in `_tags.md`). Keep the transcript body below.
3. **Delete the source audio file** once the transcript is confirmed saved (non-empty), unless the arguments say `keep audio`. Audio is not retained.
4. Do not route the content. The caller does that on its own model, via `/ingest` or the skill that called this one.

This is the default for ravensnest. The writing-lib project rule below is the exception.

## Writing-lib routing

Audio sitting in the writing repo's audio inbox (for example an `audio_in/<topic>/` folder) that belongs to an active project should be transcribed with `--output-dir active_projects/<topic>/` so the transcript lands with the project, not back in the inbox. After the transcript saves cleanly, delete the source `.wav`.

## Optional flags

- `--no-speakers` — disable diarization (on by default)
- `--speakers-expected N` — hint speaker count
- `--keyterms-file <path>` — file of domain terms, one per line
- `--prompt "<context>"` — context prompt up to 1500 words
- `--language <code>` — language hint (e.g., `de`, `fr`)
- `--timestamps` — prefix each speaker turn with its start time

## Requirements

`ASSEMBLYAI_API_KEY` must be in the environment or in `.env` at the repo root; the script reads it itself and needs no packages beyond the Python standard library. If it reports the key missing, stop and tell the user.

## Return

The final message is all the caller receives, so keep it to this, per file: the saved transcript path, whether the audio was deleted or kept, a one-line gist of the content, and any name marked `[UNCERTAIN]`.

## Known garbles and tips

- **Build the keyterms file from repo data, not by hand.** A list assembled from `content/people/`, `content/projects/` and any event's attendee export (`transcribe.py` caps `keyterms_prompt` at 1000 terms) returns proper names clean where earlier voice notes garbled them. Pair it with `--prompt` naming the event and the recurring topics.
- **A long recording looks hung and is not.** `transcribe.py` prints nothing during upload; a 60-minute file takes minutes before the first `processing...` line. Run it in the background and poll the log; do not kill it or conclude the API key is wrong.
- **Recurring garbles:** uncommon first names and event names come back as near-homophones (a short foreign name as two or three different English names, a community event name as a similar-sounding phrase). Keep the repo's own recurring mishearings listed here as they surface, and cross-check names against `now.md` and `content/people/` before routing.
- **Similar names collapse into one string, and speaker labels do not separate them.** When two people in the user's life share a near-identical name, the transcript and phone dictation in chat cannot tell them apart. Decide from context (which household, project or topic the passage is about) and mark `[UNCERTAIN]` when context does not settle it.
