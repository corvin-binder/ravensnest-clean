---
title: Tracking Index
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
tags: [routines, health]
---

# Tracking

Structured daily self-measurement. One row per day, fixed columns, machine-readable — the quantitative counterpart to `content/conditions/`, which holds causal patterns arrived at by noticing. This module exists so those patterns can be checked against a record instead of against memory.

Point it at questions your library already asks. Every column in `tracking_schema.md` should be there because some other file makes a claim that the column can test — *does the practice actually move equanimity, does that food actually move digestion, what predicts the turn into a low-energy stretch?* Columns without a question behind them get filled for a fortnight and then quietly abandoned.

> _Starter module. The schema ships with a default column set; keep what maps to a live question of yours, delete the rest, and start the year file empty. Delete this note once the schema is yours._

## Files

| File | What it holds |
|---|---|
| `tracking_schema.md` | Canonical field definitions — the 1–5 anchors, the yes/no questions, and why each is tracked. The list to read when answering |
| `daily/YYYY.md` | The data. Two tables per year — `## Metrics` and `## Flags` — both keyed on date, ascending |
| *_export/* | Generated CSVs. Gitignored, regenerable, never hand-edited |
| `ledger_checkins.md` | Whether each morning and evening check-in in the daily chat, and each weekly review, was answered, late, or logged incomplete. Written by the bots only; stays empty if you run no bots |
| `ledger_outreach.md` | One row per message the bots sent unasked: when, which voice, about what, whether the user answered and how it ended. Written by `outreach.py` and the bot only (`_prompts/protocol_outreach.md`) |
| `screentime_mac.md` | Optional, macOS only: one row per day of app-in-focus time on the Mac (total, first and last activity, largest apps). Written by `.claude/tools/screentime_mac.py` from the Mac's usage database, run by a launch agent; passive, never hand-edited, and not part of the daily tables |
| `browsing_mac.md` | Optional, macOS only: one row per day of the sites visited most on the Mac, by domain with visit counts (and minutes open where the browser records them). Same script; no URLs, titles or search terms |

## How data gets in

`/track` is the entry point. It accepts a free-text dump, a voice-note transcript, a bare list of numbers, or a deliberate pass down the checklist, and merges what it finds into that date's row. It runs from a desk session or, if you run the bots, from Telegram.

Merge is field-level and idempotent: running it three times a day fills three parts of the same row. The check is split by design — `slp_q` and `slp_h` are asked at the morning check only, the rest in the evening — so partial rows are the normal case rather than a failure.

A briefing that leaves gaps gets a conversational follow-up rather than a silent partial row — a few real questions, answerable in a sentence, that can turn into a longer exchange if there is something worth saying underneath the number.

If you run the daily Telegram chat (Cronos), it opens a short conversation each morning and evening (`_prompts/protocol_daily_checkin.md`), with a deadline, and fills the row from what you say rather than asking for numbers. `/morning` and `/evening` each hand their captured text to `/track` as a side effect, so the table fills without a separate ritual on days when those run.

## The rule that keeps this honest

**Ratings are never inferred.** A cell is filled only when the entry actually speaks to that dimension, mapped through the anchors in `tracking_schema.md`. Otherwise it stays `-`. When the entry does speak to it with a range or a rough sense, it gets the midpoint or the anchor the wording maps to, not a blank.

This matters more than coverage. A column of half-guessed numbers correlates with the guesser's mood while writing, not with the thing it names — and it correlates *convincingly*, which is worse than not having it. Blank cells are cheap; the analysis drops them pairwise and reports the `n` it used.

The way to close a blank is to **ask while the answer is still in reach**, not to fill it in later from context. When an entry reports on the day but leaves gaps, `/track` comes back with the two to four that matter most and stays in the conversation for as long as the user does — the ranking is in step 7 of the skill. Past about two days the asking stops for ratings and continues only for facts, because recall has become reconstruction by then.

The `src` column on the flags table encodes the same distinction for yes/no data: a blank in a `chk` row was asked and answered no, a blank in a `txt` row simply never came up. Without it, "didn't mention lifting" and "didn't lift" are the same cell.

## Analysis

```
python3 .claude/tools/tracking_export.py            # write CSVs to content/tracking/_export/
python3 .claude/tools/tracking_export.py --validate # range, duplicate, and alignment checks
python3 .claude/tools/tracking_export.py --report   # coverage + pairwise correlations
```

The exporter is pure standard library — no install step, no virtualenv. `--report` gives a first look; anything serious should run against `_export/daily.csv` in pandas or R.

Read correlations from a few dozen days as *hypotheses to watch*, not findings. With ~25 metric and flag columns, a handful of pairs clear p < 0.05 by chance alone in any given month. A correlation is worth acting on when it survives a couple of months, has a mechanism, and points the direction an existing entry in `content/conditions/` already predicted.

## Changing the schema

Columns will need to change — that is expected, not a failure. The history stays interpretable as long as changes are recorded rather than silently applied.

**Adding a column:** append it at the end of its table's column set (never insert in the middle), add the definition and anchors to `tracking_schema.md`, leave every existing row `-` for it, and log the change below. Do not backfill from memory. Once real history exists, never reorder columns — the exporter's cross-file prefix check rejects it.

A non-rating quantity column (hours, counts, litres) also needs its valid range in `QUANTITY_COLUMNS` in `.claude/tools/tracking_export.py`, so it validates against its own bounds and shows up in `--report` coverage. A 1–5 column where a higher number means worse (pain, for instance) is reversed polarity: flag it in `tracking_schema.md` and in the year file's header note, and read any correlation against it with the sign flipped.

**Retiring a column:** stop filling it, keep the column and its history in place, and mark the definition in `tracking_schema.md` as retired with the date. Deleting it destroys the history it already carries.

**Changing anchors on an existing column:** this breaks comparability across the change date, so prefer a new column. If an anchor really must change, log it below — the analysis needs to know not to pool across the boundary.

## Changelog

| Date | Change |
|---|---|
| YYYY-MM-DD | Module created from the starter schema |
