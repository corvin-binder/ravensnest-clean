---
title: Career Index
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# content/career/

Career-facing material in two layers: **comprehensive sources at this level**, and **per-company directed material inside `applications/`**. The rule that keeps them apart is in `CLAUDE.md`: no fact may live only in a directed file.

> **Optional module.** If you're not doing a job search and don't want to keep a professional profile, delete this entire folder — it's self-contained and not required by any other module in the library.

**Status:** [actively looking / not actively looking / one process open — with the date. Keep it in step with the mode line in `CLAUDE.md`.]

## Live — open these

- **submission_plan.md** — the entry point for an active search: what to do, in what order, per company, plus standing answers and open decisions.
- **applications/<company>/** — each live process: `CLAUDE.md` holds status, people, and next step; *rounds/* per conversation once interviews start. The live map is `applications/_index.md`.
- **current_situation/** (optional) — private decision support while you weigh paths against each other; create it when you need it (`CLAUDE.md` §Structure).

## Durable — reuse for any process

- **profile_career.md** — narrative career profile, single source of truth. Built from `content/identity/`, `content/history/`, and any company repo. §"Cross-application standing answers" holds comp, start date, level, references, and your core interview stories.
- **cv_master.md** — read-only mirror of the current, properly formatted CV (the two-page length baseline). The tailored version for a company is written as `applications/<company>/cv_<company>.md`. Update the real document yourself, then refresh this mirror.
- **cv_background.md** — everything CV-usable that `cv_master.md` leaves out: extended technical and stakeholder material, named accounts and figures, certifications, publication titles, language variants. The reserve you add *from* when a target warrants it.
- **current_state_career.md** — the short, externally usable "why now" narrative.
- **questions_career.md** — cross-application questions with answer slots, folded back into `profile_career.md` / `cv_background.md`. Company-specific gates live in the company folder instead.
- **application_playbook.md** — how to run any single application: process patterns, folder recipe, standing lessons.
- **interview_prep/** — the toolkit.
  - `drill_bank_career.md` — one spaced-repetition deck of interview questions for every loop (`/interview-drill`): answer, get graded feedback and a model answer built from your own material, retry, and the card is rescheduled SM-2 style. State and the attempt log sit alongside once you drill. The shipped deck is a starter set; replace the grader brief and grow the cards, adding company cards when a loop's format is known.
  - Add a behavioural story bank (candidate answers to the standard behavioural questions, and how to pick between them) and salary negotiation notes here as you build them.
- **cv/** — CV history. A starting `cv_template.md` is here; add dated snapshots of past CVs as source material and don't edit the originals.
- **intel/** — general-purpose research that serves more than one application. See `intel/_index.md`. Anything useful to a second application belongs here, not in a company folder.
- **deep_research/** — temporary landing area for long research outputs. Route reusable findings to `intel/` and target-specific findings to the relevant application folder.

## applications/ — one folder per company

Each holds directed material and company-specific research only. CV tailoring lives here as the folder's `cv_<company>.md` — one finished document per company, cut to length, derived from the root mirror.

- **`_company_template/`** — the skeleton to copy. Contains:
  - `job_posting_role.md` — the posting, captured verbatim, **including the whole application form**
  - `cv_company.md` — rename to `cv_<company>.md`: the finished, tailored CV for this company
  - `cover_letter/` — `material_<field>.md` → `draft_<field>.md` → `polished_<field>.md`
  - `why_company/` — same trio for the "why this company" essay

  The full folder recipe — including `role_fit.md`, `gates_application.md`, `application_review.md`, and `submission_record.md` — is in `application_playbook.md`.

- **`sent_out/<company>/`** — folders for applications already sent with no live process, each carrying its `submission_record.md`.

Per-folder summary rows are not kept here; they go stale within days of every folder move.

## Dormant

- **zz_job_search_<year>/** — a finished or paused search, kept intact with its own `_index.md`: read it for evidence and reusable wording, not as live next steps. None exists until you park a search.
