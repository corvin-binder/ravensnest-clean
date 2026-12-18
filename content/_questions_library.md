---
title: Running Questions
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Running Questions

The one place for every question Claude has for the user. Two open sections — library content (starting with onboarding), and harness/repo — plus the archive. Answer in the `A:` block, change `OPEN` → `ANSWERED`, then ask Claude to `/ingest`; `/weekly-review` walks through the open ones. Keep each open section short: roughly 5–8 prompts.

**Status:** `OPEN` (waiting) → `ANSWERED` (your turn done) → `INTEGRATED` (Claude wrote it in, archived below).

**High-leverage questions also go on the Learning list.** A question whose answer would shift a position, a value ranking, a live decision, or the self-model gets a Learning task, `Q-### <short topic> model check` (see `tasks/_index.md` §Learning), so it can be answered by talking it through: the user answers out loud, the tester checks the answer for consistency with their recorded positions and values and for whether it understood them, and the ingest resolves the question. A question answered that way is marked `INTEGRATED <date>` with an italic line pointing to the transcript and the files it went to; its `A:` slot stays theirs. Tensions between positions (`positions/tensions_positions.md`) are a standing source of such questions.

Skim by section. Each entry is one short prompt + an answer block. Partial answers are fine — anything beats nothing.

> _This file is the primary engine for filling the library. The system (and you) add OPEN questions targeting specific files; you answer them; `/ingest` writes the answers in. The onboarding questions below are a starting set: answer what you can, skip what does not apply, and delete this note once the loop is running._

---

## Onboarding

### Q-001 OPEN — Who are you, in facts? → `content/identity/profile_identity.md`
Name, age, where you live, languages, what you do right now, and the two or three background facts anyone working with you should know. Facts only; interpretation comes later.

**A:** _[write here]_

### Q-002 OPEN — What is your focus right now, and what mode are you in? → `now.md`
The one or two things you are primarily working on, what this week has to produce, and whether you are in deep work, recovery, social, or transition mode.

**A:** _[write here]_

### Q-003 OPEN — Who are the people who matter most? → `content/people/inner_circle/`
Five to ten names with one line each: who they are to you, roughly when you last talked, and whether anything is open between you.

**A:** _[write here]_

### Q-004 OPEN — What should be tracked daily? → `content/tracking/tracking_schema.md`
The schema ships with a default set of 1–5 metrics and yes/no flags. Which of them map to a question you actually have about yourself, which should go, and what is missing? Good candidates are the things you already suspect drive your good and bad days: sleep, a practice, a food, a kind of work, a kind of contact. Each column should be able to test a claim you would otherwise only argue from memory.

**A:** _[write here]_

### Q-005 OPEN — What recurs? → `content/tasks/recurring_tasks.md`
The tasks that come back weekly, monthly, or yearly, with the day each is due.

**A:** _[write here]_

### Q-006 OPEN — Where are you an expert, and where a beginner? → `content/identity/expertise.md`
Domains and rough levels, so explanations are pitched right: skip the basics where you know them, slow down where you don't.

**A:** _[write here]_

### Q-007 OPEN — Which recurring failure modes do you already know about? → `content/identity/blind_spots.md`
The three or four mistakes you keep making, what they cost, and the earliest sign that one is about to fire.

**A:** _[write here]_

---

## Open — harness and repo

Questions from `/inquiry` and the harness reviews: how the library and its agents should work. Same slots, same statuses; `/inquiry` maintains this section.

### Q-008 OPEN — Which skills never fire? → `.claude/skills/`
Which skills actually get invoked in a typical week, and which have never fired? The latter are candidates for trimming or for sharper trigger descriptions.

**A:** _[write here]_

### Q-009 OPEN — Which files go stale first? → `now.md`
Which files go stale first — `now.md`, `content/people/`, or `content/tasks/`? Wherever it is, a ritual is missing there. And how often should `now.md` be updated: each session, weekly, or on major shifts?

**A:** _[write here]_

### Q-010 OPEN — Is Google Tasks the right backend? → `content/tasks/`
Is Google Tasks the right task backend here, or should local-only task management be the default?

**A:** _[write here]_

### Q-011 OPEN — Which optional modules earn their place? → `CLAUDE.md`
Which optional modules (`content/career/`, `content/identity/integrations/`, `content/system_design/`) have been touched? The untouched ones can be deleted.

**A:** _[write here]_

### Q-012 OPEN — Does the tracking column set still map to live questions? → `content/tracking/tracking_schema.md`
Does the `/track` default column set still map to a live question, or is it being filled out of habit?

**A:** _[write here]_

### Q-013 OPEN — Where does the agent keep asking the same thing? → `.claude/napkin.md`
Where does the agent keep asking the same thing? That is a rule that belongs in `CLAUDE.md` or `.claude/napkin.md`. And what did the last fresh clone need that `SETUP.md` did not cover?

**A:** _[write here]_

### Q-014 OPEN — How should the people categories be cut? → `content/people/`
Should `content/people/professional/` include company team members, or should they live only in a separate company repo (default: the company repo, unless the personal relationship warrants a file here)? Is a separate family category under `content/people/` needed, or does inner circle cover it?

**A:** _[write here]_

### Q-015 OPEN — Where do finished projects go? → `content/projects/`
Should completed projects stay in `content/projects/` with status `done`, or move to an archive?

**A:** _[write here]_

---

## Integrated questions archive

*Answered + integrated questions move here.*

*No integrated questions yet.*
