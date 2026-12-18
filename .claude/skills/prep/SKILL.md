---
name: prep
description: "Brief for a high-stakes situation (pitch, hard conversation, negotiation): stakes, failure modes, opening, questions."
argument-hint: "[situation — e.g. 'investor call', 'hard conversation with a cofounder', 'conference talk']"
effort: high
---

# Prep

Structured prep for a high-stakes situation. Output is one screen, scannable in 60 seconds before walking in.

If the user wants stress-testing, use the direct challenge style from `/cmv`.

## Trigger

- `/prep [situation]` — preferred. The situation should name what's happening + with whom + what's at stake.
- `/prep` (no arg) — ask: "What's the situation? Who's involved? When?"

## Input gathering

Ask, briefly, only the items not inferable from what the user gave with the command:

1. **Situation type** — investor pitch / hard conversation / sales call / hire / negotiation / talk or workshop / other
2. **Who** — name(s) of people involved (so person files can be loaded)
3. **When** — to calibrate urgency
4. **Desired outcome** — one sentence: what does success look like
5. **Constraints** — anything off-limits, anything must-mention

Don't ask everything — infer what you can.

## Files to load

- For each named person → `content/people/` (recurse) and `company-lib/contacts/` if business-adjacent. Use `/brief` semantics for person-context.
- `content/identity/blind_spots.md` — to flag failure modes for this situation type
- `content/identity/values_and_goals.md` — to surface non-negotiables that might collide
- `content/identity/psychology.md` — communication style, default roles and tendencies in conversation
- `content/wisdom/principles.md` and `content/wisdom/perspectives.md` — relevant rules / frames
- `content/positions/` (start with `python3 .claude/tools/library_find.py topic <subject>`) — the user's recorded views on any topic likely to come up (an interview question on their field, a pitch touching a stance they hold), so what the user says matches what they hold; flag a planned line that drifts from the record
- `content/wisdom/reminders/` — situational reminders matching the situation type
- `now.md` — current focus, energy, mode
- Relevant project file in `content/projects/` if the situation is project-scoped (e.g., investor pitch → company-lib material; a talk → `content/projects/<slug>/`)
- Recent debriefs in `content/wisdom/observations/` mentioning the same person or situation type

## Output: the prep brief

Produce this. Tight, no filler. Skip any section with nothing real to say.

```
## Prep — [Situation] — [Date/time if known]

**Stakes**
[1-2 sentences: what's actually on the line. Money, relationship, opportunity, identity.]

**Desired outcome**
[The single sentence the user gave. Make it concrete enough to know if it landed.]

**Who's in the room**
- [Name] — [one-line context from person file: role, relationship, what matters to them]
- [Name] — ...

**Open loops with these people**
- [Anything unresolved, promised, last-discussed — pulled from person files]

**Their likely position / objections / asks**
- [Best-guess of what they want, what they'll push back on, what they'll ask]

**Your failure modes here** *(from blind_spots.md, filtered to this situation type)*
- [Pattern title] — [how it would show up here specifically]
- ...

**What to ask** *(2-4 questions you want answers to, that you wouldn't naturally ask)*
- ...

**What not to over-explain**
- [Things you tend to over-explain that this audience doesn't need — calibrated to expertise]

**First 60 seconds**
[How to open. The one move that anchors the conversation in your favor.]

**Reminders**
- [Any content/wisdom/reminders/ entries matching this situation]
- [Any principle from content/wisdom/principles.md at risk]
```

## Failure-mode filtering

Read `content/identity/blind_spots.md` at runtime and pull the patterns whose descriptions and detection signals match this situation type. The pattern list evolves, so select against what's actually in the file rather than a fixed situation-to-pattern table. Always include patterns where today's `now.md` energy/state suggests elevated risk (e.g., low sleep plus a pattern that fires under fatigue).

## Cross-system

- Set `prep: done — YYYY-MM-DD` on the situation's task in `content/tasks/todo*.md` (and push it)
- After the situation, prompt `/debrief` so the result feeds back (and if a pattern fired, `/pattern`)
- If the prep surfaces a values conflict, suggest `/decide` instead

## Notes

- One screen. If it doesn't fit on one screen, you're padding.
- Don't moralize about the failure modes — name them, don't lecture.
- The prep brief is the artifact. The user reads it cold before walking in. Write for that moment.
