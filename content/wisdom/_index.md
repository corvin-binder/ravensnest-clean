---
title: Wisdom
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Wisdom

Distilled understanding and the thinking layer beneath it. Everything from settled principles down to half-formed observations lives here. Settled wisdom holds only what the user reflexively endorses; a view reached in one session, or still being argued and tested, belongs in `../positions/`.

---

## Structure

### Settled wisdom (flat files)

| File | What goes here |
|------|----------------|
| `principles.md` | Rules for life — behavioral commitments and standards. Unconditional, not situational. |
| `perspectives.md` | Mental models and ways of seeing — useful lenses for understanding situations, people, or systems. |
| `lessons.md` | Hard-won experiential learnings — insights earned through experience, not just reasoned into. |
| `reflections.md` | Gathered thoughts — observations and fragments that feel true but aren't fully articulated yet. |
| `morning_repetition.md` | Spaced-repetition deck surfaced by `/morning`. Not a quotes file — short, action-guiding cards with a due date. Curate monthly via `/morning-deck`. |

### Thinking layer (subfolders)

| Folder | What goes here | File format |
|--------|----------------|-------------|
| `observations/` | Patterns noticed about self, life, or the world. Things worth recording even without immediate use. | `YYYY-MM-DD_title.md` |
| `article_ideas/` | Seeds for writing-lib pieces — a title, a hook, a rough angle. Not drafts (those go in writing-lib). | `article_idea_<topic>.md` |
| `reminders/` | Situational wisdom — "when X comes up, remember Y." | `reminder_<topic>.md` |
| `long_term_vision/` | 5-10 year thinking. What you're building toward at the largest scale. Not goal-setting — vision. | Free-form |

---

## Distinction from related files

- `content/identity/values_and_goals.md` — the compass: *what* matters and *why*. Wisdom is *how* to navigate.
- `content/wisdom/reminders/` — situational triggers: "when X, remember Y." Principles are unconditional; reminders are contextual.
- `content/wisdom/observations/` — patterns still forming. Flat wisdom files are settled.
- `content/wisdom/morning_repetition.md` — a *recurrence surface*, not a second index. A principle belongs on a card only if it is load-bearing, easy to forget under pressure, and useful before the day starts.

If something is still forming, it belongs in `content/wisdom/observations/` first. Promote to a flat file when it has proven itself.

When adding or revising wisdom, also check `morning_repetition.md` if the insight should recur in morning briefings. The deck is not a duplicate index; add only reminders that are action-guiding and easy to forget.

---

## Entry format

Each entry is a `###` heading stating the principle, perspective, or lesson plainly — followed by 1–3 sentences of elaboration. Keep entries short.

For `lessons.md`, add an optional `*Learned from:*` line recording the origin.

---

## Adding new wisdom

Use `/wisdom` to add an entry interactively, or edit the file directly. The test is the one at the top: does the user reflexively endorse it, without being argued into it? If yes, add it; if they are still arguing or testing it, it goes to `../positions/`.
