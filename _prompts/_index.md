---
title: Prompts Index
created: 2026-04-01
last_updated: YYYY-MM-DD
---

# Prompts

The context map, the personas, the bot protocols and analytical perspectives: the reference layer agents read on top of `CLAUDE.md` and the skills. Every persona here is optional; without one, the agent that would read it works in the plain voice.

---

## Core files

| File | Purpose |
|------|---------|
| `context_repo_structure.md` | Structural map of the library |
| `_harness_feedback.md` | Queue where agents log friction with the repo's own structure and prompts. Worked through together via `/refactor`. |
| `persona_argus.md` | Optional. Argus, the octopus: the main agent's persona, read only when an exchange turns into an actual conversation; file work runs without it (`CLAUDE.md` §Operating Identity). Rename, rewrite, or delete it. |
| `persona_brutus.md` | Optional. Brutus, the sphinx: the steward's voice, if the library keeps a steward (`_steward/` exists); `.claude/tools/steward.py` builds every Brutus session's prompt from it, and the optional Telegram chat bot speaks in it too. |
| `persona_cronos.md` | Optional. Cronos: the voice of the optional Telegram daily bot, in its chat and in the morning and evening check-ins. |
| `protocol_daily_checkin.md` | What the daily bot asks in each check-in and how it writes the answers back. Used only when the bots run. |
| `protocol_outreach.md` | How the bots start conversations through the day: the nightly curation of the interaction queue, writing a message, what to do when the user answers, mute and dials. Used only when the bots run. |

## Subfolders

| Folder | Purpose | Contents |
|--------|---------|----------|
| `perspectives/` | Analytical lenses skills may draw from | `perspective_ifs.md` (read by `/therapy` for IFS-specific work); `perspective_lesswrong.md`, a compiled catalogue of rationalist reasoning techniques that no skill loads |
| `activities/` | Reference material for a project, not yet a skill | `improve_speaking.md`, a research playbook for getting better at public speaking |

## Worth adding yourself

`evaluation/model_eval_*.md` prompts: self-contained tests for comparing models on psychological insight, matching your writing voice, and finding real problems in your load-bearing positions, each pasted whole into a fresh chat. They have to embed your own material, so none ship here. Build them by freezing a snapshot of the relevant material into a single pasteable file, keep saved runs in `evaluation/results/`, and regenerate rather than patch when the material drifts.
