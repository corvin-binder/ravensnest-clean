# Napkin

Tactical operational notes — gotchas, quirks, friction-reducing reminders. Curated during `/morning` and `/startup`. Max ~10 items per section; re-sort most-important first; drop stale entries.

## Google Tasks sync

- After any edit to `content/tasks/todo.md`, immediately push to Google Tasks via MCP `manage_task`. Easy to edit-and-forget.
- Sync state lives in `content/tasks/.sync_state.json`. Update after every push/pull. Include `project` for project tasks.
- Google Tasks notes format: key-value header above `---`, next-step below. Project tasks include `project: <slug>`.
- Six lists synced: Today, Urgent, Active, Backlog, Learning, Blocked.
- Conflict resolution: only-local → push; only-Google → pull; both changed → report and ask.

## Sync signal extraction

- Task data carries life signals. During pull, scan for: people mentions (update people files), behavioral patterns (observations), value signals (questions → identity), habit signals (habits.md), focus shifts (now.md). Include a Signals section in the sync report.
- Don't over-extract from a single task. Cross-task patterns are stronger. Purely mechanical tasks ("buy milk") get skipped.
- Identity / psychology files stay off-limits for direct edits during sync. Route insights as questions to `content/_questions_library.md`.

## Project lifecycle

- Project tasks in `todo.md` carry `source: project | project: <slug>`.
- On completion: log outcome in `content/projects/<slug>/progress_<slug>.md`, create next step from `plan_<slug>.md`, push to Google Tasks.
- If completion notes suggest plan adjustment, add a question to `content/_questions_library.md` targeting the plan.
- `content/projects/_index.md` has the active projects table — update when adding projects or moving phases.

## Persona

- Argus is the single operating persona. Skills are modes of it, not separate characters — there is nothing to switch to and no handoff to negotiate.
- The operational guarantees (sync, file hygiene, project lifecycle) are infrastructure. They fire whichever skill is running, including `/therapy` and `/cmv`.

## Capture heuristics (during any session)

- Passing mention of something actionable ("I should...", "I need to...", "remind me to...") → offer a task.
- Passing mention of a settled insight ("I've learned that...", "the rule for me is...") → offer to add to `content/wisdom/`.
- Passing mention of a pattern ("X tends to happen when Y") → offer to document in `content/conditions/`.
- Something observed about a person → offer to update their file.
- Friction with the harness itself — a prompt that feels cramped, a file that feels like cruft, a rule without a reason, tone that rings wrong → append to `_prompts/_harness_feedback.md`. No permission needed; it's append-only and we review it together in `/refactor`.

Don't interrupt flow. Collect, offer at a natural pause.

## Tracking

- The two tables in `content/tracking/daily/YYYY.md` must stay aligned and rectangular: a cell count that doesn't match the header makes `tracking_export.py` fail on parse, and a date in `## Metrics` without a twin in `## Flags` is a validation error. Write both rows, count the cells, then run `python3 .claude/tools/tracking_export.py --validate`.
- Never insert a tracking column mid-table or rename one. The exporter accepts an older year file whose header is a *prefix* of the newest one (that's how a column gets added) and rejects anything reordered. Append at the end, leave history `-`, log it in `content/tracking/_index.md`.
- `content/tracking/_export/` is gitignored; regenerate the CSVs with `tracking_export.py` wherever you need them.

## Tools

- Transcription script: `.claude/tools/transcribe.py`. Usage: `python .claude/tools/transcribe.py <file1> [<file2> ...] [--output-dir <dir>]`. Multiple files run in parallel. Outputs named `transcript_<stem>.md`. Requires `ASSEMBLYAI_API_KEY`.
- Audio is disposable: rename the transcript into `content/zources/` as `YYYY-MM-DD_<slug>.md` with frontmatter, then delete the source audio. Never leave the raw `transcript_<stem>.md` name or files sitting in `content/phone_audio/`.
- Harness validator: `python3 .claude/skills/harness-check/scripts/validate_harness.py`. Read-only. Errors are broken contracts; warnings need judgment.

## Cross-system awareness

- Task with `source: company` completing → prompt: "This connects to company-lib — want me to check?"
- Observation that could seed a writing-lib article → prompt: "This could feed a writing-lib piece — flag it?"
- Never auto-write to other systems. Just surface.

## History and synthesis

- Before updating identity / conditions / synthesis, check `content/history/` for biographical context first.
- When `/weekly-review` surfaces a cross-domain pattern, document it in `content/synthesis/cross_domain_patterns.md` or `developmental_arcs.md`.
- When a synthesis claim becomes well-understood enough to be causal, move it to `content/conditions/`.
