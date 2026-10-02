---
title: Application Playbook
created: 2026-08-20
last_updated: 2026-08-20
---

# Application Playbook

How to run any single job application. Read this at the start of a new application, before producing anything. Company-specific judgment belongs in each `applications/<company>/CLAUDE.md`; this file holds only what generalises.

Keep it honest: as you run real applications, add the patterns that actually earned their keep and delete the ones that didn't. A playbook nobody has revised is a guess.

---

## 1. Process patterns

### P1 — One CV file per company, finished and cut

Write the application folder's `cv_<company>.md` directly: research how the company reads CVs, then produce the tailored document from `../../cv_master.md` + `../../cv_background.md`. The root `content/career/cv_master.md` is a mirror of the formatted document you actually send (a Google Doc, a LaTeX build, whatever produces the PDF) and stays untouched during tailoring; you apply what survives in the real document and refresh the mirror afterward.

**Cut it to length yourself.** Whatever length the root mirror fills in the real formatting is the target. Over-include while drafting and then cut — do not hand over a long CV with a ranked cut list and leave the cutting to the user.

**No change logs.** Above the document keep only what changes a decision: the gaps the posting names that the record does not contain, the claim boundaries that must not drift, and any deliberate deviation from the user's own prior edit pass. A numbered "deltas against the baseline" list is commentary about a document nobody sends, and it makes the reader wade through it to reach the CV.

General resume conventions live in §2 below; company-specific CV judgment belongs in the folder `CLAUDE.md`, not in a separate guidelines file.

### P2 — Essay pipeline: `material_<field>.md` → `draft_<field>.md` → `polished_<field>.md`

Three files, three roles:

- **`material_<field>.md`** is *not* a draft. It is **your own words** — pulled from `questions_career.md`, `profile_career.md`, `current_state_career.md` — sequenced into a proposed structure, plus a "leave OUT" list, plus flagged risks.
- **`draft_<field>.md`** you write.
- **`polished_<field>.md`** tightens without injecting content you didn't write.

The draft-first rule holds regardless of a company's AI policy: an agent-written essay creates claims you then have to defend in an interview, in a register that isn't yours.

### P3 — One subfolder per free-text artifact

`cover_letter/`, `why_company/`, and any other long free-text field each get their own material/draft/polished trio. Keeps stages together and stops the folder root filling with near-identical filenames.

### P4 — Divide labour between artifacts explicitly, in writing

Before drafting, state what each artifact carries and what it must not repeat. A typical split:

| Artifact | Job |
|---|---|
| CV | Evidence list. What, where, with whom, with what numbers. |
| "Why this company" essay | Why *this* employer over any other. |
| Cover letter | The through-line connecting the CV bullets, plus the personal or strategic context the form fields can't carry. |

The load-bearing rule is the negative one: **anything that fits naturally in the essay or CV should not be repeated in the letter.** Restate the division per company — the available fields differ, and some flows have no essay at all.

### P5 — Screener questions drive framing, not just answers

Two postings can share near-identical responsibility text and differ only in their screeners — and the screeners reveal the real customer profile, which reorders which evidence leads. Read the screeners and the stated customer segment side by side **before** writing a line.

### P6 — Every artifact gets an explicit "leave OUT" list

Cheap, and it prevents real errors: stale contact details, soft-skills lists, self-deprecating framing, sensitive numbers, weak side projects, logistics already covered by form fields.

### P7 — Feedback conventions on drafts

When the user asks for feedback on a draft:

- Say whether it **answers the question actually asked** — not an adjacent one.
- Flag the strongest moves so they're preserved, and the riskiest moves with the trade-off named. Never silently smooth a deliberate stylistic risk.
- Name what is **missing**.
- Honest over diplomatic.

### P8 — One consolidated review pass, after drafts exist

Synthesise culture sources (careers page, leadership interviews, hiring press) into three
buckets: **application copy edits**, **free-text-field strategy**, **interview prep**. Copy fixes are actionable now; interview material is parked but not lost.

But see G3: run the culture research *before* the essay material file, not after.

### P9 — Question file → answer inline → route back to source

Group questions by urgency — **A**: hard gates blocking submission; **B**: application-strengthening; **C**: long-term profile enrichment. The user answers inline; answers get folded into `profile_career.md` / `cv_background.md` / drafts.

Keep company gates in `applications/<company>/gates_application.md`. Reserve root `content/career/questions_career.md` for durable, cross-application questions.

### P10 — Close the comprehensive/directed loop the same session

`content/career/CLAUDE.md`'s hard rule: **no fact may live only in a directed file.** After writing a CV or application copy, inspect any new evidence that surfaced and record it in `cv_background.md` if it is situational, `profile_career.md` if it has broader narrative value. Role-specific wording stays local.

### P11 — A user-edited application CV is the strongest calibration artifact

When the user pastes back an edited CV, preserve it as authoritative for that application and diff it against the prior agent draft. Separate company-specific choices from reusable improvements, then promote only the reusable layer into `profile_career.md`, `cv_master.md`, `cv_background.md`, and this playbook.

---

## 2. Content: what transfers, what doesn't

Build a **reusable evidence bank** at `content/career/` root — the framings, arcs, and numbers that work in more than one application. Mark each entry with what has to change per target.

Keep a matching list of **directed-only** content that must never be reused verbatim. The sharpest example is the "why this company" argument: superlative claims ("the one company I'd work for") are load-bearing in the application they were written for and **false in every other one** — and these companies talk to each other. The generic half ("why is someone with my background applying at all") can be settled once at root; the specific half is written fresh every time.

Also watch for content that *looks* company-specific but is actually general — nontraditional backgrounds read as an asset in more places than the one that said so out loud — and for company-stated conventions that are **not** general practice. Verify before promoting a rule.

Standing conventions worth settling once, at root:

- Length and format baseline for the CV, and the fact that it is a mirror, not a draft.
- Reverse chronological; one-line scope statement then evidence-dense bullets.
- Verb-first bullets that are numeric *or* name a real stakeholder. Outcome, not output.
- Judgment, not duties. No first-person pronouns. No photo, DOB, or marital status.
- Compact grouped skills, no proficiency bars. ATS-readable keywords appearing naturally.
- **Over-include; the user cuts.** Never draft a minimal CV and ask them to fill in the substance.
- **Calibrated honesty about stretches.** Write down where a skill is real and where it is adjacent, and keep that boundary in every application. Overclaims are interview traps.

---

## 3. Standard structure for a new company folder

Copy `applications/_company_template/` and produce in this order. Steps 1–3 are research output; 4 onward is application work.

0. **`CLAUDE.md`** — target roles, live links, the directed-cut rule, per-company constraints.
1. **`job_posting_<role>.md`** — one per posting, captured verbatim. **Capture the whole application form, not just the description** — screeners, free-text fields, dropdowns. This is usually the single most valuable artifact in the folder (P5).
2. **`company_research.md`** — values and culture as the company states them, leadership interviews, hiring press, who its customers actually are.
3. **`application_process.md`** — stages, tools, timelines, **the company's candidate AI policy**, interview format, comp data.
4. **`role_fit.md`** — requirement → evidence → confidence table, derived from `../../cv_master.md`, `../../cv_background.md`, and `../../profile_career.md`. Keep it per-company; it does not transfer.
5. **`gates_application.md`** — the company's screener questions, each with an honest answer and one concrete instance ready for interview. Route durable answers back to `../../profile_career.md` (P9).
6. **`cv_<company>.md`** — the finished, tailored CV for this company, built from `../../cv_master.md` and `../../cv_background.md` and cut to length (P1). Company-specific CV judgment goes in this folder's `CLAUDE.md`; no guidelines file, no edit brief.
7. **`<field-name>/`** — one subfolder per free-text field, each `material_<field>.md` → `draft_<field>.md` → `polished_<field>.md` (P2, P3). Write the artifact-division table first (P4).
8. **`application_review.md`** — one consolidated pass after drafts exist (P8).
9. **`submission_record.md`** — what was actually submitted, when, which file versions, the answer given to every form field, and the outcome. **Write this one.** Without it there is no way to tell later whether an application went out, on what date, or with which CV version.

---

## 4. Standing lessons

**G1 — Settle cross-application inputs once.** Compensation stance, earliest start date, self-assessed level, references, and the standing answer to "why are you applying at all" belong in `profile_career.md` §"Cross-application standing answers" — not re-derived per company at 11pm.

**G2 — Timelines are authoritative in one place.** Pick the file that governs employment dates (normally `cv_master.md`) and make every other file match it. Inconsistent tenure claims across a CV, LinkedIn, and a cover letter are a real rejection risk, and the fix is cheap if done early.

**G3 — Run culture research before the essay material file.** Otherwise the review pass becomes a list of structural rewrites to copy that already exists.

**G4 — Capture screeners at step 1**, before the CV exists. Discovering them late forces reordering of evidence you have already written around.

**G5 — Keep a standing list of published, linkable work.** The strongest evidence of engagement with a company's domain is useless if it is still a draft when the application is due.

**G6 — Capture every company's candidate AI policy.** Silence is not permission, and the honest answer to "did you use AI" should be the same everywhere.

**G7 — Audit for stranded evidence every session.** Any fact that surfaces during application work and lives only in a directed file is lost. Route it back the same session (P10).

**G8 — General research never lives in a company folder.** If something would help a second application, it belongs in `content/career/intel/` the moment it is written.

---

## First 30 minutes of a new application

1. Read `applications/<company>/CLAUDE.md`, then this file.
2. Capture the full application form, screeners included (P5, step 1).
3. Read the screeners and the stated customer segment together; decide which evidence leads (§2).
4. Write `role_fit.md` from `cv_master.md` + `cv_background.md` — before drafting, so gaps are visible while there is still time to fill them.
5. Check the standing root facts (G1, G2). If any are load-bearing for this company, resolve them at root first.
