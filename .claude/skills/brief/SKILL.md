---
name: brief
description: Person briefing — quick prep before interacting with someone. Use when the user says "/brief [name]", "brief me on [person]", "prep me for [person]", or wants context before a meeting or conversation with a specific person.
model: opus
effort: low
---

# Brief

Quick-prep briefing on a person before an interaction. Concise, structured, actionable.

## Trigger

`/brief [person name]` — where `[person name]` is any identifier (first name, full name, nickname).

## Workflow

### 1. Find the person

Search for files matching the person name. Be fuzzy — "alex" matches alex.md, alex_smith.md, or alexandra.md if that's their file. If the napkin records two people with near-identical names, never fuzzy-match across them.

Search locations (in order):
1. `content/people/` — recursively (inner_circle, friends, professional, acquaintances)
2. `company-lib/contacts/` — recursively, for any business relationship file
3. `company-lib/ops/people/` — for their team page if they're a team member

Read all matched files.

### 2. Check active context

- Read `content/tasks/todo.md` — scan for any tasks mentioning this person (by name, handle, or reference)
- Read `now.md` — check for any current-week items involving this person

### 3. Produce the briefing

Output a structured briefing with these sections:

**Who they are** — role, relationship category, key context from their person file. One to three lines.

**Last contact** — date and what was discussed. Pull from `last_contact` frontmatter and the most recent interaction note in the person file.

**Open loops** — unresolved items, pending asks, things promised (by either side). Pull from the person file's open issues, next_action, and any relevant task items.

**Active tasks** — anything in `content/tasks/todo.md` involving them. List task titles and statuses.

**Relationship dynamics** — how the relationship works, what matters to them, communication style, sensitivities. Pull from the person file's relationship sections. Keep it useful, not encyclopedic.

**Suggested talking points** — synthesize from open loops, recent events, current focus areas in `now.md`, and anything time-sensitive. These should be things worth bringing up, not a generic conversation starter list.

### 4. Handle missing person

If no person file exists in `content/people/`:
- Say so clearly
- Check if they exist in `company-lib/contacts/` or `company-lib/ops/people/` and use that if available
- Offer to create a person file after the interaction: "Want me to set up a file for [name] after you talk? Just run `/debrief` when you're done."

## Rules

- This is a prep tool, not a dossier. Keep the briefing to one screen — scannable before walking into a room.
- Do not editorialize on the relationship. Present what the files say.
- If both a personal (`content/people/`) and business (`company-lib/`) file exist, merge context — lead with the personal relationship, supplement with business context.
- If the person file is thin, say so. Don't pad with filler.
