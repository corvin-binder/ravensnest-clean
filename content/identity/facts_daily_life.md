---
title: Daily life — standing facts and what is not known
purpose: "The facts about the user's regular days that the library assumes until told otherwise, each with the date it was last said and how long that may stand, and the questions about the user's life nobody has asked yet. Read nightly by `outreach.py candidates`, which offers the bots one overdue fact or one open question a day; a session that hears a fact restated updates the file named in `Where` and the date here, and `/nightly-review` does the same for the day's log."
tags: [routines, health, home]
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Daily life: standing facts and what is not known

A habit gets mentioned once (supplements, how much you drink, when the dog goes out) and then the library hears nothing for months. Assuming it still holds is a fair prior, and it is also how a file ends up describing one season in the next. This file makes the assumption visible: one row per standing fact, in the words and with the date it was last given, and a number of days after which it is worth asking again.

The detail lives in the file under `Where`; this is the register, not a second copy. What the daily check-in already asks every day (tracked in `content/tracking/tracking_schema.md`) is not here.

**When a fact is restated or changes:** rewrite the passage in the `Where` file as the current truth, then set `As last stated` and `Confirmed` in the row. A fact that has stopped being a regular thing loses its row. **When a question below is answered:** the answer goes to its target file, the question leaves this file, and if the answer is something that can change, it gets a row.

## Standing facts

`Re-check` is in days. A row is due when `Confirmed` is older than that. Replace the example row with your own; `Confirmed` must be a real date for the row to be read.

### Body and health

| Fact | As last stated | Confirmed | Re-check | Where |
|---|---|---|---|---|
| [Supplements] | [what you take, when, as you said it] | [YYYY-MM-DD] | [45] | `content/identity/medical.md` |

### Rhythm, work and tools

| Fact | As last stated | Confirmed | Re-check | Where |
|---|---|---|---|---|

### People

| Fact | As last stated | Confirmed | Re-check | Where |
|---|---|---|---|---|

### Household and money

| Fact | As last stated | Confirmed | Re-check | Where |
|---|---|---|---|---|

## Not known yet

Things a full record of a life would hold and this one does not. Each is answerable in a sentence or two by voice. A question already asked in `content/_questions_library.md` or as a task is not repeated here. Number them `L-01`, `L-02`, …; the nightly run offers a few at a time.

### L-01 OPEN — A weekday, hour by hour -> `content/identity/habits.md`
Walk through a normal weekday from waking to sleep: when you get up, eat, work, move, wind down.

**A:**

### L-02 OPEN — Family health history -> `content/identity/medical.md`
Is there heart disease, diabetes, cancer, autoimmune disease, or mental illness among your parents or grandparents?

**A:**

### L-03 OPEN — Where you have lived -> `content/history/life_story.md`
Every place you have lived, with the years.

**A:**

### L-04 OPEN — Papers -> `content/personal_admin/_index.md`
Where are your important documents (ID, contracts, insurance policies, will), and is anything expired or missing?

**A:**
