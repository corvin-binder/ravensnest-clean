---
title: Mac screen time
purpose: "One row per day of app-in-focus time on the Mac, written by .claude/tools/screentime_mac.py from the Mac's usage database and read by the outreach curation and the weekly trace. Passive data: nobody fills it in, and a day without a row means the script did not run or could not read the database."
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
tags: [routines, harness]
---

# Mac screen time

Written by `.claude/tools/screentime_mac.py`, never by hand. `total` is the time some app was in focus with the screen on; `first` and `last` are the first and last moment of the day an app was in focus; `apps` are the day's largest, in minutes. The Mac only: the phone is not in here, and audio playing in the background is not counted. A row marked `partial` is today, still running. Optional: stays empty unless you install the screen-time launch agent on a Mac.

| date | total | first | last | apps |
|---|---|---|---|---|
