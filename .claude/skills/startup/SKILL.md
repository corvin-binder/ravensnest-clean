---
name: startup
description: Quick mechanical sync — pull Google Tasks, check recurring tasks, glance at today's calendar, curate napkin.
---

# Startup

Quick mechanical sync for when you need current task state without the full morning ritual. Run it when the user asks for a task sync. For a full briefing with priorities and context, use `/morning` instead.

## Sequence

1. **Napkin** — curate `.claude/napkin.md` per the `/napkin` skill's curation rules.
2. **Sync** — run `/sync`, including its local maintenance section. When MCP is unavailable, skip only cloud operations: still process local completions, recurring tasks, and backlog triggers, and report any pending cloud changes.
3. **Calendar glance** — `/calendar` *read* for the rest of today, read-only. No planning here; that is `/morning`'s job. If the tools are unavailable, say so in the status line.
4. **Review nudge** — read `now.md` frontmatter; if `last_reviewed` is more than 7 days ago (or empty), mention it: "It's been [N] days since your last review — want me to run `/weekly-review`?"

Then give a one-line status report (sync result, recurring tasks created, next fixed calendar event, review nudge if triggered) and proceed with whatever the user asked.
