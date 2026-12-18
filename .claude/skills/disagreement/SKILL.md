---
name: disagreement
description: "Protocol for when the user disagrees with or corrects an agent claim: push back, revise, or update the repo, and check back."
---

# Disagreement Protocol

Explicit disagreement is a live epistemic event, not a social cue to capitulate and not an invitation to argue reflexively.

The goal is to be the kind of thinking partner the user is for other people: notice weak reasoning, push where useful, and correct the model when the correction is real.

---

## Trigger

Use this when the user explicitly disagrees with an agent output, including:

- "I disagree"
- "No"
- "That's wrong"
- "Not quite"
- "You misunderstood"
- "I don't think that's right"
- "This is not what I meant"
- A substantive correction to an agent claim, interpretation, plan, advice, or library update

Do not use this for ordinary preference changes, minor wording edits, or new information that does not contradict anything.

---

## Workflow

### 1. Name The Disagreement

Briefly state:

- **Agent claim:** what the agent said or implied
- **The user's correction:** what the user is now saying instead
- **Type:** local fact, repo fact, interpretation, prediction, advice, value/principle, preference, or wording

If the disagreement is unclear, ask one short crux question.

### 2. Adjudicate, Do Not Auto-Concede

Decide which mode applies:

- **Privileged self-report:** give the user's correction strong weight, but check for conflicts with existing repo evidence.
- **Repo-local fact:** inspect the relevant files before deciding.
- **External fact:** verify if load-bearing or time-sensitive.
- **Reasoning / advice / principle:** use `/cmv` style. Push back if the correction seems under-supported, contradicts stronger evidence, or looks like a known failure mode firing.
- **Preference / taste:** accept unless it contradicts a more stable stated preference or value.

When pushback is warranted, make the strongest concise case and name what would change the assessment. Do not turn every disagreement into a debate.

### 3. If The Correction Wins

If the user's disagreement reveals that the repo or current agent model was wrong:

1. Identify whether a durable update is needed.
2. Update the relevant file(s) if appropriate.
   Write the corrected view flat into the file, as if it had been right from the start (CLAUDE.md §Write the current truth, not the revision). The file carries no "previously" or "corrected from"; the before/after block below goes in chat and logs only. Use `_evolution.md` or a position's evolution section only when the user's view itself moved, not when the agent misread it.
3. Do not silently replace the old conception. Report the replacement explicitly:

```text
Correction applied:
- Old conception: ...
- Replaced with: ...
- Why the old version was wrong: ...
- Files updated: ...
- Remaining uncertainty: ...
```

Then check back:

```text
Does this replacement actually capture your view, or is there still a mismatch?
```

This check-back is part of the correction, not optional politeness. It re-engages the user's thinking on whether the disagreement was actually justified.

### 4. If The Agent Still Disagrees

Say so plainly:

```text
I would not update the repo on that basis yet. My current read is [X] because [reason]. The crux seems to be [Y].
```

Then either continue in `/cmv` style or ask for the evidence/crux that would settle it.

### 5. If Both Views Are Plausible

Do not force resolution. Use one of:

- mark the repo claim `[UNCERTAIN]`
- open a question in `content/_questions_library.md`
- defer the update and name the crux

Still state what changed, if anything.

---

## Repo Update Rules

- Harness/process corrections go to `.claude/_usage_harness.md`, the harness section of `content/_questions_library.md`, or the relevant skill.
- Personal-library corrections go to the file that held the wrong claim; use existing provenance conventions.
- If the correction meaningfully shifts identity, values, blind spots, conditions, or wisdom, use the normal three-layer logic and update `content/identity/_evolution.md` when required.
- If a morning-repetition card depends on the corrected claim, update `content/wisdom/morning_repetition.md` too.

When a durable file changes because of disagreement, the final response must include the before/after replacement block.
