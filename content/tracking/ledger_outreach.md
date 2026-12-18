---
title: Outreach ledger
purpose: "One row per outreach message the bots scheduled: when, which voice, what it was about, whether it was sent, when the user answered and how it ended. Written only by .claude/tools/outreach.py and the daily bot; read by the nightly curation so nothing is raised twice, and by the periodic review."
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
tags: [routines, harness]
---

# Outreach ledger

Written by `.claude/tools/outreach.py` and the daily bot, never by hand. `status`: `scheduled`, `sent HH:MM`, `skipped: why` (the user had already dealt with it), `muted`, `not sent` (the bot was down), `failed`. `answered`: the time of the user's first message after it, or `no reply`. `outcome`: `closed`, `open` or `dropped`, with a note and the log path, recorded by the run that handled the answer. Rows whose id starts with `M-` are days the user muted. The protocol is `_prompts/protocol_outreach.md`. Stays empty if you run no bots.

| id | date | at | voice | urgency | key | what | status | answered | outcome |
|---|---|---|---|---|---|---|---|---|---|
