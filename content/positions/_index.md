---
title: Positions Index
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Positions

Where you stand on topics out in the world, in your own words: technology, ethics, politics, how to live, anything you hold a view on that could be wrong. Model checks, `/cmv` debates, chats and voice notes feed it.

## What goes where

- **Here:** their view on a topic: the claims, how sure they are (hedges verbatim), the cruxes, how the view changed, and the challenges it has met. A position can be tentative, contested, or later abandoned; the file keeps that history.
- **`../identity/stated_values.md`:** the value layer, meaning what they care about and the conclusions they draw for their own life. When a position has a value-level conclusion, it goes there too, in a line or two, pointing back here.
- **`../wisdom/`:** only what they reflexively endorse, meaning principles they would state without being argued into them. A view reached in one session, or still being tested, belongs here instead.
- **`../identity/expertise.md` and the processed transcript:** textbook knowledge that gets checked in a model check. The expertise row carries the level; the transcript is the record of the model. Those are not positions.

## Files

One file per topic: `position_<topic>.md`. Split a topic when a model check tests part of it on its own; otherwise extend the existing file. List each file here with a one-line summary of what it covers, so a lookup can find the topic without opening every file.

| File | Topic |
|------|-------|
| `tensions_positions.md` | Places where two positions pull against each other; each one becomes a question |
| [`position_<topic>.md`] | [one line: the topic and the sub-questions the file covers] |

## File shape

```
---
title: Position — <topic>
created / last_updated
status: held | tentative | revised | abandoned
tested: [date and kind of each session that tested it]
sources: [transcripts and notes, with dates]
related: [other position files, the stated_values section, project or career files]
---

# <Topic>

Sections by sub-topic, each with a `From: [src: …]` line and the claims as bullets, quoted where the wording matters, hedges kept.

## Cruxes          what would change their mind: their words, or "unstated"
## Open questions  Q-### ids and Learning tasks
## Evolution       dated one-liners: what changed and in which session
## Challenges on record   objections met: how they answered, or an unratified Reading if they didn't
```

## Rules

- Authorship: only what the user said or explicitly agreed to is written as theirs. An argument from a tester or chat model that they did not take up goes under Challenges on record as a `> **Reading** (agent, …; unratified)` block, never into the position.
- On every new or changed position, read the related files and check it against the user's other positions. Record a real conflict in `tensions_positions.md`, and turn it into a question in `../_questions_library.md` with a Learning task, so the next model check can settle it.
- A position that shifts the self-model also gets a line in `../identity/_evolution.md`.
