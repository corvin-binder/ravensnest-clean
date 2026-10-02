# content/career/ — working notes

Context that shapes how to work in this folder. Distinct from `_index.md` (which describes the file layout) and `profile_career.md` (which is the durable artifact).

## What this folder is for

Two goals running in parallel:

1. **Proximate** — prepare specific job applications, one `content/career/applications/<company>/` folder per target. Sequencing and open decisions live in `submission_plan.md`; the per-application process lives in `application_playbook.md`.
2. **Long-term** — maintain a durable knowledge base of your professional self that future applications, pitches, intros, and bios can draw from.

These are not separate jobs. Anything written for a proximate application that has long-term reuse value should be reflected back into `profile_career.md`. Anything in `profile_career.md` that needs to be exposed for a specific application gets restated in that application's folder.

`profile_career.md` is the long-term artifact. `questions_career.md` surfaces gaps and gets answered iteratively. Everything under `applications/` is scoped to one company. A ready-to-copy skeleton lives in `applications/_company_template/`.

## Structure

- **`content/career/` root** — comprehensive sources plus the two cross-company guides (`submission_plan.md`, `application_playbook.md`).
- **`content/career/applications/<company>/`** — directed material and company-specific research, one folder per company, each with its own `CLAUDE.md`. Sent applications without a live process move to `applications/sent_out/<company>/`.

## Working preferences

- **CV process:** research how the company reads CVs, then write the application folder's `cv_<company>.md` directly from `cv_master.md` + `cv_background.md`, cut to length, with no change log above it. The root `cv_master.md` is a mirror of the formatted document you actually send, not an agent-owned draft: do not edit it during tailoring. The user applies what survives in the real document, then refreshes the mirror.
- **CV length and density:** bias toward over-inclusion and let the user curate down. Never force an application into one page or draft a minimal CV that asks the user to supply the substance.
- **Human edit passes are calibration:** when the user pastes back an edited application CV, diff the content choices against the prior draft, preserve the application version, and promote only reusable facts and editorial lessons into `profile_career.md`, `cv_master.md`, `cv_background.md`, and this workflow.
- **Comprehensive vs. directed files — the hard rule.** The `content/career/` root holds the **comprehensive source of truth**: `profile_career.md`, `cv_master.md`, `cv_background.md`, `current_state_career.md`, `intel/`. These contain *all* information about your professional self. Everything under `applications/` holds **directed cuts** — versions tailored to one company and one role. **No piece of information may live only in a directed file.** When something new surfaces during application work — a project detail, a stakeholder anecdote, a corrected fact — reflect it back to the comprehensive source *first*, then derive the directed-version update. Treat directed files as derivations, never origins.

## What goes where

- **Career-facing artifacts** (CVs, essays, cover letters, profile, questions, application sub-folders) → here.
- **Company artifacts** (proposals, pitches, customer notes, sales material) → a company repo, if you keep one. Cite from here when career writing needs that evidence.
- **Identity claims, values, psychology, strengths, weaknesses** → `content/identity/`. Don't re-derive in `profile_career.md`; synthesize with provenance.
- **Historical narrative arc** → `content/history/`. Same.
- **Open questions general to life** → `content/_questions_library.md` at repo root. Career-specific questions → `content/career/questions_career.md`.

## When new applications appear

Copy `applications/_company_template/` to `applications/<company>/`, fill in its `CLAUDE.md` with that company's process and constraints, and register it in `applications/_index.md` and `submission_plan.md`. Do not duplicate `profile_career.md`-level content there — link to it.

Once an application is sent and has no live process, move its folder to `applications/sent_out/<company>/` with its `submission_record.md` in place. Moving a folder breaks its relative pointers in both directions — fix them in the same pass, including the references to it from `_index.md`, `applications/_index.md`, `submission_plan.md`, `application_playbook.md`, `now.md` and `content/tasks/todo.md`.
