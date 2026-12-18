---
name: track
description: "Log a day into the tracking tables in content/tracking/, then ask about the most relevant gaps. Use for \"/track\", \"log my day\", a day dump."
---

# Track

Fills one day's row in `content/tracking/daily/YYYY.md` from whatever the user actually said, then routes the rest of the entry through the normal capture paths. Runs from Claude Code or any connected chat front-end (the Telegram bots, if set up), several times a day, on a full voice note or on four words.

This is a measurement instrument. Its value depends entirely on the numbers meaning what they say they mean — see **The rule that matters** below before writing anything.

---

## Input

Anything that reports on the day:

- A free-text dump or voice-note transcript ("slept badly, got a lot done, stomach was rough")
- A bare list of numbers against the checklist
- A single field ("dig was a 2 today")
- A deliberate pass down `content/tracking/tracking_schema.md`
- No argument at all — then present the checklist and stop; do not invent a row

Sleep is asked in the morning and the rest in the evening — `slp_q` and `slp_h` belong to `/morning` alone, and the evening checklist only echoes them. Partial rows are the normal case, not a failure.

---

## The rule that matters

**Never infer a rating.** Fill a metric cell only when the entry actually speaks to that dimension, mapped through the anchors in `content/tracking/tracking_schema.md`. Otherwise leave `-`.

"Mapping" means the entry contains a statement about that dimension and the anchors say which number it is. "Felt pretty good" → `mood: 4`. "Stomach was rough, bloated all evening" → `dig: 2`. That is mapping.

**Ranges and vague answers get a number.** When the user does speak to a dimension but gives a range or only a rough sense, fill it rather than leaving it blank or asking back: a range takes its midpoint ("2, 3" → `2.5`, "6 or 7 hours" → `6.5`), and a verbal-only answer is mapped from their wording to the nearest anchor ("calm was very bad, very reactive" → `calm: 1`, "digestion was fine" → `dig: 3`, "a bit late but not too much" → `bed_late: 0`). Decimals are valid in every numeric column. Note the original wording in `notes` when the call was close. This applies only to what the user said; it does not license filling a dimension the user didn't mention.

Reading `prod: 4` off a cheerful-sounding message, or filling `calm: 3` because nothing suggested otherwise, is inference. Do not do it. A blank costs one observation; a guessed number correlates with the tone of the prose and does it convincingly, which is worse than having no column at all.

The same rule holds for flags, with one documented exception: the `src` column. See step 4.

If the user reports something real that has no column, do not invent one. Put it in `notes`, route it to the right library file, and mention the schema gap in the summary.

---

## Steps

### 0. Log the raw text first

Run `/conversation-log` to preserve the entry verbatim in `daily_logs/YYYY-MM-DD.md`, per the repo's daily raw memory rule. When writing what the user said into any file, keep their wording and their hedges as `/incorporate` §Core principle sets out ("What the user said travels as they said it").

Skip if `/evening`, `/morning`, or `/ingest` already logged this same text earlier in the turn — check the day's log file for it rather than appending a duplicate.

### 1. Fix the date

Default to today. Honour "yesterday", "Friday", or an explicit date, and convert to ISO on capture.

One row per date, not per entry. A second `/track` on the same day merges into the same row.

Sleep belongs to the date the night *ended* on: a note on the 7th about last night fills the 7th's `slp_q` and `slp_h`.

### 2. Read the schema

Read `content/tracking/tracking_schema.md` every run. It is canonical: the columns, the anchors, and the flag questions all live there and all change over time. Never rate from memory of the anchors, and never write a column the schema does not define.

Read the tail of `content/tracking/daily/YYYY.md` too — you need the exact header and the existing row for the date, if any.

### 3. Extract the metrics

For each metric column, decide: does the entry say something about this dimension? If yes, map it to an anchor. If no, `-`.

Watch the distinctions the anchors draw, because entries blur them:

- `ener` is capacity, `enga` is investment, `prod` is what moved. A day can be low energy, high engagement, low output — that combination is exactly the signal worth having.
- `rel` is how the connections *felt*, not how much contact happened. Contact is carried by `in_person` and `close`.
- `hlth` excludes digestion; `dig` has its own column.
- `slp_h` is a decimal, not a rating.

`notes`: one short line of context for the day, under 200 characters, no `|`. What would make an outlier interpretable a year from now — `first day of a trip`, `new medication started`. The full entry is already in the daily log; do not restate it here.

### 4. Extract the flags and set `src`

For each flag, `1` if the entry says it happened, `0` if the entry says it didn't, `-` otherwise.

Then set `src`, which is what makes the blanks readable later:

- `chk` — the user went down the checklist deliberately. Every unmentioned flag is a real no. Write `0`, or leave `-` and let the exporter apply the rule; both read the same. Only use `chk` when the user actually worked through the list.
- `txt` — filled from free text. Unmentioned flags stay `-`. **Never write `0` for something merely absent from a dump.** "Didn't mention lifting" is not "didn't lift", and conflating them biases every flag correlation toward whatever happens to get mentioned.
- `mix` — a `txt` row later completed against the checklist. Use it when a second pass covered some but not all of the remaining flags.

### 5. Write the row

Both tables, always — a date in `## Metrics` must exist in `## Flags` and vice versa, even if one side is entirely `-`. The exporter reports misalignment as a problem.

- **Row exists for this date:** edit it in place. Fill blanks; leave existing values alone unless the new entry explicitly revises them ("actually digestion was worse than I said, more like a 1"). Never overwrite a filled cell with `-`.
- **No row yet:** insert it in ascending date order — normally that means appending at the bottom of each table, but a backfill goes in its correct position.
- **Cell count must match the header exactly.** Count before writing.
- **Year rollover:** create `daily/YYYY.md` from the previous year's file, keeping the frontmatter shape, the two headers, and the column order.

Then run the validator and fix anything it reports:

```
python3 .claude/tools/tracking_export.py --validate
```

A cell count that does not match the header makes the exporter hard-fail on parse, and a date in one table without its twin in the other is a validation error.

### 6. Route everything else

The tracking row is the numeric skeleton. The rest of the entry goes through the normal paths — an entry that mentions a finished task, a person, or a pattern should update those files too, not just the table.

- **Tasks** done or newly mentioned → `content/tasks/todo*.md`, then push to Google Tasks via MCP the same turn and update `content/tasks/.sync_state.json`. Project tasks follow the project lifecycle.
- **People** → update the person file and `last_contact`, then run `python3 .claude/tools/generate_people_views.py`.
- **Causal claims** ("X always makes Y worse") → `content/conditions/`, with confidence and `[observed: YYYY-MM-DD]`.
- **Observations** → `content/wisdom/observations/`.
- **State or focus shifts** → `now.md`.
- **Failure pattern instances** → `content/identity/blind_spots.md`, per `/pattern`.
- **Health and diet detail** — symptoms, test results, reactions → `content/identity/medical.md`. For any experiment being run (a food re-test, a caffeine cut), the flag records *that* it happened; `medical.md` records what it did.

Skip anything `/evening` already handled this turn — when both run, `/evening` owns the routing and `/track` owns the table.

**Escalation.** If the entry touches values, motivations, psychological patterns, self-claims, or stated-versus-revealed contradictions, auto-invoke `/incorporate` on it as `/evening` does. Don't pause to ask.

### 7. Report, then ask

Report what landed, compactly:

```
Tracked 2026-03-14 (src: txt)
  mood 4 · ener 3 · calm 3 · slp_q 3 · slp_h 7.5
  flags: walk, caff, in_person
  Also: 1 task done, one person file updated
```

Then, when the entry was **briefing-shaped** — a report on how the day went, rather than a single field or a correction — and it left gaps, ask for the most relevant ones. Two to four questions, in prose, the way you'd ask a person. Not the whole blank list, not a form, not a numbered interrogation.

The point is keeping the record complete, so ask where the answer is still in reach and actually worth something.

**Choosing what to ask.** Rank the blanks:

1. **What the entry nearly answered.** It circled a dimension without landing on a level — "work was a mess today" with no sense of what actually moved. Cheapest to answer, and the answer is still fresh.
2. **The outcome of something the user did report.** A walk outdoors → ask `mood`. A hard conversation → ask `rel`. A late night → ask `slp_q` and `slp_h`, but only at the morning check; in the evening those two are off the list. These pairs are the whole point of the table; a predictor logged without its outcome is a wasted row.
3. **What an open investigation needs.** Whatever the library is currently testing — an experiment, a suspected trigger, whether a habit moves the column it is supposed to. Check `now.md` open loops and `content/conditions/` for what is live right now.
4. **The starving columns.** A field blank for two weeks is worth more than one blank since yesterday — correlation power is capped by the thinnest column. Check coverage with `--report` when you're unsure which those are.

**When not to ask.** A single-field update, a correction, a terse message, or an entry that reads as busy or hurried. Anything the user declined earlier today — a skipped question is an answer, and re-raising it is nagging. Stop the moment they stop answering.

**Keep it open.** This is a conversation the user should be able to stay in, not a form to submit. Take what they give, merge it, and follow up where it's natural. If they answer two of four, take those and let the rest go. If they want to keep going — more fields, a day they skipped, the thing underneath a number — keep going for as long as they do.

Merge each answer as it arrives; run the validator once at the end of the exchange rather than after every turn. A later answer revising an earlier one wins.

**The conversation is not only data entry.** When the user elaborates — why productivity collapsed, what actually happened with someone, a pattern they notice while answering — that is substance, and it routes through step 6 like any other capture. Some of the best material in this library comes out of "why was that a 2", and it belongs in `content/conditions/` or `content/wisdom/observations/`, not compressed back into a cell.

---

## Notes

**Corrections.** "Yesterday was more like a 3" edits yesterday's row directly. The tables are a record, not a log — a wrong number should be fixed, not appended to.

**Backfilling.** Filling past days from `daily_logs/` is legitimate, and only for what the log literally states. Mark the row `src: txt` and say so in `notes`. Never reconstruct a mood rating from a log that did not report one.

**Recall decay bounds the asking.** Ask freely about today and yesterday. Further back than about two days, a rating is reconstruction rather than recall — inference wearing the user's voice, which is the failure mode this whole module is built to avoid, only harder to detect because they said it. For older days ask only about facts that survive: flags, sleep hours, whether something happened. Leave the ratings blank.

**Schema changes.** If a column is repeatedly blank because the question is wrong, or the user keeps reporting something with no column, say so — don't quietly adapt. Changes follow the procedure in `content/tracking/_index.md`: append at the end, never insert, never backfill, log it in the changelog.

**Analysis.** `--report` gives coverage and pairwise correlations. Read anything from under a couple of months as a hypothesis to watch: with ~40 columns there are several hundred pairs, and a handful clear p < 0.05 by chance every month. A correlation earns a `content/conditions/` entry when it survives time, has a mechanism, and matches something the library already suspected.
