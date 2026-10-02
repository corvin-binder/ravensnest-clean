---
title: Personal Library Index
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Personal Library

Personal life operating system. Single source of truth for identity, relationships, tasks, projects, and reflections.

Before doing anything in this library, read `_prompts/context_repo_structure.md`.

---

## Structure

| Section | What lives here |
|---------|----------------|
| `content/identity/` | Self-model: profile, psychology, values, goals, habits, expertise, medical. Integrations subfolder for optional company/writing-repo sync. |
| `content/people/` | Personal CRM. One `.md` file per person, organized by closeness (`inner_circle/`, `friends/`, `professional/`, `acquaintances/`). |
| `content/tasks/` | Personal todo. Main list in `todo.md`. Archive for completed items. |
| `content/projects/` | Sustained personal initiatives — one directory per project, with overview/plan/progress. |
| `content/conditions/` | Personal causal model — pattern map, trigger catalog, supports catalog, feedback loops. What gives rise to what. |
| `content/tracking/` | Daily quantitative self-measurement — 1–5 metrics and yes/no flags, one row per day. The data the `content/conditions/` patterns get checked against. Use `/track`. |
| `content/history/` | Biographical and developmental background — formative experiences that ground current-state documents. Populated through narration, not daily processing. |
| `content/synthesis/` | Cross-domain integration — persistent pattern documents, developmental arcs, weekly threads. Where the most value accumulates over time. |
| `content/wisdom/` | Settled understanding (principles, perspectives, lessons, reflections) and the thinking layer beneath it (observations, article ideas, reminders, long-term vision). Use `/wisdom`. |
| `daily_logs/` | Append-only raw memory — one file per day of what you actually said, written by `/conversation-log` before anything routes it. |
| `content/zources/` | Raw source inputs (transcripts, pasted text, exported notes) awaiting `/ingest` or `/incorporate`; processed sources move to `content/zources/processed/`. |
| `_log/` | Audit trail — `/incorporate` writes its change-sets to `_log/incorporate/`. |
| `_prompts/` | System prompts, the persona and mode prompts, interaction templates, analytical perspectives. |
| `content/career/` | **Optional.** Job-search module — CV, applications, professional profile. Delete the whole folder if you're not doing active job searching. |
| `content/system_design/` | **Reference only.** Design notes on configuring Claude Code well. Read during `/refactor` sessions; not operational content. |
| `content/phone_audio/` | Landing folder for voice notes — transcribe with `/transcribe`, save the transcript to `content/zources/`, delete the audio. |

## Key single files

| File | Purpose |
|------|---------|
| `now.md` | Live dashboard — current focus, this week, current mode. Update frequently. |
| `content/_questions_library.md` | Every open question for the user — library content and harness alike. Ships with the onboarding set; answer here, then ask Claude to ingest. `/weekly-review` walks through it. |
| `content/history/question_bank_life_interview.md` | Prompt bank for deliberate self-documentation sessions — move a question into `content/_questions_library.md` when you want to answer it. |
| `_todo.md` | Library maintenance backlog — files to create, update, or restructure. |
| `_tags.md` | Tag index for cross-cutting search. |
| `content/history/decision_log.md` | Append-only chronological log of significant life decisions with context and reasoning. |
| `_processing_log.md` | Lightweight log of conversations and sessions that changed the library. |
| `SETUP.md` | Fresh-clone bootstrap — secrets, runtimes, OAuth, git identity. |

## Where to start

- **New session**: Read `now.md`, then check `content/_questions_library.md` for anything worth addressing.
- **Adding a task**: Go to `content/tasks/todo.md`.
- **Looking up a person**: Go to `content/people/[category]/[name].md`.
- **Recording wisdom**: Use `/wisdom` or go to `content/wisdom/` subfolders.
- **Company-personal crossover**: See `content/identity/integrations/company_sync.md`.
- **Weekly review**: Run `/weekly-review` — Argus walks through everything waiting on you and writes the outcomes back.
