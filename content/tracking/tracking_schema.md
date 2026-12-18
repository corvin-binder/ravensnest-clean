---
title: Tracking Schema
purpose: "Canonical definitions of the tracked daily fields, with the 1 to 5 anchors and yes/no questions, read by /track and /evening when rating a day."
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
tags: [routines, tracking]
---

# Tracking Schema

The canonical definition of every tracked field. This file is the list to look at when answering the daily check — read the anchors, give the number, move on.

> _This is a starter schema. The columns below are a reasonable default, not a prescription — keep the ones that can test a claim some other file in your library already makes, delete the rest, and add your own. A column with no question behind it is a column you will stop filling in three weeks. Delete this note once you have made the schema yours._

Two rules make the data worth analyzing later:

1. **An anchor means the same thing in March as it does today.** Rate against the written anchor, not against how the last few days felt. Drift is what kills correlation work.
2. **Blank is a real answer.** `-` means *not answered*, not *no* and not *average*. Never guess a rating to fill a cell — a blank costs one observation, a guess poisons the column. A range or rough answer is not a blank: take the midpoint (decimals are fine) or map the wording to the nearest anchor.

Adding, renaming, or retiring a field is a schema change: follow the procedure in `_index.md` so the history stays interpretable.

---

## The daily check

This is the part to open and read from. Answer down the list; the anchors further down are there for when a number isn't obvious.

It splits in two. **Sleep is asked in the morning**, because the night belongs to the morning that ended it and answering it at bedtime — or, worse, a day later — is reconstruction. Everything else is asked in the evening, when the day is done.

### Morning

| | |
|---|---|
| `slp_q` | **Sleep quality** — last night, 1–5 |
| `slp_h` | **Sleep hours** — decimal, e.g. `7.5` |

Both fill the row for the date the night *ended* on. `/morning` asks them; `/evening` and the evening checklist only echo whatever is there.

### Evening

**Rate 1–5.** `-` if you'd be guessing.

| | |
|---|---|
| `mood` | **Mood** — how the day felt overall |
| `ener` | **Energy** — capacity available |
| `calm` | **Calm** — equanimity, how reactive the day was |
| `crea` | **Creativity** — ideas, output, generativity |
| `prod` | **Productivity** — what actually moved, not effort |
| `enga` | **Engagement** — how present and invested, vs. autopilot |
| `rel` | **Relationships** — how the close connections *felt* |
| `hlth` | **Health** — body in general, digestion excluded |
| `dig` | **Digestion** |

**Yes or no.** `1` / `0`, or `-` if it didn't come up.

| | |
|---|---|
| Practice | `med` meditated · `yoga` yoga or stretching · `lift` lifted or strength work · `walk` walk or real time outdoors · `sick` any illness symptoms |
| Sleep | `bed_late` went to bed later than intended |
| Food | `diet` broke a diet rule you are testing · `caff` had caffeine, any source · `late_meal` ate within ~3h of bed |
| Work | `deep` one uninterrupted block of real work · `wrote` wrote something substantive · `read` read long-form · `admin` did any admin or bureaucracy |
| Social | `in_person` saw someone in person · `close` meaningful time with someone close · `conflict` friction or a hard conversation |
| Context | `away` away from home base · `binge` extended passive consumption |

The evening checklist (`.claude/tools/evening_checklist.py`) reads its fields from these tables, so a column added or removed here changes it too. Each yes/no item is `` `code` label ``, the code matching a column in the `## Flags` table.

Answering in any format works — `/track` parses prose, a bare list of numbers, a voice note, or a chat message. Only a deliberate pass down this list marks the row `src: chk`.

---

## Metrics — 1 to 5

One row per day in the `## Metrics` table of `daily/YYYY.md`. Values: `1`–`5`, or `-` if the day's entry didn't speak to it.

### mood

How the day felt, overall emotional tone.

| | |
|---|---|
| 1 | Flat, low, or actively bad |
| 2 | Muted — under the usual baseline, not distressed |
| 3 | Neutral, unremarkable |
| 4 | Good — noticeably above baseline |
| 5 | Great — a day that stands out upward |

### ener

Physical and motivational energy available. Often the column other columns explain: if your `content/conditions/` files make a claim about what drains or restores energy, this is where it gets tested.

| | |
|---|---|
| 1 | Depleted — pushing through everything |
| 2 | Low — reduced capacity, deferring things |
| 3 | Okay — ordinary working energy |
| 4 | Strong — capacity to spare |
| 5 | Charged — as good as it gets |

### calm

Equanimity, or its absence. How reactive the day was — how quickly things landed and how long they stuck.

| | |
|---|---|
| 1 | Reactive, agitated, thin-skinned |
| 2 | Tense — holding it together with effort |
| 3 | Ordinary |
| 4 | Settled — things landed and passed |
| 5 | Spacious — clearly non-reactive |

*Worth keeping if you have a contemplative practice and want to know whether it moves reactivity. Cheap to retire if it turns out to say nothing.*

### crea

Creative output and generativity — writing, ideas, angles, connections.

| | |
|---|---|
| 1 | Nothing — no generative motion |
| 2 | Stale — effortful, derivative |
| 3 | Some — ordinary idea flow |
| 4 | Flowing — ideas arriving faster than they can be written down |
| 5 | Unusually generative — a day that produced something real |

### prod

How much actually moved. Output, not effort or hours.

| | |
|---|---|
| 1 | Nothing moved |
| 2 | Scattered — motion without progress |
| 3 | Some — ordinary day's work |
| 4 | Solid — the important things advanced |
| 5 | A lot moved — unusually productive |

### enga

Engagement with the day — how present and invested versus how much on autopilot. Distinct from `prod` (a day can produce a lot while disengaged) and from `ener` (engagement can be high on low energy).

| | |
|---|---|
| 1 | Withdrawn, disinterested |
| 2 | Going through the motions |
| 3 | Present |
| 4 | Invested — actually cared about what was happening |
| 5 | Absorbed |

### rel

How relationships felt today — the close ones, in aggregate. Rate the felt state of the connections, not how much contact happened (`in_person` and `close` carry the contact).

| | |
|---|---|
| 1 | Strained — active friction or rupture |
| 2 | Distant — disconnected, out of contact, avoidant |
| 3 | Fine — nothing notable either way |
| 4 | Warm — good contact, felt connected |
| 5 | Close — genuinely nourishing |

### hlth

General physical health, excluding digestion (which has its own column).

| | |
|---|---|
| 1 | Unwell — illness, pain, or clearly impaired |
| 2 | Off — something is wrong, still functional |
| 3 | Baseline |
| 4 | Good — noticeably well |
| 5 | Excellent — body is a non-issue in the best way |

### dig

Digestion. Worth a column of its own only if food is a live question for you; it is the outcome the food flags exist to predict. Drop it otherwise.

| | |
|---|---|
| 1 | Bad — pain, significant distress |
| 2 | Bloated or uncomfortable |
| 3 | Fine — minor stuff, nothing notable |
| 4 | Good |
| 5 | Unnoticed — no awareness of digestion all day |

### slp_q

Quality of last night's sleep — the night *ending* on this row's date. A row dated 2026-03-14 carries the night of the 13th into the 14th.

| | |
|---|---|
| 1 | Bad — barely slept, or woke wrecked |
| 2 | Poor — broken or too short |
| 3 | Okay |
| 4 | Good |
| 5 | Excellent |

Asked at the morning check — see **The daily check** above.

### slp_h

Hours slept, same night as `slp_q`. Asked at the morning check alongside it. A decimal number, not a 1–5 rating: `7`, `7.5`, `8.25`. Estimate is fine; consistency of estimation matters more than precision.

---

## Flags — 1 / 0 / -

One row per day in the `## Flags` table of `daily/YYYY.md`. Values: `1` = happened, `0` = didn't happen, `-` = not answered.

### src — how the row was filled

Not a flag. Records the provenance of the row, which decides how blanks are read during analysis.

| value | meaning | blanks mean |
|---|---|---|
| `chk` | Full checklist pass — went down this list deliberately | `0` (asked and answered no) |
| `txt` | Filled from a free-text entry or voice note | `-` (never came up) |
| `mix` | Started as `txt`, later completed against the checklist | `-` unless the completing pass covered it |

This column is the difference between usable and useless flag data. Without it, "didn't mention lifting" and "didn't lift" are indistinguishable, and every flag correlation is biased by what happened to get mentioned.

### Practice and body

| code | question | why it's tracked |
|---|---|---|
| `med` | Did I meditate at all today? | Point it at whichever habit your library already calls most important and most at-risk |
| `yoga` | Yoga or stretching? | Tests whether stretching moves `hlth` and `calm` |
| `lift` | Weight lifting or strength work? | Tests whether exercise moves `ener` and `slp_q` |
| `walk` | Walk or meaningful time outdoors? | Tests whether time outside moves `mood` and `calm` |
| `sick` | Any illness symptoms — throat, congestion, fever, allergy flare? | Confounds nearly every other column; needs to be recorded to be controlled for |

### Sleep and rhythm

| code | question | why it's tracked |
|---|---|---|
| `bed_late` | Went to bed later than intended? | Tests what a late night costs the next day |

### Food

| code | question | why it's tracked |
|---|---|---|
| `diet` | Broke a standing diet rule or elimination you are testing? | Name the specific food or rule here when you start one |
| `caff` | Had caffeine, any source? | Cheap to record, plausibly moves `slp_q`, `calm`, and `dig` |
| `late_meal` | Ate within ~3h of bed? | The food flag most likely to move sleep quality |

### Work

| code | question | why it's tracked |
|---|---|---|
| `deep` | At least one uninterrupted block of real work? | Tests what a focused day does to `prod` and `ener` |
| `wrote` | Wrote something substantive? | Measures whether unscheduled work actually happens without a slot |
| `read` | Read a book or long-form? | Measures whether reading happens at all |
| `admin` | Did any bureaucratic or administrative task? | Shows whether admin gets done steadily or piles up |

### Social

| code | question | why it's tracked |
|---|---|---|
| `in_person` | Saw someone in person, beyond the household? | Tests whether contact rises and falls with `ener` |
| `close` | Meaningful time with a close relationship? | Measures actual investment, as opposed to felt closeness in `rel` |
| `conflict` | Friction, or a hard conversation? | Tests what friction does to `calm` and `rel` |

### Context

| code | question | why it's tracked |
|---|---|---|
| `away` | Away from home base, travelling, or staying elsewhere? | Confounds routine, food, and sleep columns simultaneously |
| `binge` | Extended passive consumption — hours of video, feeds, or games? | Tests what it does to `ener` and `prod` |

---

## Notes column

The last column of the `## Metrics` table. One short line giving the day its context, so an outlier is interpretable a year later without opening the daily log: `first day of the conference`, `isolated diet test`, `houseguests all week`.

Keep it under about 200 characters and free of `|` characters. Anything longer belongs in `daily_logs/YYYY-MM-DD.md`, which is where the full entry goes anyway.

---

## Retired columns

Kept in the tables with their history intact, no longer asked. Full reasoning sits with each definition above.

A column earns retirement when it stops being able to answer anything — most often because it is constant. If the answer has been `1` every day for two months, it has no variance and cannot predict anything, so it costs a question each night and returns nothing. Retire it, keep the column and its history in the tables, and stop filling it. If the underlying question still matters, add a *new* column with a formulation that varies rather than reviving the old one.

| code | retired | why |
|---|---|---|
| *(none yet)* | | |
