---
title: Check-in ledger
purpose: "Whether each morning and evening check-in in the daily Telegram chat, and each weekly review in the steward's chat, was answered, late or incomplete, written only by the daily bot telegram_daily.py."
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
tags: [routines]
---

# Check-in ledger

Written by the daily bot (`.claude/tools/telegram_daily.py`), never by hand or by a model: whether each
morning and evening check-in, and each weekly review in the steward's chat (if the library keeps one), was answered. `answered HH:MM` = before the deadline, `late HH:MM` = after
it, `incomplete` = no answer by the deadline (morning 12:00, evening 01:00 the next day, weekly review midnight), `not sent` = the bot was down, `closed HH:MM` = the user closed it without answering (marked done from the desk).
The protocol is `_prompts/protocol_daily_checkin.md`. Stays empty if you run no bots.

| date | morning | evening | weekly |
|---|---|---|---|
