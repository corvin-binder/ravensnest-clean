# content/phone_audio/

Landing folder for voice notes synced off a phone. **Nothing here is durable.**

The flow, per `/transcribe`:

1. Drop audio here (`.m4a`, `.mp3`, `.wav`, `.ogg`, `.flac`, `.webm`).
2. Transcribe it — `python3 .claude/tools/transcribe.py content/phone_audio/<file>`.
3. Rename and move the transcript into `content/zources/` as `YYYY-MM-DD_<descriptive_slug>.md` with frontmatter (`title`, `date`, `type: voice_note`, `source_audio`, `tags`). Never keep the raw `transcript_<stem>.md` name.
4. **Delete the source audio** once the transcript is confirmed saved and non-empty.
5. Route the content via `/ingest`.

Audio is not retained. If this folder has files in it, they are unprocessed work.

Audio files are gitignored; only this README is tracked.
