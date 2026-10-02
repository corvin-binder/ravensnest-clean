---
name: napkin
description: >
  Per-repo scratch layer for operational gotchas that have no better home yet:
  tool quirks, sandbox traps, environment hazards. Read when a ritual or skill
  names it; curated on every read by folding entries into their home or deleting them.
model: haiku
effort: low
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

## Curation, on every read

- Fold or delete any entry older than 60 days: it either belongs in a skill by now or it was not a recurring gotcha. Permanent properties of the environment (a filesystem quirk, an account-level setting) stay.
- Keep the file under about 30 lines, one line per entry, dated. An entry that needs a paragraph is a skill section, not a napkin line.
- Merge duplicates; sort each section most-important first.
- `/elevate` triages the whole file and records the table; `/weekly-review` folds whatever came up during the week.

## During work

Add a line when something surprising will recur. If it is a procedure, write it into the skill instead and skip the napkin.
