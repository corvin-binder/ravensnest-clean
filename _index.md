---
title: Personal Library Index
purpose: "The router: which file answers which kind of question, and how to search when the table does not say. The first file a session reads after CLAUDE.md for any lookup."
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Personal Library

Personal life operating system. This file is the router: it says which file answers which kind of question and how to search when it doesn't. `_prompts/context_repo_structure.md` is the full map, for work that writes across modules. A fresh clone is blank scaffolding; `/onboard` fills the first files.

Content modules live under `content/`; `now.md`, `daily_logs/`, `_log/`, `_prompts/`, `.claude/` and, when the library keeps a steward, `_steward/` stay at the root. `company-lib/`, `writing-lib/`, project repos in `repos/<name>/` and a template clone kept as an upstream reference are other systems or copies, and a library search leaves them out.

## Which file answers it

Open the file named here, answer from it, and stop. Each module's `_index.md` has a per-file table for the cases this one is too coarse for.

| The question is about | Open |
|---|---|
| What is going on now, this week, current mode | `now.md` |
| A task, what is due, what is blocked | `content/tasks/todo.md` for today and urgent; `content/tasks/todo_active.md` for the rest in progress and blocked; `content/tasks/todo_backlog.md` for what waits on a trigger; finished tasks in `content/tasks/archive/` |
| A person | `content/people/<closeness>/<name>.md`; `content/people/_data_view.md` lists everyone; a person with a folder of their own has an `_index.md` in it |
| What the user thinks about a topic in the world | the topic table in `content/positions/_index.md`, then the one `position_<topic>.md`; conflicts between views in `content/positions/tensions_positions.md` |
| Health, diet, medication, sleep | `content/identity/medical.md`; the daily numbers in `content/tracking/daily/YYYY.md` |
| Why the user does something, a recurring failure, how they react | `content/identity/blind_spots.md` and `content/identity/psychology.md`; the causal version in `content/conditions/pattern_map.md` |
| What triggers or helps a state | `content/conditions/trigger_catalog.md`, `content/conditions/supports_catalog.md`, `content/conditions/feedback_loops.md` |
| What the user values, goals, how they decide | `content/identity/values_and_goals.md`; the evidence behind it in `content/identity/stated_values.md` and `content/identity/revealed_values.md` |
| Habits, the morning routine, training | `content/identity/habits.md`, `content/identity/plan_morning_routine.md`, `content/tasks/calendar_rhythm.md` |
| Whether a habit or daily fact still holds, and when the user last said so; what is not known about their life | `content/identity/facts_daily_life.md` |
| What the user wants to do, learn, build or write someday; parked and stalled ambitions; the writing backlog | `content/_ambitions_register.md` (`python3 .claude/tools/ambitions_register.py list`) |
| How much to explain, what the user already knows | `content/identity/expertise.md` |
| A principle, lesson, mental model, reminder | `content/wisdom/` (`principles.md`, `lessons.md`, `perspectives.md`, `reminders/`) |
| What happened or was said on a day, how often a topic came up | `daily_logs/YYYY-MM-DD.md`; every entry has a `Tags:` line |
| The user's life before the library, formative events | `content/history/` |
| How the user's self-understanding changed | `content/identity/_evolution.md` |
| A project: status, plan, next step | the table in `content/projects/_index.md`, then `progress_<slug>.md` or `plan_<slug>.md` |
| Job search, CV, interviews | `content/career/_index.md` |
| Home, vehicles, pets, insurance, bank, taxes, bookkeeping | `content/personal_admin/_index.md` |
| Books and taste in reading | `content/books/_index.md` |
| Patterns across domains, weekly reviews | `content/synthesis/` |
| The exact words of a source, a transcript, a document | `content/zources/processed/` or the integrated folder beside it, named in the `[src: YYYY-MM-DD filename]` marker next to the claim |
| What is waiting on the user to answer | `content/_questions_library.md` (the eight that matter most; the rest in `content/_questions_backlog.md`), `content/synthesis/queue_deep_integration.md` |
| A `Q-###` cited somewhere, and what the user answered | `rg "Q-###" content/_questions_*.md`: answered and integrated ones are in `content/_questions_archive.md`, open ones in `content/_questions_library.md` or `content/_questions_backlog.md` |
| Everything about one subject across folders | `python3 .claude/tools/library_find.py topic <subject>`: the home file, every file and dated log entry on it, and the user's earlier writing; subjects and their aliases are in `_tags.md` |
| How the repo and its agents work | `CLAUDE.md`, `.claude/skills/<name>/SKILL.md`, `_prompts/context_repo_structure.md` |

## Searching

When the table does not settle it, search before reading. `python3 .claude/tools/library_find.py` reads the files as they are and keeps no cache:

- `topic <subject>` gathers one subject: a topic from `_tags.md` or one of its aliases, a domain, a name, or any phrase. It prints the home file, the files about it, the sections that treat it, a count of passing mentions (`--all` lists them), the log entries by date and time, the sources, and the user's own writing on it in `writing-lib/` if that neighbour exists.
- `find <terms>` ranks the files that contain every term, weighting filename, title, tags and headings above body text, and prints the matching headings and lines with line numbers. `--scope logs` searches the daily logs and incorporation logs, `--scope sources` the raw sources, `--scope research` the research and background dumps the default leaves out, `--scope harness` the instructions and skills, `--scope all` everything including finished projects and parked career material.
- `find --tag <tag>` lists the entry files about a subject, each with its stated purpose, home, overview and position files first: a domain (`health`, `finances`, `ai`), a topic, a person's first name, a project slug. Add terms to narrow it. With `--scope logs` it lists the daily-log entries tagged with it. This is the way to background from a folder the question did not name.
- `outline <file-or-folder>` prints headings with line numbers. Use it on any file over about 40 KB, then read only the section: large positions, `blind_spots.md`, `todo_active.md` and the archives grow to that size.
- `tags` shows tag counts and `tags --check` lists tags outside the vocabulary, entry files without a domain or a purpose, and the last two weeks' log-entry tags outside the vocabulary; `audit` reports index gaps, missing frontmatter, name clashes, oversized files, dead `related:`/`sources:` paths and `[src:]` markers that point nowhere.

Plain `rg` works as well and is the better tool for an exact string. What makes a search land:

- **People and projects are named consistently.** A person's first name and a project's slug (the `project:` value on its tasks) are the search terms; they are also the name tags on entry files and on daily-log entries, so `find --tag <name> --scope logs` gives every entry they came up in.
- **Claims carry their source.** `[src: YYYY-MM-DD filename]` and `[observed: YYYY-MM-DD]` point from a claim to the day or the source it rests on. Follow one when a hedge, a quotation or the original context matters.
- **Questions have ids.** `Q-###` is the same string in the questions library, the file the question is about, and the log of the run that raised it.
- **Background for an answer** usually sits one hop away: a position's `related:` and `sources:` frontmatter, a person file's links, a project's `overview_<slug>.md`. Read that hop when the question is a judgement call, skip it for a lookup.

Who said it matters as much as where it is: a `> **Reading** (agent, …; unratified)` block is an agent's interpretation and is never reported as the user's view, and `[UNCERTAIN]` marks a claim they hold loosely.

## Sections

| Section | What lives here |
|---------|----------------|
| `content/identity/` | Self-model: profile, psychology, values, goals, habits, expertise, medical. Integrations subfolder for optional company/writing-repo sync. |
| `content/people/` | Personal CRM. One `.md` file per person, organized by closeness (`inner_circle/`, `friends/`, `professional/`, `acquaintances/`). |
| `content/positions/` | The user's views on topics in the world: claims, cruxes, evolution, and the tensions between them. |
| `content/tasks/` | Personal todo. The list in `todo.md`, `todo_active.md` and `todo_backlog.md`, synced with Google Tasks. Archive for completed items. |
| `content/projects/` | Sustained personal initiatives; the live table is `content/projects/_index.md`. |
| `content/conditions/` | Personal causal model — pattern map, trigger catalog, supports catalog, feedback loops. What gives rise to what. |
| `content/tracking/` | Daily quantitative self-measurement; the data `conditions/` patterns get checked against. Use `/track`. |
| `content/history/` | Biographical and developmental background — formative experiences that ground current-state documents. Populated through narration, not daily processing. |
| `content/synthesis/` | Cross-domain integration — developmental arcs, whole-library analyses, the deep-integration queue, weekly threads. |
| `content/wisdom/` | Settled understanding (principles, perspectives, lessons, reflections) and the thinking layer beneath it (observations, article ideas, reminders, long-term vision). Use `/wisdom`. |
| `content/books/` | Reading catalog: books the user liked, with their verdicts. |
| `content/zources/` | Raw source inputs: pending in the root, routed ones in `zources/processed/`, those with a full `/incorporate` pass in an integrated folder beside it. |
| `content/personal_admin/` | Practical life admin (home, vehicles, pets, finances), outside the self-model. |
| `content/career/` | **Optional.** Self-contained career module — professional profile, master CV, job applications. Has its own `CLAUDE.md`. Deletable if the library isn't used for job-hunting. |
| `content/system_design/` | Internal design-reference notes for structuring Claude Code repos (read by `/elevate` and `/refactor`). Dated, model-specific; not part of the personal data model. |
| `daily_logs/` | Raw memory of what the user said, one file per day. (Root-level.) |
| `_log/` | What the automated runs changed: `/incorporate` runs, nightly reviews, and the per-session worklog. (Root-level.) |
| `_steward/` | **Optional.** Brutus's own memory, if the library keeps a steward: its prompt, core, commitments, positions, conversation digests and journal. Only Brutus edits it; any other run leaves a dated, signed note in `_steward/inbox_steward.md`. Its `CLAUDE.md` is the agreement. (Root-level.) |
| `_prompts/` | Context map, personas, check-in and outreach protocols, analytical perspectives. (Root-level.) |

## Root-level files

| File | Purpose |
|------|---------|
| `now.md` | Live dashboard — current focus, this week, current mode. Update frequently. |
| `content/_questions_library.md` | The front of the question queue: the open questions that matter most. Answer here, then ask Claude to ingest. |
| `content/_questions_backlog.md`, `content/_questions_archive.md` | The open questions behind the front eight, and the integrated ones. |
| `_tags.md` | The tag vocabulary: the domains, the names the library already uses, and the topics with their aliases and home files; where tags are required. |
| `SETUP.md` | Fresh-clone bootstrap — secrets, runtimes, OAuth, git identity, the optional server. |
