---
name: ingest
description: Integrate answered `content/_questions_library.md` entries or route a `content/zources/` source file. Invoke with no argument for questions or with a path for files.
---

## Mode 1: Questions integration (no argument)

Read `content/_questions_library.md`. For each question with status ANSWERED:
1. Run `/conversation-log` before writing structured outputs: append the raw question heading, prompt, target, and answer text to `daily_logs/YYYY-MM-DD.md` under source `questions`. This preserves the user's original wording before `content/_questions_library.md` is marked integrated.
2. Read the question, the answer, and the target file(s)
3. Write the content into the target file's existing structure naturally — don't paste raw answers
4. Update `last_updated` in the target file's frontmatter
5. Mark the question as INTEGRATED in `content/_questions_library.md`
6. If the answer surfaces a new gap, add a new OPEN question
7. If the answer updates `content/wisdom/`, `content/identity/habits.md`, `content/identity/blind_spots.md`, `content/identity/values_and_goals.md`, or `content/conditions/`, read `content/wisdom/morning_repetition.md` and add/update a card only if the material should recur in morning briefings

After all questions are processed, confirm how many were integrated.

---

## Mode 2: Source file processing (file argument provided)

Process a source file into the personal library. The default is personal library content — do NOT initiate the writing-lib pipeline.

### Step 0: If the source is an audio file, transcribe and dispose of the audio first

When the argument is an audio file (`.ogg`, `.m4a`, `.wav`, `.mp3`, `.opus`, `.flac`, `.webm`) — e.g. a phone voice note in `content/phone_audio/` or the repo root:
1. Transcribe it with `/transcribe` (`.claude/tools/transcribe.py`).
2. Save the transcript into `content/zources/` as `YYYY-MM-DD_<descriptive_slug>.md` with frontmatter (`title`, `date`, `type: voice_note`, `source_audio`, `tags: [...]`). Do not leave the raw `transcript_<stem>.md` name or park it in the landing folder.
3. Verify the transcript saved (non-empty), then **delete the source audio file**. Audio is disposable once transcribed.
4. Proceed through Steps 1–6 below using the transcript as the source; it moves to `content/zources/processed/` at Step 2.

If the source was introduced through chat or Telegram, run `/conversation-log` first and preserve the raw user text in `daily_logs/YYYY-MM-DD.md`. For a file already in `content/zources/`, log the source path, timestamp, and topics rather than duplicating the full source; the raw file must remain available and greppable in `content/zources/processed/` after processing.

### Step 0.5: Calibrate long introspective sources

Before classifying a long narration, therapy/debrief transcript, or introspective voice note, add a short block after its frontmatter:

```markdown
> **Calibration.** Recorded YYYY-MM-DD.
> State/context: <only what the user or source states>.
> Limitations: <state-coloring, missing context, or "state not reported">.
```

Do not infer a mood, diagnosis, or stable trait. Preserve the raw body unchanged. Brief factual or logistical sources do not need this block.

### Step 1: Classify the content

Read the file. Determine what kind of content it is:

| Content type | Destination |
|---|---|
| Personal psychological exploration, self-reflection, or conversation about the user's inner life | `content/wisdom/observations/YYYY-MM-DD_title.md` |
| Documented personal pattern ("when X, Y happens") | `content/conditions/` — ask which file fits |
| New information about a person in the user's life | `content/people/[category]/firstname_lastname.md` (or `content/people/[category]/firstname.md` if unambiguous) |
| A settled principle or hard-won lesson | `content/wisdom/principles.md` or `content/wisdom/lessons.md` |
| The user's view on a topic in the world (from a model check, a debate, a chat, a voice note) | `content/positions/position_<topic>.md`, checked against related positions for tensions (see `content/positions/_index.md`); value-level conclusions also to `content/identity/stated_values.md` |
| An actionable item | `content/tasks/todo.md` |
| A detour in a conversation — a side topic, a question parked for later, a model to test — that deserves its own session | the Learning section of `content/tasks/todo.md` while it holds fewer than five, otherwise *Queued sessions* in `content/tasks/projects/learning_queue.md` (see `content/tasks/_index.md` §Learning) |
| Mixed (most transcripts) | Route each signal to its domain; one source can produce multiple outputs |

**Do not assume a transcript is a writing-lib article idea.** A topic being intellectually interesting does not make it a writing project. Only suggest `content/wisdom/article_ideas/` if the content has a developed thesis, a clear intended audience, and the user has indicated interest in writing it up. Even then, suggest — don't create.

### Step 2: Move the source file

If the source is in `content/zources/` (not already in `content/zources/processed/`), move it to `content/zources/processed/` after processing.

### Step 3: Write outputs

Write to the appropriate destination(s). Follow the format of the target file or folder. For `content/wisdom/observations/`, use this structure:

```markdown
---
title: [title]
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
source: content/zources/processed/[filename]
---

# [Title]

[2-5 paragraphs capturing the insight, pattern, or reflection in the user's voice. First-person where appropriate. Include what to explore or watch for, if anything actionable emerged.]
```

Normal prose may contain user-authored or explicitly endorsed interpretations. Keep agent-originated interpretations in `> **Reading** (agent, YYYY-MM-DD; unratified): ...` blocks or `content/_questions_library.md`; `[UNCERTAIN]` and provenance alone do not establish authorship.

### Step 4: Update indexes

Update the `_index.md` in any folder you've written to. Update `last_updated` in all edited files.

### Step 4.5: Morning repetition check

For sources that do not trigger the escalation rule below: if the processing wrote to `content/wisdom/`, `content/identity/habits.md`, `content/identity/blind_spots.md`, `content/identity/values_and_goals.md`, or `content/conditions/`, read `content/wisdom/morning_repetition.md` and add/update a card only for material that should recur in morning briefings. Do not turn every observation into a card.

### Step 5: Escalation rule

If the source touches values, motivations, psychological patterns, self-claims, or stated-vs-revealed contradictions — anything destined for interpretive files; the authoritative trigger list lives in `/incorporate`'s "When to use this skill" — do NOT write to those files directly. Run `/incorporate` (autonomous mode) directly on the source. It runs autonomously, writes the log entry to `_log/incorporate/`, and produces a chat summary. Don't ask first.

Layer 1–only signals (a task, a contact update, a passing observation, a medical fact) do not need escalation. Process them as before.

### Step 6: Offer follow-on actions

After processing, briefly note:
- What was created and where
- Morning repetition cards added or revised, if any
- Any signals that might warrant `content/_questions_library.md` entries (gaps in self-knowledge surfaced)
- If — and only if — the content has clear writing potential, one sentence suggesting it could seed a writing-lib piece
