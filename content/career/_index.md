---
title: Career Index
created: YYYY-MM-DD
last_updated: 2026-09-16
---

# content/career/

Career-facing material in two layers: **comprehensive sources at this level**, and **per-company directed material inside `applications/`**. The rule that keeps them apart is in `CLAUDE.md`: no fact may live only in a directed file.

> **Optional module.** If you're not doing an active job search, delete this entire folder — it's self-contained and not referenced by any other module in the library.

## Start here

- **submission_plan.md** — the entry point for an active search: what to do, in what order, per company, plus standing answers and open decisions.
- **application_playbook.md** — how to run any single application: process patterns, folder recipe, standing lessons.
- **profile_career.md** §"Cross-application standing answers" — comp, start date, level, references, skill-gap wording.
- **current_state_career.md** — why you're applying now.

## Comprehensive sources (this level)

- **profile_career.md** — Synthesized career profile, single source of truth, narrative form. Built from `content/identity/`, `content/history/`, and any company repo. The working "what I bring" document for any application or pitch.
- **cv_master.md** — Read-only mirror of the current, properly formatted CV. Use it as the reference for tailoring, not the place where agents make role-specific edits; the tailored version for a company is written as `applications/<company>/cv_company.md`. Update the real document yourself, then refresh this mirror.
- **cv_background.md** — Everything CV-usable that `cv_master.md` leaves out: extended technical and stakeholder material, named accounts and figures, certifications, publication titles, language variants. The reserve you add *from* when a target warrants it.
- **current_state_career.md** — Personal narrative about *why apply now*. Context for the decision, not a CV item.
- **interview_drill/** — `drill_bank_career.md`, one spaced-repetition deck of interview questions for every loop (`/interview-drill`): answer, get graded feedback and a model answer built from your own material, retry, and the card is rescheduled SM-2 style. State and the attempt log sit alongside once you drill. The shipped deck is a starter set; replace the grader brief and grow the cards.
- **questions_career.md** — Cross-application questions, answered inline and folded back into `profile_career.md` / `cv_background.md`. Company-specific gates live in the company folder instead.
- **cv/** — CV history. A starting `cv_template.md` is here; add dated snapshots of past CVs as source material and don't edit the originals.
- **intel/** — General-purpose research that serves more than one application. See `intel/_index.md`. Anything useful to a second application belongs here, not in a company folder.
- **deep_research/** — Temporary landing area for long research outputs. Route reusable findings to `intel/` and target-specific findings to the relevant application folder.

## applications/ — one folder per company

Each holds directed material and company-specific research only. CV tailoring lives here as the folder's `cv_<company>.md` — one finished document per company, cut to length, derived from the root mirror (playbook P1).

- **`_company_template/`** — the skeleton to copy. Contains:
  - `job_posting_role.md` — the posting, captured verbatim, **including the whole application form**
  - `cv_<company>.md` — the finished, tailored CV for this company
  - `cover_letter/` — `material_<field>.md` → `draft_<field>.md` → `polished_<field>.md`
  - `why_company/` — same trio for the "why this company" essay

  The full folder recipe — including `role_fit.md`, `gates_application.md`, `application_review.md`, and `submission_record.md` — is in `application_playbook.md` §3.

- **`sent_out/<company>/`** — folders for applications already sent with no live process, each carrying its `submission_record.md`.

The live map of company folders is `applications/_index.md`. Per-folder summary rows are not kept here; they go stale within days of every folder move.

## When new applications appear

Copy `applications/_company_template/` to `applications/<company>/` with its own `CLAUDE.md` scoped to that company's process and constraints. Keep comprehensive material at this level — company folders hold derivations only.
