---
name: sync
description: Sync local tasks with Google Tasks, set up a new account mapping, and process recurring tasks.
---

Run a full bidirectional sync between `content/tasks/todo*.md` and Google Tasks via workspace-mcp, or `google_workspace.py tasks` where MCP is absent.

## Workflow

Before editing, read the applicable `CLAUDE.md` and `_index.md` files for `content/tasks/` and any other affected module. Google Tasks is optional: local task maintenance runs even without a connected account.

### 0. Connection and first-run setup

If MCP is unavailable or authentication fails, preserve any existing `content/tasks/.sync_state.json`, report that cloud sync is unavailable, and continue with the local maintenance section below. Record unsent changes in `pending_push`; do not invent Google IDs or advance successful-sync timestamps. If there is no state file yet, initialize it with `last_sync: null`, `last_push: null`, `email: null`, and empty objects for `lists`, `tasks`, and `pending_push`. This file is runtime state and stays gitignored; read `last_push` and `last_push_detail` before queueing writes.

**Drift report first.** Run `python3 .claude/tools/google_workspace.py tasks check` before any pull or push. It reads every mapped list straight from the Google API with workspace-mcp's cached credential — so it works even when the MCP tools did not register — and classifies every task: in sync, completed in Google, moved, Google-only, local-only, mapping pointing at nothing, duplicates. Work from that report instead of eyeballing the lists; it is also how a forgotten push shows up. `tasks adopt` writes mappings for exact unique title-and-list matches only and never touches Google. If the tool reports a token or API failure, treat Google as unavailable. When the MCP tools did not register but the tool works, reads *and* writes go through the same tool: `tasks add|update|done|delete` (see `--help`). Each write updates `.sync_state.json` itself: `add` stores the new mapping, `update` migrates the key on a rename and follows a section move, `delete` drops the mapping. Everything the model still owns is local: archiving, the task files, `pending_push`.

When connected:
1. Resolve the intended account from the existing state and `USER_GOOGLE_EMAIL`, or ask which authenticated account to use if ambiguous. Never reuse IDs from a different account.
2. Call `list_task_lists` and discover the lists named Today, Urgent, Active, Backlog, Learning, Blocked, and Checklist. Reuse exact matches; create missing lists with `manage_task_list`. If a name matches multiple lists, ask which one to use. Leave unrelated lists and the default list unchanged unless the user asks to import or rename them.
3. Read all pages of tasks from those lists, including completed tasks needed for reconciliation, before creating any local or Google tasks. On an initial sync, import existing Google tasks into the matching local sections. Match a local task by its stored Google ID or unique stable `ref` where available; a unique identical title in the same section is a candidate to compare in full. Ask about ambiguous matches instead of duplicating or overwriting them.
4. Initialize missing state fields without replacing existing mappings. Store `email`, `lists` as section-name → list-ID, and `tasks` as local task key → object with `google_id`, `list` (section name), and `last_synced` (the title, section, due date, and notes last confirmed on both sides). Preserve existing task keys. Use the task's stable `ref` for new keys when present; otherwise use its unique local title. On a rename, migrate its key while retaining its Google ID. For old entries without a snapshot, compare both sides and confirm differences before establishing a baseline.

Update each mapping only after its corresponding operation succeeds. Keep `pending_push` as local-task-key → reason for unsent work; clear an entry only after reconciliation succeeds. Advance `last_sync` only after a complete successful pass and `last_push` only after successful cloud writes. After an interrupted create, re-list and match before retrying, since the server may have accepted the request. A missing mapping alone is never evidence that a task should be deleted.

### 1. Pull (Google → local)

1. Read the initialized state for list IDs and last successful sync.
2. Use the complete Google task listing obtained above, refreshing it if needed.
3. Compare Google state vs `content/tasks/todo*.md`:
   - **Completed in Google** → `python3 .claude/tools/google_workspace.py tasks close-ticked` moves them to `content/tasks/archive/YYYY.md`; do the follow-ups it prints
   - **Moved between lists** → update section in the task files
   - **New tasks in Google** → add to the task files in correct section, run enrichment (see below)
   - **Updated in Google** → update local metadata/next-step

### Local maintenance (always, after pull when connected)

Run this section even when the Google steps cannot run.

1. Process local task completions as well as those pulled from Google: archive the completed task in `content/tasks/archive/YYYY.md`; for recurring tasks calculate the next due occurrence from the declared cadence and update `content/tasks/recurring_tasks.md`. For completed project tasks, run the project lifecycle below locally, deferring cloud writes when disconnected.
2. Check `content/tasks/recurring_tasks.md` for definitions with `next_due <= today`. Create one instance in the appropriate local section only if no active instance already exists anywhere in the task files. Match the recurrence definition and due occurrence, not just the current section. Do not advance `next_due` merely because an instance was created, and do not generate a backlog of missed occurrences.
3. When disconnected, record every unsent addition, edit, move, or completion in `pending_push` and report it. Preserve Google IDs and the last confirmed snapshots for the next connected reconciliation. Connected runs push these changes in step 4.
4. Scan Backlog for fired triggers: any item with a date-based `trigger: YYYY-MM-DD` where the date is today or earlier → surface it in the report as a candidate to promote to Active. Don't move it automatically. Condition-based triggers (`trigger: when ...`) aren't checked here — those get revisited whenever the user or a periodic review touches Backlog directly.

### 2. Signal extraction (during pull)

Task data — titles, notes, completion patterns, timing — carries implicit information about the user's life, behavior, values, and relationships. After processing state changes, scan all pulled task content for signals worth integrating.

**What to look for:**

| Signal type | Example | Route to |
|-------------|---------|----------|
| Person mentioned | "Call Maria about...", "Meet with Jake" | `content/people/` — update `last_contact`, add interaction note. Create person file if they appear multiple times but don't have one. |
| Behavioral pattern | Cluster of tasks in same domain, repeated deferrals, consistent time-of-day completions | `content/wisdom/observations/` — record the pattern with date |
| Value signal | What gets prioritized, what gets dropped, what sparks new tasks | `content/_questions_library.md` — pose as a question targeting `content/identity/values_and_goals.md` |
| Habit signal | Recurring task compliance/skip patterns, new routines forming | `content/identity/habits.md` — update status if the signal is clear and factual |
| Focus shift | New cluster of tasks in an area that wasn't active before | `now.md` — update current focus areas |
| Emotional weight | Tasks with language suggesting stress, excitement, avoidance | Note in sync report — Argus flags but doesn't interpret unless the user wants to explore it |

**Rules:**
- Weigh proportionally — a single task is a data point, not a conclusion. Patterns across multiple tasks or over time are stronger signals.
- Don't over-extract. If a task is purely mechanical ("buy groceries"), skip it.
- Identity/psychology files are off-limits for direct edits. Route value and psychological insights as questions to `content/_questions_library.md`.
- People file updates (last_contact, interaction notes) are fair game — these are factual.
- Include extracted signals in the sync report under a "Signals" section so the user sees what was noticed and can correct.

### 3. Project task lifecycle (on pull — completed project tasks)

When a completed Google Task has `project: <slug>` in its notes (the project folder may sit in a group folder such as `content/projects/<group>/` or in the `zz_planned` holding folder; find its files by name, never create a second folder):
1. Archive the task in `content/tasks/archive/YYYY.md`
2. Copy any Google Tasks completion notes into the project's `progress_<slug>.md` as a timestamped entry
3. Read the project's `plan_<slug>.md` to find the next unchecked step
4. Create the next task in `content/tasks/todo*.md` with `project: <slug>`
5. Push the new task to Google Tasks when connected; otherwise retain it locally and record it in `pending_push`.
6. If the completion notes suggest the plan needs adjustment, add a question to `content/_questions_library.md` targeting the project's `plan_<slug>.md`

### 4. Push (local → Google)

1. Identify tasks in the task files that aren't in sync state (new local tasks)
2. Identify tasks whose section changed (section moves = list moves)
3. Identify tasks with updated content
4. For new tasks: `manage_task` (action: create) in appropriate list, store ID in sync state
5. For project tasks: include `project: <slug>` in Google Tasks notes field
6. For section moves: call `manage_task` with action `move`, the existing task ID, and the destination list ID. Preserve the returned task ID; update the mapping only after success, then send any notes/due changes with a separate `update`. If movement is unavailable or fails, keep the original task and mapping, flag the move as pending, and report it. Never fall back to delete-and-recreate.
7. For edits: `manage_task` (action: update) with new title/notes/due
8. Update successful mappings and snapshots; retain unresolved `pending_push` entries and report partial failures. Do not treat missing or failed API results as deletions.

### 5. Enrichment (for sparse tasks pulled from Google)

When a new task from Google has sparse info (short title, no metadata):
1. Search repo for context — `content/people/` files, company-lib tasks, `now.md` focus areas
2. Infer category, urgency, next-step from context
3. Update the task files with enriched data
4. Push enriched version back to Google

**Today list:** Items here are usually well-specified already (they were promoted from Urgent/Active, not quick-captured) — enrichment matters less. If a genuinely new, sparse task lands directly in Today from Google (e.g. quick-captured via Assistant on the day), enrich it the same way and note in the report that it'll get swept back to Urgent/Active if not done by the evening review.

### 6. Conflict resolution

- Only local changed → push
- Only Google changed → pull
- Both changed → report to user and ask which version to keep
- Completed in Google → always archive locally (no conflict)

### 7. Report

After sync, report all changes to the user:
- Connection status and pending cloud changes, including partial failures
- Tasks completed (archived)
- Tasks added (from Google)
- Tasks updated (either direction)
- Recurring instances created
- Backlog triggers fired (date-based, due today or earlier) — candidates to promote to Active
- Conflicts (if any, with resolution options)
- **Signals** — life-context information extracted from task data (people updates, patterns noticed, questions posed, focus shifts). Brief, factual. The user can correct or dismiss.

## Google Tasks notes field format

Metadata in the Google Tasks notes field uses this format:
```
category: work
source: company
urgency: high
---
Next: Concrete next action
```

Project tasks include a `project:` field:
```
category: personal
source: project
urgency: medium
project: garden_redesign
---
Next: Concrete next action
```

Key-value header above `---`, next-step below. Human-readable in the Google Tasks app.

## Operational notes

- **A `workspace-mcp` CONNECT_TIMEOUT at session start is usually a cold `uvx` resolve, not an auth problem.** The PyPI download blows Claude's 30 s connect budget and the server stays marked failed for the whole session. `uv tool install workspace-mcp` keeps a persistent env and `uvx --offline workspace-mcp` then starts in under a second; if it recurs, check the version, not the auth.
- **"Tool absent" is not "Google Tasks is down."** Say the tool did not register, then push with `google_workspace.py tasks …`, which needs no MCP at all. Speaking MCP over stdio by hand (`sh .claude/tools/launch_workspace_mcp.sh`, `initialize`, the `notifications/initialized` notification — without it every later call hangs, then `tools/call`) is only worth it for a tool the CLI does not cover.
- **Cross-list moves.** The MCP `move` action and `google_workspace.py tasks update --list` both keep the task ID. Against the raw API the parameter is `destinationTasklist`; `destinationList` returns 200 and moves nothing, so the tool verifies the move from the response `selfLink` before touching the mapping.
- **Read `last_push` and `last_push_detail` in `.sync_state.json` before queueing anything** when more than one session or machine may have synced since. If `unmapped_but_believed_pushed` lists tasks, another session created them without writing mappings: list the target list, match by exact title, write the mapping on a match, and create only where none exists.
- **Entries without a `last_synced` snapshot cannot detect edits.** Step 4 finds new tasks by absence from the map, but finds edits by diffing against the snapshot; for a mapping that has only `google_id` and `list`, compare the notes explicitly and name the task when deferring, or a notes-only change silently never pushes.
- **`manage_task` action `move` takes `destination_task_list`** (not `destination_task_list_id`, which fails validation) and preserves the task ID. Move first, then a separate `update` for notes or due.
- **Task-title inference is thin Layer-1 evidence.** Confirm the fact before building an interpretation on it; when the fact would carry weight, pose it as a question first.
