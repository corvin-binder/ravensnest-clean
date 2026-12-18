---
title: Ambitions register
purpose: "One line for everything the user wants to do, learn, build, write or become that is not being worked on this week, each pointing at the notes that hold the detail and at the task, project or queue entry that will bring it back. Written by any session that hears a wish in passing and by `/weekly-review`; read nightly by `outreach.py` (entries not in motion join the bots' rotation), weekly by `/weekly-review` (which judges what is worth picking up now), and checked by `ambitions_register.py check`."
tags: [values, learning]
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Ambitions register

Everything in the library that points at the future, in one place: skills you want, things you want to write, projects parked for later, wishes said once into a voice note. The detail stays where it was written. This file is the way back to it.

A line here is not a task. An item becomes a task or a project when you decide to start; until then it waits here, and the bots (if you run them) and the weekly review bring it up a few at a time. Tasks you are working on this week (Today, Urgent, most of Active) are not repeated here.

**Format.** One line per item, under the heading it belongs to:

`- **Title** — what you want, in your words. [size · state · said YYYY-MM-DD] Notes: where the detail is. Live: what brings it back.`

Size is S (an hour or an errand), M (a day or two), L (weeks) or XL (an ongoing practice). State is `never started`, `parked on purpose`, `stalled` (begun, then nothing for a month or more) or `in motion`. `Live:` names the task, project or queue entry that carries it (`Backlog "…"`, `Active "…"`, `Writing "…"`, `Learning queue "…"`, `project <slug>`, `Q-###`), or `none` when only this register holds it.

**Keeping it true.** A wish said in passing gets a line the same turn. When an item starts, `Live:` gets the task or project and the state becomes `in motion`. When it is finished, or you say to drop it, the line goes. `python3 .claude/tools/ambitions_register.py check` names dead pointers and anything in the Backlog, the Writing list, the Learning queue, the planned projects or the article ideas that has no line here; `list --live none` prints what nothing else carries.

> _Empty to start. Add lines under the headings as wishes come up; rename or add headings to fit your life. Delete this note once entries exist._

## Skills and practices

## Health and body

## People and social life

## Writing

## Thinking and study

## Work, career and money

## Home, admin and purchases

## Community and shared projects

## The library and its tools
