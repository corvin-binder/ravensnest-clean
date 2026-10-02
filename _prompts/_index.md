---
title: Prompts Index
created: 2026-04-01
last_updated: 2026-09-16
---

# Prompts

System prompts and analytical perspectives — how AI agents operate within the library. Operational rules live in `CLAUDE.md` and `.claude/skills/`.

---

## Core files

| File | Purpose |
|------|---------|
| `context_repo_structure.md` | Structural map of the library |
| `_harness_feedback.md` | Standing log where Claude flags repo-structure friction. Reviewed together via `/refactor`. |
| `persona_argus.md` | Optional. The assistant's personality, read only when an exchange turns into an actual conversation; file work runs without it (`CLAUDE.md` §Operating Identity). Ships as Argus, an octopus: rename, rewrite, or delete. |
| `persona_brutus.md` | Optional. The persona the Telegram chat bot speaks as (`.claude/tools/telegram_chat.py` reads it every turn); without it the bot answers with none. |

The weekly review ritual lives in the `/weekly-review` skill (`.claude/skills/weekly-review/SKILL.md`).

## Subfolders

| Folder | Purpose | Contents |
|--------|---------|----------|
| `perspectives/` | Analytical lenses skills may draw from | `perspective_ifs.md` (used by `/therapy`); `perspective_lesswrong.md` — a rationalist lens to draw on where a situation calls for it. |
| `activities/` | Active reference material not yet converted to a skill | Currently only `improve_speaking.md`. |

## Worth adding yourself

`model_eval_*.md` prompts: self-contained tests of a new model's psychological insight, voice-matching, and ability to find real problems in your load-bearing positions. They have to embed your own material, so none ship here. Build them like this: freeze a snapshot of the relevant material into a single pasteable file, and regenerate rather than patch it when the material drifts.
