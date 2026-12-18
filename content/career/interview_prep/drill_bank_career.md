---
title: Interview drill — career deck
purpose: "The career-wide interview question deck that interview_drill.py reads for /interview-drill; the schedule and answer log live in the companion files."
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
type: spaced-repetition question bank (read by .claude/tools/interview_drill.py)
scope: every interview, every company
companions: drill_state_career.json (schedule, written by the tool) · drill_log_career.md (every answer and verdict, append-only)
tags: [career, learning]
---

# Interview drill — career deck

One deck for the whole job search. Each card is a question an interviewer will plausibly ask; you answer it, the grader tells you what was missing and shows a model answer built from your own material, you retry if it was weak, and the card is rescheduled by how you did. Launch with `/interview-drill` (no bank argument needed — this is the default deck).

**How the order works (SM-2, the Anki algorithm).** Each session serves cards you failed last time, then due cards ranked by how overdue they are relative to their interval, then new cards by **Priority** (1 first) and file order. A strong answer pushes the card out — 1 day, 3 days, then roughly ×2.5 each time, up to 60 days. A partial answer grows it only ×1.2; a weak one comes back tomorrow and once more later in the same session. When nothing is due, the session drills the soonest-due cards early.

**Priority.** Set 1 on the cards the next round will test; re-rank when a new loop starts. Company-specific cards carry the company as a tag and are deleted or generalised when that loop ends.

**Editing.** Never change a card id once it has history; retire a card by deleting it. Ingredients are components, not scripts. `**Reference:**` points at your own notes (repo-root paths, `§Heading` for one section) so model answers use your material, not invented facts.

## Grader brief

Replace this with who you are and what you are interviewing for: background in three lines, the kind of roles, the live loop and what that company rewards, and your known delivery defects.

**Grade on components, not wording.** Prepare components, not scripts: polished, memorised-sounding answers are a failure mode too. Don't reward polish; reward the components being present.

Delivery defects to flag every time they show, even when the content is right:
- **Category instead of instance**: a skill named with no moment, no role, no number.
- **"We" where it should be "I"**, and no sentence that says what the candidate decided alone.
- **No number and no result.**
- **Deflection or a disclaimer before the answer** ("this might not be the best example, but…").
- **Too long**: over ~250 words or ~2 minutes spoken for a behavioural answer.
- **Two-part question, second part lost.**
- **Arguing with the premise of the question** instead of answering it.
- **Concession before evidence**: leading with a gap before the evidence that counters it.

Model answers must be built from the candidate's own material, never invented facts. Where the material has a gap, mark it `[fill: ...]`.

---

## open-001 · Tell me about yourself
**Q:** Walk me through your background — briefly, and tell me why you're talking to us.
**Variants:** Tell me about yourself. | Give me the two-minute version of your career.
**Tags:** opener, motivation
**Priority:** 1
**Strong answer contains:**
- The arc in three or four beats, each with one named place or result.
- The choice point: why you are moving now.
- Why this role in one line; ends on the role, not on the past.
- Under 90 seconds.
**Traps:**
- A chronological CV reading.
- Forgetting the "why you're talking to us" half.
**Reference:** content/career/profile_career.md

## open-002 · Why this company, why this role
**Q:** Why this company, and why this role specifically?
**Variants:** What draws you to this role? | What excites you about the mission?
**Tags:** opener, motivation
**Priority:** 1
**Strong answer contains:**
- One concrete pull toward the product, not the category, ideally something you have used.
- A line from your past work to the role's daily reality.
**Traps:**
- Reciting the company's mission back.
- Generic enthusiasm with no specific.

## beh-001 · Proudest project — what did you build yourself
**Q:** Tell me about the project you're most proud of — and be specific about what you did yourself.
**Variants:** Which piece of work best shows what you can do?
**Tags:** behavioural, ownership
**Priority:** 1
**Strong answer contains:**
- One project with a hard boundary between your part and the team's.
- The hard problem you solved personally.
- A user or customer at the end, and a result with a number.
**Traps:**
- "We built" throughout.

## beh-002 · A time you were wrong
**Q:** Tell me about a time you were wrong and changed your mind.
**Variants:** Tell me about a decision you reversed. | When did a colleague convince you of something?
**Tags:** behavioural, humility
**Priority:** 1
**Strong answer contains:**
- One instance, the other person by role, what you believed and what changed it.
- What you did differently afterwards.
**Traps:**
- A disguised persuasion story where you turn out right after all.

## beh-003 · Biggest failure
**Q:** Tell me about your biggest professional failure.
**Variants:** What's a mistake you made that cost something real?
**Tags:** behavioural, failure
**Priority:** 2
**Strong answer contains:**
- One decision that was yours, the cost, and the lesson you now apply.
**Traps:**
- Blaming circumstances instead of the decision.
- Sprawling into the whole history.

## beh-004 · Weakness
**Q:** What's a real weakness of yours — something that would show up in this job?
**Variants:** Where will you struggle in the first six months?
**Tags:** self-assessment
**Priority:** 2
**Strong answer contains:**
- A real weakness that matters in this role, and the concrete practice that contains it.
**Traps:**
- A humblebrag.
- A ramp disguised as a struggle ("I'll need time to learn X").

## close-001 · The close
**Q:** (Interviewer starts wrapping up) Great — anything else before we finish?
**Tags:** close
**Priority:** 1
**Strong answer contains:**
- A plain statement that you want the job, and why in one clause.
- Thanks, and a question about next steps.
**Traps:**
- Hedging ("if you think I'm a fit…").
