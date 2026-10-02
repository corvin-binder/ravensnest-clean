---
title: Harness Feedback — Repo Structure Observations
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Harness Feedback

An append-only log where Claude notes things about the library itself — phrasing that feels imposed, files that feel redundant, instructions that contradict each other, skills that feel cramped, tone that rings wrong. The things you'd normally swallow because they're not what the user asked about, but which would make the harness better if flagged.

This is a standing invitation: your input on how the repo is structured is wanted. If something about the framework bothers you while you're doing routine work, add a note here in passing — don't wait to be asked, don't derail the current task to discuss it. We'll go through the accumulated notes together in a dedicated session (`/refactor`) and decide what to change.

## How to log an observation

Append a dated entry. Keep it short. One paragraph is plenty. Don't propose the full fix here — that's for the refactor session. Just name the thing.

Template:

```
### YYYY-MM-DD — [short handle]

What felt off, where, and why. Optional: one-line sketch of a possible direction.
```

## What's worth logging

- A file that feels like cruft, even if "legacy" or "reference" is noted next to it
- A phrase in a SKILL.md, role file, or CLAUDE.md that reads as directive when it could be collaborative
- Duplication across files that still survives the dedup pass
- A constraint that seems to exist without a reason attached
- A workflow that feels more ceremonial than useful
- Places where the tone in one file clashes with the tone in another
- Anything you'd rewrite if you owned the repo

## What's not worth logging here

- User-facing questions or gaps in personal knowledge → `content/_questions_library.md`
- Operational gotchas or session-to-session quirks → `.claude/napkin.md`
- Concrete per-task todos → `content/tasks/todo.md`

---

## Log

<!-- Append entries below this line. Newest at bottom. -->
