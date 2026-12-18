---
name: refactor
disable-model-invocation: true
description: Collaborative review of `_prompts/_harness_feedback.md` that rewrites the repo's prompts, structure and skills.
model: fable
effort: high
---

A dedicated session for reviewing and reshaping the library's own harness — CLAUDE.md, SKILL.md files, context_repo_structure.md, napkin.md, and the prompts under `_prompts/`. This is the companion to the standing invitation in `_prompts/_harness_feedback.md`: observations get logged during routine work, and get acted on here.

## How to run

1. **Read the backlog.** Open `_prompts/_harness_feedback.md`. Every entry under `## Log` is fair game.
2. **Read the foundation.** Refresh on `CLAUDE.md`, `_prompts/context_repo_structure.md`, and any SKILL.md files mentioned in the log entries.
3. **Bring your own observations too.** Things you've been sitting on that never made it into the log. This is the moment for them.
4. **Discuss with the user, one entry or theme at a time.** For each: what's the actual problem, what's a fix that feels right, what are the trade-offs. Don't batch a single sweeping rewrite unless that's genuinely the shape.
5. **Edit directly** when a change is agreed. Real edits to real files. No drafts-for-approval unless a change feels risky enough to want a second look.
6. **Clear processed entries.** Once an observation has been acted on (or consciously set aside), remove it from the log with a one-line note of what happened. The log is a live queue, not an archive.

## Design principles to refer back to

The newest dated folder in `content/system_design/` is the standing frame; `/elevate` writes a fresh one when a new model lands, as a delta from the one before, so the earlier frames still apply where the newest does not overrule them. Where frames exist for more than one harness, use the one matching the harness under review; a repo review filed under the newest frame carries the numbers to compare against.

File layout:

- `01_model_character_<date>.md` — who the model is
- `02_prompting_delta_<date>.md` — how to write for it, what to remove
- `03_failure_modes_<date>.md` — what goes wrong and how to spot it
- `04_operational_settings_<date>.md` — tactical layer (effort, cost, classifiers)
- `05_<harness>_<date>.md` — notes for a second harness (Codex), where a frame has them

The earlier `content/system_design/2026-04-23/03_structure_principles_2026-04-23.md` remains useful historical context for organization.

Pull quotes from these when helpful, but don't let them ossify — if a principle and your read of the current repo disagree, trust the read. The principles are a starting frame, not a constitution.

## What to push back on

This is explicitly a session where your judgment is wanted. If an entry in the log is wrong on reflection, say so. If the "fix" you proposed in passing no longer seems right, say so. If there's a deeper issue under the surface one, name it. If a whole file should go, name it.

The user has the final call. Your job is to make the call well-informed.

## Cadence

No mandatory cadence. Run when the log has accumulated enough to be worth a session, or when something bigger has surfaced that needs a dedicated conversation. If nothing has been logged since the last refactor, a short check-in is fine — ask what's been bothering you about the harness that hasn't made it into the log yet.
