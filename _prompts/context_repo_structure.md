---
title: Library Context Map
created: 2026-03-12
last_updated: YYYY-MM-DD
---

# Library Context Map

This is a structural map of the library: what's where, what each folder is for. Operational rules live in `CLAUDE.md` and `.claude/skills/` — not here. To find the file that answers a question, use the router and search notes in the root `_index.md`; this map is for work that writes across modules.

All content modules below live under `content/` (e.g. `content/identity/`, `content/tasks/todo.md`), except `daily_logs/`, `now.md`, and other root-level infra files, which stay at repo root. `company-lib/` and `writing-lib/` are optional neighbouring systems, not part of this content model. No git repository sits inside `content/`: project repos live in `repos/<name>/` at the root, and each project folder's `CLAUDE.md` points to its repo.

See `CLAUDE.md` for library purpose and overall working style. Argus is the single operating assistant; skills provide specialized modes.

---

## The three-layer model

The library is organized as a staircase of abstraction. Information flows up: facts feed interpretation; interpretation feeds wisdom. Each level is more compressed and more general than the one below.

### Layer 1 — Facts (objective)
What happened, what was said, what was observed. Minimal interpretation. Provenance-tagged.

Destinations:
- `daily_logs/` (root-level) — append-only raw memory of substantive user input; reference corpus, not canonical interpretation
- `_steward/` (root-level, optional) — if the library keeps a steward, the memory of Brutus: its prompt, core, commitments, positions, journal and the verbatim chat log with the user. Written by Brutus only; the user reads it, other runs append notes to `_steward/inbox_steward.md` (`_steward/CLAUDE.md`)
- `content/history/` — biographical and developmental events
- `content/identity/profile_identity.md` — factual snapshot fields (age, role, location)
- `content/identity/observations.md` — uninterpreted observations of the user that don't fit elsewhere
- `content/identity/medical.md` — physical, dietary, medical facts
- `content/tracking/daily/YYYY.md` — the day's rated metrics and yes/no flags, as structured data
- `content/identity/stated_values.md` — what the user explicitly claims to value
- `content/identity/revealed_values.md` — what observed behavior suggests they value
- `content/people/*` — factual updates about people in the user's life
- `content/positions/` — the user's views on topics in the world, in their own words, hedges kept
- `content/wisdom/observations/` — reflective observations *by* the user (distinct from `content/identity/observations.md`, which is *of* the user)
- `content/wisdom/reflections.md` — fragments not yet categorized

### Layer 2 — Interpretation (abstracted)
What the facts mean. Built on Layer 1 entries and cites them. The gap between stated and revealed values is the richest material here.

Destinations:
- `content/identity/psychology.md` — patterns, emotional landscape, engagement style
- `content/identity/blind_spots.md` — failure modes and compensatory strategies
- `content/identity/values_and_goals.md` — reconciled synthesis of stated + revealed
- `content/identity/habits.md` — habit state (active/fragile/aspirational)
- `content/identity/expertise.md` — domain calibration
- `content/conditions/` — dependent-origination patterns ("when X and Y, then Z"), triggers, supports, feedback loops
- `content/synthesis/` — cross-domain integration, developmental arcs

### Layer 3 — Wisdom (generalized)
What the interpretations generalize into. Built on Layer 2 and cites it. Holds only what the user reflexively endorses and what passes the 10-year test; a view still being argued or tested stays in `content/positions/`.

Destinations:
- `content/wisdom/principles.md` — unconditional rules
- `content/wisdom/perspectives.md` — mental models
- `content/wisdom/lessons.md` — experiential learnings
- `content/wisdom/morning_repetition.md` — spaced repetition deck for morning reminders
- `content/wisdom/long_term_vision/` — aspirational thinking
- `content/wisdom/reminders/` — situational ("when X, remember Y")

### How content moves through the layers

The `/incorporate` skill runs the flow autonomously by default: it reads the source, writes Layer 1 → Layer 2 → Layer 3 in one pass with provenance and grounding citations between layers, logs the full set of changes to `_log/incorporate/incorporation_YYYY-MM-DD_source_name.md`, and reports a short chat summary. Use `/incorporate gated @...` for per-layer pause-for-approval when the source warrants closer collaboration.

Default to `/incorporate` whenever a source contains values, motivations, self-claims, contradictions, or anything that meaningfully shifts the self-model. Lighter routing (`/ingest`, `/debrief`, `/evening`) handles simple signals and auto-invokes `/incorporate` when their escalation rules trigger — they do not pause to ask permission.

Before that routing, `/conversation-log` preserves substantive user-provided input in `daily_logs/YYYY-MM-DD.md`: chat, Telegram messages, answered `content/_questions_library.md` prompts, morning/evening/debrief text, and any user-authored source text that gets ingested. This raw memory exists for search, chronology, and later frequency analysis; it does not by itself promote anything into identity, wisdom, conditions, people, now, or tasks.

The review surface is the log folder, not the chat: skim `_log/incorporate/` when you want, ignore when you don't. The chat summary is the everyday signal; the log is the audit trail.

Duplication across layers is expected. The same insight may live as a fact in `content/history/`, an interpretation in `content/identity/psychology.md`, and a principle in `content/wisdom/principles.md`. Provenance markers (`[src: YYYY-MM-DD source_filename]`) carry the lineage — no cross-references required.

### Epistemic ownership

Keep authorship separate from confidence. The user's statements and explicitly endorsed interpretations may enter normal prose with provenance. An agent-originated interpretation remains typographically separate until the user engages with it:

```markdown
> **Reading** (agent, YYYY-MM-DD; unratified): <specific interpretation and evidence>
```

`[UNCERTAIN]` marks confidence, not ownership. A grounded reading is still unratified; route it to a marked block or `content/_questions_library.md`, and promote it only after the user endorses or materially restates it.

### Source calibration

Long introspective or narrative sources receive a short calibration block before routing. Record only state or context stated in the source, any explicit warning that the account is state-colored, and relevant limitations. If the source does not report state, write that plainly rather than inferring it. Calibration changes how claims are weighted; it does not alter the raw source body.

---

## File conventions

### Frontmatter
Every file the library maintains (the modules' own files, project and career working files, indexes, logs) has YAML frontmatter with at minimum:
```yaml
---
title: [title]
purpose: "[what the file holds and why it exists]"
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
tags: [domain, topic, name]
---
```

**`purpose:` is the file's reason for being there**, in one sentence: what it holds, and for a file a routine works on, who writes it and who reads it ("Appended by `/pattern`; read by `/morning`"). It is what an agent reads to decide whether to open the file (`library_find.py find` prints it under each hit), and what a later review reads to decide whether the file is still needed: a file whose purpose names a routine that no longer exists, or that nothing has written to in months, is a candidate for removal, and a file with no stated purpose cannot be judged at all. Required on every file a skill or tool reads or writes by name (task lists, queues, logs, indexes of record, the root files) and on every entry file listed in `_tags.md` §Where tags are required, except person files, whose `relationship:` says it, and sources, whose title and `type:` do. A new structural file gets its purpose in the same edit that creates it.

**`tags:`** come from the fixed vocabulary in `_tags.md` and go on entry files only; that file says which.

Person files also include: `name`, `relationship`, `last_contact`, `next_action`, `tags`. Material kept as delivered carries none unless its workflow adds it: job postings, research dumps and third-party transcripts inside project and career folders, and the dated `content/system_design/` frames. Where tags are used and how to choose one: `_tags.md`.

### Naming
- **Hard rules, because something breaks without them.** Lowercase only: macOS filesystems usually ignore case and Linux servers do not, so a path that differs only in case works on one and fails on the other. No spaces: every shell command, glob and link has to quote them, and a search for the name misses. Self-describing and unique basenames (below): tool output, editor tabs and path repair identify a file by its name alone.
- **Default, not worth a rename.** Words are joined with underscores. A hyphen in an existing name (`side-project`) works just as well and stays, especially where the name is a project slug that tasks and Google Tasks already carry.
- **Scope.** The rules cover what the library names: markdown files, folders, anything an agent or the user creates here. A document kept as it was delivered (a scan, a bank statement, an invoice, an e-book) keeps its original filename, spaces and capitals included, because the name is how it is matched to the sender's record; a module's own `CLAUDE.md` may set its own scheme for such folders (bookkeeping by quarter, for instance). When the user drops in a file whose name breaks a hard rule, rename it on the first edit that touches it and repoint its references in the same commit.
- Person files: `firstname_lastname.md` or `firstname.md` if unambiguous

**Self-describing filenames.** A filename has to make sense alone, in an editor tab, with no folder path visible. Shape: `<function>_<context>.md` — the functional word first, because that is what identifies the file at a glance; the containing folder's name after it, as the disambiguator.

- No bare functional names. `questions.md`, `plan.md`, `overview.md`, `notes.md`, `summary.md` are never acceptable filenames — they become `questions_garden_redesign.md`, `plan_newsletter_relaunch.md`, `overview_conference_talk.md`, `notes_hiring_manager.md`, `summary_vendor_call.md`.
- The default context is the parent folder. Reach one level higher only when the parent is not descriptive on its own — `rounds/v2/notes.md` becomes `notes_v2_round.md`, not `notes_v2.md`.
- Never let two files in the repo share a basename. Open in tabs side by side, identical names are unreadable.
- Already-distinctive names stay as they are. `blind_spots.md`, `morning_repetition.md`, and `feedback_loops.md` need no suffix; adding one is noise.
- New files follow this at creation. Do not create a generic name intending to rename it later.

Three exemptions, because the name is a protocol rather than a description: `CLAUDE.md` and `SKILL.md` (Claude Code requires the exact filenames), `_index.md` (always the index of its own folder, and the folder is visible in the tree), and date-keyed series such as `daily_logs/YYYY-MM-DD.md` or `content/tracking/daily/2026.md` (the date is the identifier, and tooling constructs these paths).

### Dates
ISO format: `YYYY-MM-DD`. Relative dates convert to absolute on capture.

### Line breaks
One line per paragraph, per list item, per table row. Never wrap prose to a fixed column — it survives every later edit, breaks copy-paste into forms and documents, and makes diffs reflow whole paragraphs. Wrapping creeps in when a file is authored through a shell heredoc or a scripted replace-block instead of an editor tool; compose the paragraph as one line regardless of how it is written. In Claude Code the `check_md_wrap.py` PostToolUse hook reports violations; Codex runs the same hook through `.codex/hooks.json` once project hooks are approved, otherwise hold the rule by hand. The hook reads its input from stdin and hangs when run directly with a file argument.

### Data hygiene
- Update `last_updated` frontmatter on any real edit (skip for trivial reformatting).
- After person frontmatter changes, run `python3 .claude/tools/generate_people_views.py`; its people tables are generated, not hand-maintained. Update other data views such as `content/projects/_index.md` when their source data changes.
- For substantive identity claims (`psychology.md`, `blind_spots.md`, `values_and_goals.md`): use inline provenance `[observed: YYYY-MM-DD]` or `[src: review/therapy/conversation YYYY-MM-DD]`. Not every line — just claims worth revisiting.
- Use `[UNCERTAIN]` inline for identity claims that feel provisional.
- Before reading or writing in a folder for the first time in a session, read its `_index.md` if one exists.
- Path-repair sweeps after a move or rename leave `daily_logs/`, `_log/` and `content/tasks/archive/` alone. Those files record what was true and said at a point in time, so an old path inside them is accurate, not broken.

### Staleness thresholds
- `now.md` — 7 days
- `content/identity/` files — 30 days
- Other managed files — 60 days

Staleness surfaces during `/weekly-review`, not as a background nag.

### Evolution logs
When a file in `content/identity/` is updated with a genuine shift (not a wording fix), log the shift in `content/identity/_evolution.md` (append-only): date, what shifted, source, file updated.

---

## Section purposes

All sections below live under `content/` except `daily_logs/` (root-level).

### `content/identity/`
The self-model. Foundation for any interaction that draws on personal context. Its files are listed by layer above; `content/identity/_index.md` says what each holds and when to read it. Also here:
- `plan_morning_routine.md` — the morning routine as practical reference, outside the layers
- `facts_daily_life.md` — standing facts about the user's days with the date they last said each, and what is not known yet
- `_evolution.md` — append-only log of meaningful shifts to identity files
- `integrations/` — cross-system connections (see its own section below)

### `content/positions/`
The user's views on topics in the world, in their own words: one `position_<topic>.md` per topic with its claims, hedges, cruxes, dated evolution, and the challenges it met (unratified agent objections as Reading blocks). `tensions_positions.md` records where two positions pull against each other; each tension becomes a question and a Learning task. Value-level conclusions also go to `content/identity/stated_values.md`; wisdom holds only what the user reflexively endorses. Rules in `content/positions/_index.md`.

### `content/people/`
Personal CRM, one `.md` per person. Organized by closeness:
- `inner_circle/` — deep relationship documents; a relationship that needs more than one file gets a folder with its own `_index.md`
- `friends/` — ongoing friendships
- `professional/` — mentors, collaborators, personally meaningful professional contacts
- `acquaintances/` — lighter treatment

`_reflections.md` — cross-cutting questions about the people system.
`_data_view.md` and category tables — generated from person-file frontmatter with `.claude/tools/generate_people_views.py`.

### `content/tasks/`
Personal task management with bidirectional Google Tasks sync. The list is three files so the part read daily stays small: `todo.md` (Today, Urgent, Learning, Checklist), `todo_active.md` (Active, Work (optional), Blocked, Writing) and `todo_backlog.md` (Backlog). Each section maps to a Google Tasks list; Learning holds topics for a conversation of their own (model checks, things to learn or argue, detours from chats). `recurring_tasks.md` tracks recurring definitions. `content/tasks/projects/learning_queue.md` holds the Learning sessions queued beyond the five open ones and the longer-term study domains (used by `/teach`). Format and sync rules in `content/tasks/_index.md`.

### `content/projects/`
Sustained efforts beyond a single task. Live projects sit at `content/projects/<slug>/` or in a topic group folder (work, private, misc). Each project: `overview_<slug>.md`, `plan_<slug>.md`, `progress_<slug>.md`. Projects surface current next action as a task in the task list. Outbound artifacts (drafts, proposals) live in `content/projects/<slug>/outreach/`. A project that is its own git repository keeps the repo in `repos/<name>/`; the project folder holds the planning files plus a `CLAUDE.md` pointing there. Full lifecycle in `content/projects/_index.md`. A project may also keep a `ledger/` folder (`/ledger`, listed in `.claude/ledgers.json`): `entries/<id>_<slug>.md`, one decision, constraint, fact, assumption or question per file, written only by `.claude/tools/ledger.py` and exempt from `purpose:` and `tags:` (type and title say what each is), plus the generated `ledger_<slug>.md` and `review_<slug>.md`.

**Three states, expressed as folders.** Live projects sit at the top level or in a topic group; `zz_planned/<slug>/` holds planned or aspirational ones; `zz_finished/<slug>/` holds done, closed or superseded ones. The `zz_` prefix sorts both holding folders below the live ones. The folder *is* the state — `status:` in the overview frontmatter mirrors it (`active` / `planned` / `finished`) and is not a second source of truth. Each holding folder has its own `_index.md`.

**Every live and planned project has at least one open task** in the task list (`content/tasks/todo*.md`) carrying its `project:` slug. For a resting project the minimum is a Backlog item with a `trigger:`. Checked in `/weekly-review`.

### `content/wisdom/`
Distilled understanding + the thinking layer.

**Flat files (settled):**
- `principles.md` — unconditional rules
- `perspectives.md` — mental models
- `lessons.md` — experiential learnings
- `reflections.md` — fragments not yet categorized
- `morning_repetition.md` — spaced repetition deck for `/morning`; monthly curation via `/morning-deck`

**Subfolders (thinking layer):**
- `observations/` — patterns worth recording
- `article_ideas/` — seeds for writing
- `reminders/` — situational wisdom ("when X, remember Y")
- `long_term_vision/` — aspirational thinking

Distinct from `content/identity/values_and_goals.md` (what *matters*). Use `/wisdom` to add or review.

### `content/conditions/`
The dependent-origination layer. What gives rise to what.
- `pattern_map.md` — documented "when X and Y, then Z" relationships
- `trigger_catalog.md` — known triggers for anxiety, craving, reactivity, avoidance
- `supports_catalog.md` — what reliably helps
- `feedback_loops.md` — identified self-reinforcing cycles

Entries include confidence (strong/emerging/speculative) and provenance.

### `content/tracking/`
Daily quantitative self-measurement — the empirical counterpart to `content/conditions/`. Where conditions holds causal patterns arrived at by noticing, tracking holds the record they can be checked against.
- `tracking_schema.md` — canonical field definitions: the metric columns (most rated 1–5 with written anchors, plus counts and hours where useful) and the yes/no flags, active and retired, and why each is tracked
- `daily/YYYY.md` — the data, as two markdown tables (`## Metrics`, `## Flags`) keyed on date
- an export folder of generated CSVs, gitignored

Filled by `/track` from free text, voice notes, or a checklist pass, several times a day; `/morning` and `/evening` hand their captured text to it. Exported and checked with `.claude/tools/tracking_export.py`.

Ratings are never inferred: a cell is filled only when the entry speaks to that dimension, and `-` means *not answered* rather than average or no. The `src` column on the flags table records whether blanks were asked-and-answered-no (`chk`) or simply never came up (`txt`). Schema changes append, never insert or backfill — the procedure is in `content/tracking/_index.md`.

### `content/history/`
Biographical and developmental background — what happened before the library started. Read before writing about present states. Populated via dedicated narration sessions, not daily processing. Files: `life_story.md`, `intellectual_formation.md`, `relational_history.md`, `professional_arc.md`, `creative_and_expressive.md`, plus `question_bank_life_interview.md`, the prompts for narration sessions, and `decision_log.md`, the chronological log of significant decisions.

### `content/synthesis/`
Cross-domain integration — patterns spanning identity, conditions, people, projects, wisdom.
- `developmental_arcs.md` — long-running growth trajectories; also holds cross-domain patterns until they're causal enough to graduate to `content/conditions/`
- `analysis_<subject>_<model>.md` — whole-library readings written by a model in one pass, unratified until the user engages with them
- `queue_deep_integration.md` — high-leverage items the scheduled `/nightly-review` held in the last two weeks for the user's answers and a deep integration pass; `queue_deep_integration_backlog.md` holds the older unanswered ones
- `threads/` — optional cross-domain hubs combining current articulation, couplings, a dated arc log, and live edges; supplements rather than replaces the domain modules
- `weekly_threads/` — dated weekly outputs from `/weekly-review` (append-only)

When a synthesis claim is well-understood enough to be causal, it graduates to `content/conditions/`.

### `content/identity/integrations/`
How this library connects to the optional `company-lib/` and `writing-lib/` neighbours. Read before any cross-system update. Files: `company_sync.md`, `writing_sync.md`.

### `content/books/`
Reading catalog: the books the user liked, with what drew them in, one `<category>_books.md` file per category the user picks. `_index.md` holds the cross-book taste notes and favourites, and names any working files for refining taste and finding the next book. Each entry has room for later notes. Filled from the user's own lists, so a book is in only if they named it.

### `content/zources/`
Raw source inputs. Files in root are pending; `processed/` holds sources routed in conversation (bot capture, chat, `/ingest`), the backlog for a deeper pass; an integrated folder beside it holds those that had a full `/incorporate` pass. Each routed source carries `authorship:` and `integration:` markers; definitions in `content/zources/_index.md`.

### `daily_logs/` (root-level)
Append-only raw memory of substantive user input, one file per local date: chats, Telegram inputs, answered questions, morning/evening/debrief notes, and user-authored ingested text. Use for later reconstruction ("what did I do that day?") and topic-frequency analysis ("how often did this come up?"). Log broadly, promote narrowly: the daily log preserves the mention; other files change only when their workflow justifies it. `daily_logs/chats/` holds chat-bot transcripts that were logged but never filed.

### `content/career/`
Self-contained career module: live processes, decision support for the current situation, the durable profile and master CV, reusable interview material, and a dormant search parked in an archive folder. Has its own `CLAUDE.md` and `_index.md` — read those before working in it. Optional module: if the library isn't used for job-hunting it can be deleted, together with `/career-application` and `/interview-drill`, which read it.

### `content/personal_admin/`
Practical life admin, not part of the self-model: home, vehicles, pets, insurances, and a finances area (bookkeeping, bank exports, taxes). One folder per matter; `content/personal_admin/_index.md` says what is where. A finances or tax effort with a plan can follow the project lifecycle in `content/projects/_index.md` although it lives here; a folder with its own rules (bookkeeping by quarter, say) gets its own `CLAUDE.md`.

### `content/system_design/`
Historical design-reference notes — not part of the personal data model. One dated folder per design frame; the newest is the current one, earlier folders are background rather than active operating context. Where frames exist for more than one harness, use the one matching the harness actually running `/elevate` or `/refactor`. `/elevate` writes a fresh frame when a new model lands.

---

## Large working files

A file that routines read every day has to stay small enough to read whole, about 40 KB. Three things keep it there, in this order:

1. **State, not story.** The file says what is true now. What happened on which day is in `daily_logs/` and git; a working file that narrates its own history is the usual reason it grew.
2. **Front and back.** When the content itself is too much, the file is split by how often each part is needed: a front file with what routines act on now (today's and urgent tasks, the questions that matter most, the last two weeks of a queue), a back file with everything else that is still open, and an archive for what is finished. The front file's header names the others and says what moves an item between them; a routine does that moving (`/morning`, `/weekly-review`, `/ingest`, `/nightly-review`), so nobody has to read the back file to keep the front one right.
3. **Read by section.** A file that is large because it is one coherent thing (a long position, the blind-spot catalogue, a transcript) stays whole and is read through `library_find.py outline`.

Split this way from the start: the task list (`content/tasks/todo.md`, `content/tasks/todo_active.md`, `content/tasks/todo_backlog.md`, `content/tasks/archive/`), the question queue (`content/_questions_library.md`, `content/_questions_backlog.md`, `content/_questions_archive.md`) and the deep-integration queue (`content/synthesis/queue_deep_integration.md`, `content/synthesis/queue_deep_integration_backlog.md`). `library_find.py audit` lists every file over the size.

---

## The question queue

Every question Claude has for the user is in one queue of three files. `content/_questions_library.md` is the front: answered prompts waiting for `/ingest` and at most eight open questions, the ones other things rest on. `content/_questions_backlog.md` holds the rest of the open ones, library content and harness alike (the harness ones maintained by `/inquiry`). `content/_questions_archive.md` holds the integrated ones with the user's answers. Each question carries a status, target files and a blank `A:` slot; `Q-###` numbers run across all three. `/weekly-review` walks the user through the front and refills it from the backlog; `/ingest` integrates the answers and moves them to the archive. This is the primary mechanism for growing the library over time.

---

## The meta-review

The periodic review ritual lives in the `/weekly-review` skill — weekly is ideal, minimum when things feel unclear. It ends by setting `last_reviewed` in `now.md`.

---

## Tone and writing style

Files here are written plainly and precisely. No inflation, no marketing language. Psychology and identity files in particular should read like honest, useful notes — not motivational content.

---

## What NOT to put here

- Company tasks, strategy, product → `company-lib/`, if you keep one
- Raw writing drafts → `writing-lib/`, if you keep one
- Ephemeral notes that don't have structural value, except as raw user-input memory in `daily_logs/`
- Information that belongs in `now.md` (transient state)
