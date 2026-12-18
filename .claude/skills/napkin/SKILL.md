---
name: napkin
description: Scratch layer for operational gotchas (tool quirks, environment traps) that have no better home yet.
---

# Napkin

`.claude/napkin.md` holds the gotchas that would otherwise be rediscovered by the next session and that do not yet belong to a skill, an index, or CLAUDE.md. It is a scratch layer, not a runbook and not a rulebook.

## Reading policy

Read it when `/morning`, `/startup`, or `/weekly-review` runs, and when a skill names it.

## What belongs

- A tool quirk or environment trap that will recur and has no skill to live in yet.
- A one-line, dated fact: `- [YYYY-MM-DD] What happens. What to do instead.`

## What does not belong

- Rules: those go to CLAUDE.md or the skill they govern.
- Procedures and runbook detail: those go to the skill or runbook (`/sync`, `/droplet`, `/transcribe`, `/self-modify`, the career playbook).
- Decisions for the user: those go to `content/_questions_library.md` under the harness section.
- Anything already stated elsewhere.

## Curation, at the desk

Curate when the napkin is read at the desk, in `/weekly-review` and in `/elevate`. A Telegram run that reads it for a gotcha leaves it alone: folding an entry means editing a skill, which is desk work.

- Fold or delete any entry older than 60 days: it either belongs in a skill by now or it was not a recurring gotcha. Permanent properties of the environment (a filesystem quirk, an account-level setting) stay.
- Keep the file under about 30 lines, one line per entry, dated. An entry that needs a paragraph is a skill section, not a napkin line.
- Merge duplicates; sort each section most-important first.
- `/elevate` triages the whole file and records the table; `/weekly-review` folds whatever came up during the week.

## During work

Add a line when something surprising will recur. If it is a procedure, write it into the skill instead and skip the napkin.
