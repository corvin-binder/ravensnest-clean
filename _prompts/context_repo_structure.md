---
title: Library Context Map
created: 2026-03-12
last_updated: 2026-09-16
---

# Library Context Map

This is a structural map of the library: what's where, what each folder is for. Operational rules live in `CLAUDE.md` and `.claude/skills/` — not here.

See `CLAUDE.md` for library purpose and overall working style. Argus is the single operating persona; skills provide specialized modes.

---

## The three-layer model

The library is organized as a staircase of abstraction. Information flows up: facts feed interpretation; interpretation feeds wisdom. Each level is more compressed and more general than the one below.

### Layer 1 — Facts (objective)
What happened, what was said, what was observed. Minimal interpretation. Provenance-tagged.

Destinations:
- `daily_logs/` — append-only raw memory of substantive user input; reference corpus, not canonical interpretation
- `content/history/` — biographical and developmental events
- `content/identity/profile_identity.md` — factual snapshot fields (age, role, location)
- `content/identity/observations.md` — uninterpreted observations of the user that don't fit elsewhere
- `content/identity/medical.md` — physical, dietary, medical facts
- `content/tracking/daily/YYYY.md` — the day's rated metrics and yes/no flags, as structured data
- `content/identity/stated_values.md` — what the user explicitly claims to value
- `content/identity/revealed_values.md` — what observed behavior suggests they value
- `content/people/*` — factual updates about people in the user's life
- `content/wisdom/observations/` — reflective observations *by* the user (distinct from `content/identity/observations.md`, which is *of* the user)
- `content/wisdom/reflections.md` — fragments not yet categorized

### Layer 2 — Interpretation (abstracted)
What the facts may mean. Built only from Layer 1 content. User-authored or explicitly endorsed interpretations may enter normal prose; agent-originated interpretations remain in `> **Reading** (agent, YYYY-MM-DD; unratified): ...` blocks or open questions until the user engages with them. The gap between stated and revealed values is the richest material here.

Destinations:
- `content/identity/psychology.md` — patterns, emotional landscape, engagement style
- `content/identity/blind_spots.md` — failure modes and compensatory strategies
- `content/identity/values_and_goals.md` — reconciled synthesis of stated + revealed
- `content/identity/habits.md` — habit state (active/fragile/aspirational)
- `content/identity/expertise.md` — domain calibration
- `content/conditions/` — dependent-origination patterns ("when X and Y, then Z"), triggers, supports, feedback loops
- `content/synthesis/` — cross-domain integration, developmental arcs

### Layer 3 — Wisdom (generalized)
What endorsed interpretations generalize into. Built only from ratified Layer 2. Passes the 10-year test.

Destinations:
- `content/wisdom/principles.md` — unconditional rules
- `content/wisdom/perspectives.md` — mental models
- `content/wisdom/lessons.md` — experiential learnings
- `content/wisdom/morning_repetition.md` — spaced repetition deck for morning reminders
- `content/wisdom/long_term_vision/` — aspirational thinking
- `content/wisdom/reminders/` — situational ("when X, remember Y")

### How content moves through the layers

The `/incorporate` skill runs the flow autonomously by default: it reads the source, writes Layer 1 → Layer 2 → Layer 3 in one pass with provenance and grounding citations between layers, logs the full set of changes to `_log/incorporate/YYYY-MM-DD_source_name.md`, and reports a short chat summary. Use `/incorporate gated @...` for per-layer pause-for-approval when the source warrants closer collaboration.

Default to `/incorporate` whenever a source contains values, motivations, self-claims, contradictions, or anything that meaningfully shifts the self-model. Lighter routing (`/ingest`, `/debrief`, `/evening`) handles simple signals and auto-invokes `/incorporate` when their escalation rules trigger — they do not pause to ask permission.

Before that routing, `/conversation-log` preserves substantive user-provided input in `daily_logs/YYYY-MM-DD.md`: chat, messages from any connected front-end, answered `content/_questions_library.md` prompts, morning/evening/debrief text, and any user-authored source text that gets ingested. This raw memory exists for search, chronology, and later frequency analysis; it does not by itself promote anything into identity, wisdom, conditions, people, now, or tasks.

The review surface is the log folder, not the chat: skim `_log/incorporate/` when you want, ignore when you don't. The chat summary is the everyday signal; the log is the audit trail.

Duplication across layers is expected. The same insight may live as a fact in `content/history/`, an interpretation in `psychology.md`, and a principle in `content/wisdom/principles.md`. Provenance markers (`[src: YYYY-MM-DD source_filename]`) carry the lineage — no cross-references required.

Grounding, confidence, and authorship are separate. `[UNCERTAIN]` marks confidence; provenance marks lineage; neither turns an agent reading into the user's claim.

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
Every managed library content file has YAML frontmatter with at minimum:
```yaml
---
title: [title]
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---
```

Person files also include: `name`, `relationship`, `last_contact`, `next_action`, `tags`.

### Naming
- Folders and files: lowercase with underscores
- Person files: `firstname_lastname.md` or `firstname.md` if unambiguous

**Self-describing filenames.** A filename has to make sense alone, in an editor tab, with no folder path visible. Shape: `<function>_<context>.md` — the functional word first, because that is what identifies the file at a glance; the containing folder's name after it, as the disambiguator.

- No bare functional names. `questions.md`, `plan.md`, `overview.md`, `notes.md`, `summary.md` are never acceptable filenames — they become `questions_garden_redesign.md`, `plan_newsletter_relaunch.md`, `overview_conference_talk.md`, `notes_hiring_manager.md`, `summary_vendor_call.md`.
- The default context is the parent folder. Reach one level higher only when the parent is not descriptive on its own — `rounds/v2/notes.md` becomes `notes_v2_round.md`, not `notes_v2.md`.
- Never let two files in the repo share a basename. Open in tabs side by side, identical names are unreadable.
- Already-distinctive names stay as they are. `blind_spots.md`, `morning_repetition.md`, and `feedback_loops.md` need no suffix; adding one is noise.
- New files follow this at creation. Do not create a generic name intending to rename it later.

Three exemptions, because the name is a protocol rather than a description: `CLAUDE.md` and `SKILL.md` (Claude Code requires the exact filenames), `_index.md` (always the index of its own folder, and the folder is visible in the tree), and date-keyed series such as `daily_logs/2026-09-10.md` or `content/tracking/daily/2026.md` (the date is the identifier, and tooling constructs these paths).

### Dates
ISO format: `YYYY-MM-DD`. Relative dates convert to absolute on capture.

### Line breaks
One line per paragraph, per list item, per table row. Never wrap prose to a fixed column — it survives every later edit, breaks copy-paste into forms and documents, and makes diffs reflow whole paragraphs. Wrapping creeps in when a file is authored through a shell heredoc or a scripted replace-block instead of an editor tool; compose the paragraph as one line regardless of how it is written. In Claude Code the `check_md_wrap.py` PostToolUse hook reports violations; Codex runs the same hook through `.codex/hooks.json` once project hooks are approved, otherwise hold the rule by hand.

### Data hygiene
- Update `last_updated` frontmatter on any real edit (skip for trivial reformatting).
- Generate people views from person frontmatter with `python3 .claude/tools/generate_people_views.py`; update `content/projects/_index.md` manually when its source data changes.
- For substantive identity claims (`psychology.md`, `blind_spots.md`, `values_and_goals.md`): use inline provenance `[observed: YYYY-MM-DD]` or `[src: review/therapy/conversation YYYY-MM-DD]`. Not every line — just claims worth revisiting.
- Use `[UNCERTAIN]` inline for identity claims that feel provisional.
- Use a marked `> **Reading** (agent, YYYY-MM-DD; unratified): ...` block for agent-originated interpretations until the user engages with them. `[UNCERTAIN]` is not an authorship marker.
- Before reading or writing in a folder for the first time in a session, read its `_index.md` if one exists.

### Staleness thresholds
- `now.md` — 7 days
- `content/identity/` files — 30 days
- Other managed files — 60 days

Staleness surfaces during `/weekly-review`, not as a background nag.

### Evolution logs
When a file in `content/identity/` is updated with a genuine shift (not a wording fix), log the shift in `content/identity/_evolution.md` (append-only): date, what shifted, source, file updated.

---

## Section purposes

### `content/identity/`
The self-model. Foundation for any interaction mode involving personal context.
- `profile_identity.md` — factual snapshot
- `psychology.md` — personality, patterns, emotional landscape, engagement style
- `blind_spots.md` — what to flag and compensate for
- `values_and_goals.md` — the compass
- `habits.md` — maintained, aspirational, current state
- `expertise.md` — domain knowledge levels; calibration for depth of explanation
- `_evolution.md` — append-only log of meaningful shifts to identity files
- `integrations/` — cross-system connections (see its own section below)

### `content/positions/`
The user's views on topics in the world, in their own words: one `position_<topic>.md` per topic with its claims, hedges, cruxes, dated evolution, and the challenges it met (unratified agent objections as Reading blocks). `tensions_positions.md` records where two positions pull against each other; each tension becomes a question and a Learning task. Value-level conclusions also go to `identity/stated_values.md`; wisdom holds only what the user reflexively endorses. Rules in `content/positions/_index.md`.

### `content/people/`
Personal CRM, one `.md` per person. Organized by closeness:
- `inner_circle/` — deep relationship documents
- `friends/` — ongoing friendships
- `professional/` — mentors, collaborators, personally meaningful professional contacts
- `acquaintances/` — lighter treatment

`_reflections.md` — cross-cutting questions about the people system. `_data_view.md` — generated summary table; person frontmatter is the source of truth.

### `content/tasks/`
Personal task management with bidirectional Google Tasks sync. `todo.md` is the master list. Sections (Today, Urgent, Active, Backlog, Learning, Blocked) map to Google Tasks lists; Learning holds topics for a conversation of their own (model checks, things to learn or argue, detours from chats). `recurring_tasks.md` tracks recurring definitions. `content/tasks/projects/learning_queue.md` holds the longer-term study domains (used by `/teach`). Format and sync rules in `content/tasks/_index.md`.

### `content/projects/`
Sustained efforts beyond a single task. Each project: `overview_<slug>.md`, `plan_<slug>.md`, `progress_<slug>.md`. Projects surface current next action as a task in `content/tasks/todo.md`. Outbound artifacts (drafts, proposals) live in `content/projects/<slug>/outreach/`. A project that is its own git repository keeps the repo in `repos/<name>/`; the project folder holds the planning files plus a `CLAUDE.md` pointing there. Full lifecycle in `content/projects/_index.md`.

**Three states, expressed as folders.** Live projects sit at the top level; `zz_planned/<slug>/` holds planned or aspirational ones; `zz_finished/<slug>/` holds done, closed or superseded ones. The `zz_` prefix sorts both holding folders below the live ones. The folder *is* the state — `status:` in the overview frontmatter mirrors it (`active` / `planned` / `finished`) and is not a second source of truth. Give each holding folder its own `_index.md`.

**Every live and planned project has at least one open task** in `content/tasks/todo.md` carrying its `project:` slug. For a resting project the minimum is a Backlog item with a `trigger:`. Checked in `/weekly-review`.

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
- `article_ideas/` — seeds for writing-lib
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
- `tracking_schema.md` — the canonical field list: 1–5 metrics with written anchors, yes/no flags with the question behind each. Rate against the anchors, never against recent days
- `daily/YYYY.md` — the data: a `## Metrics` table and a `## Flags` table per year, one row per date, both keyed on `date`
- `_export/` — generated CSVs, gitignored

Filled by `/track` from free text, voice notes, or a checklist pass, several times a day; `/morning` and `/evening` hand their captured text to it. Exported and checked with `.claude/tools/tracking_export.py`.

Ratings are never inferred: a cell is filled only when the entry speaks to that dimension, and `-` means *not answered* rather than average or no. The `src` column on the flags table records whether blanks were asked-and-answered-no (`chk`) or simply never came up (`txt`). Schema changes append, never insert or backfill — the procedure is in `content/tracking/_index.md`.

### `content/history/`
Biographical and developmental background — what happened before the library started. Read before writing about present states. Populated via dedicated narration sessions, not daily processing. Files: `life_story.md`, `intellectual_formation.md`, `relational_history.md`, `professional_arc.md`, `creative_and_expressive.md`.

### `content/synthesis/`
Cross-domain integration — patterns spanning identity, conditions, people, projects, wisdom.
- `developmental_arcs.md` — long-running growth trajectories; also holds cross-domain patterns until they're causal enough to graduate to `content/conditions/`
- `threads/` — optional hubs for recurring cross-domain patterns: current articulation, couplings, dated arc log, and live edges. Threads supplement rather than replace domain files.
- `weekly_threads/` — dated weekly outputs from `/weekly-review` (append-only)

When a synthesis claim is well-understood enough to be causal, it graduates to `content/conditions/`.

### `content/identity/integrations/`
How this library connects to `company-lib/` and `writing-lib/`. Read before any cross-system update. Files: `company_sync.md`, `writing_sync.md`.

### `content/zources/`
Raw source inputs. Files in root are pending; files in `processed/` are done.

### `daily_logs/`
Append-only raw memory of substantive user input, one file per local date: chats, inputs from any connected front-end, answered questions, morning/evening/debrief notes, and user-authored ingested text. Use for later reconstruction ("what did I do that day?") and topic-frequency analysis ("how often did this come up?"). Log broadly, promote narrowly: the daily log preserves the mention; other files change only when their workflow justifies it. `daily_logs/chats/` holds chat-bot transcripts that were logged but not sent to `/ingest`.

### `content/career/`
Self-contained career module: durable professional profile, master CV, and active job applications under `applications/` (one sub-folder per company, copied from `applications/_company_template/`). Has its own `CLAUDE.md` and `_index.md` — read those before working in it, along with `application_playbook.md` for the per-application process. Optional module: if the library isn't used for job-hunting it can be deleted, together with `/career-application` and `/interview-drill`, which read it.

### `content/system_design/`
Historical design-reference notes — not part of the personal data model. One dated folder per design frame; the newest is the current one, earlier folders are background rather than active operating context. Where frames exist for more than one harness, use the one matching the harness actually running `/elevate` or `/refactor`. `/elevate` writes a fresh frame when a new model lands.

---

## The questions file

`content/_questions_library.md` is the one place for every question Claude has for the user: a library-content section (gaps in the self-model, `/incorporate` follow-ups) and a harness section (how the library and its agents should work, maintained by `/inquiry`). Each question carries a status and target files and a blank `A:` slot. `/weekly-review` walks the user through the open ones; `/ingest` integrates the answers and marks them INTEGRATED. This is the primary mechanism for growing the library over time.

---

## The meta-review

The periodic review ritual lives in the `/weekly-review` skill — weekly is ideal, minimum when things feel unclear. It ends by setting `last_reviewed` in `now.md`.

---

## Tone and writing style

Files here are written plainly and precisely. No inflation, no marketing language. Psychology and identity files in particular should read like honest, useful notes — not motivational content.

---

## What NOT to put here

- Company tasks, strategy, product → `company-lib/`
- Raw writing drafts → `writing-lib/`
- Ephemeral notes that don't have structural value, except as raw user-input memory in `daily_logs/`
- Information that belongs in `now.md` (transient state)
