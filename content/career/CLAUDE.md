# content/career/ — working notes

How to work in this folder. `_index.md` maps the files; `profile_career.md` is the durable artifact.

## Mode

[One line you keep current: "actively looking", "not actively looking", or "one process open", with the date it last changed.] The mode decides how agents treat this folder. While actively looking, `submission_plan.md` is the live entry point. While not looking, the finished search is parked in an archive folder (`zz_job_search_<year>/`, sorted to the bottom): read it for evidence and reusable wording, but don't treat its "next steps" as live. A single outside process that stays open while you are not looking keeps its own folder under `applications/`.

## What this folder is for

Two goals running in parallel:

1. **Proximate** — prepare specific job applications, one `applications/<company>/` folder per target. Sequencing and open decisions live in `submission_plan.md`; the per-application process lives in `application_playbook.md`.
2. **Long-term** — maintain a durable knowledge base of your professional self that future applications, pitches, intros, and bios can draw from.

These are not separate jobs. Anything written for a proximate application that has long-term reuse value is reflected back into `profile_career.md`. Anything in `profile_career.md` that needs to be exposed for a specific application gets restated in that application's folder.

## Structure

- **`content/career/` root** — the comprehensive sources (`profile_career.md`, `cv_master.md`, `cv_background.md`, `current_state_career.md`, `questions_career.md`, `intel/`) plus the two cross-company guides (`submission_plan.md`, `application_playbook.md`).
- **`interview_prep/`** — the reusable toolkit for any process: the spaced-repetition deck `drill_bank_career.md` (`/interview-drill`), and, as you build them, a behavioural story bank and salary negotiation notes.
- **`applications/<company>/`** — directed material and company-specific research, one folder per company, each with its own `CLAUDE.md` (status, people, next step). A process with several conversations keeps one folder per round under *rounds/*. A ready-to-copy skeleton lives in `applications/_company_template/`. Sent applications without a live process move to `applications/sent_out/<company>/`.
- ***current_situation/*** (optional, create when needed) — private decision support when you are weighing paths against each other (stay, an offer, your own company). Time-bound analysis, not application copy: an overview of the current status of every path, then `options_` and `decision_frame_` files for weighing terms once they exist.

## Rules

- **Comprehensive vs. directed — the hard rule.** The root (plus *current_situation/* and `intel/`) is comprehensive: it holds *all* information about your professional self. Everything under `applications/` is a directed cut for one company and one role. **No fact may live only in a directed file:** when something new surfaces during application work (a project detail, a stakeholder anecdote, a corrected fact), reflect it to the comprehensive source first, then derive the directed version. Role-specific wording stays local.
- **CV process:** research how the company reads CVs, then write `cv_<company>.md` in that company's folder as one finished document from `cv_master.md` + `cv_background.md`, cut to the two-page baseline. No edit briefs or diffs against a baseline: you send the CV, not the change log. `cv_master.md` mirrors the formatted document you actually send and stays untouched during tailoring; you apply what survives in the real document and refresh the mirror. Full rules in `application_playbook.md`.
- **CV length and density:** two pages is the baseline. Over-include while drafting and let the user curate; never draft a minimal CV that asks the user to supply the substance.
- **Human edit passes are calibration:** when the user pastes back an edited CV, diff the content choices against the prior draft, keep the application version, and promote only reusable facts and editorial lessons into `profile_career.md`, `cv_background.md`, and this workflow.

## What goes where

- **Career-facing artifacts** (CVs, essays, cover letters, profile, questions, interview prep) → here.
- **Company artifacts** (proposals, pitches, customer notes, sales material) → a company repo, if you keep one. Cite from here when career writing needs that evidence.
- **Identity claims, values, psychology, strengths, weaknesses** → `content/identity/`; **historical arc** → `content/history/`. Don't re-derive in `profile_career.md`; synthesise with provenance.
- **Open questions:** general → `content/_questions_library.md`; career-specific → `questions_career.md`; company-specific gates → the company folder.
- **People met in a process** (recruiters, interviewers) → `content/people/` once they matter beyond one round.

## When a process starts or ends

- **New process:** copy `applications/_company_template/` to `applications/<company>/`, fill in its `CLAUDE.md` with that company's process and constraints, and register it in `applications/_index.md` and `submission_plan.md`. Do not duplicate `profile_career.md`-level content there; link to it.
- **Process ends:** move the folder to `applications/sent_out/<company>/` with its `submission_record.md` in place, keeping its *rounds/* shape, and update the overview in *current_situation/* if you keep one.
- **Search ends:** move the whole search (submission plan, applications, research) into `zz_job_search_<year>/` with its own `_index.md`, and set the mode line above.
- **Search restarts:** start from the archived submission plan and shortlist, re-verify every posting, and decide with the user whether the archive folder becomes live again or a new one starts.
- **Moving a folder breaks its relative pointers in both directions** — fix them in the same pass, including the references to it from `_index.md`, `applications/_index.md`, `submission_plan.md`, `application_playbook.md`, `now.md` and the task list (`content/tasks/todo*.md`).
