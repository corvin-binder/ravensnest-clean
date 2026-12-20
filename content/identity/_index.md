---
title: Identity Index
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Identity

Self-model for the user, the foundation for any interaction that draws on personal context. Read the files a session needs before it does; the last column says when each one is relevant.

| File | What it contains | When to read |
|------|-----------------|--------------|
| `profile_identity.md` | Factual snapshot — age, location, background, skills, current role | Any new context; quick orientation |
| `observations.md` | Layer 1 catch-all — uninterpreted observations about the user that don't fit `profile_identity.md` (snapshot fields) or `content/history/` (biographical events). Provenance-tagged. | When `/incorporate` Layer 1 surfaces facts about the person that aren't biographical or snapshot |
| `stated_values.md` | What the user explicitly says they value — verbatim or close paraphrase, with provenance | Layer 1 of values work; before any values reconciliation |
| `revealed_values.md` | What observed behavior suggests the user values — operating priorities inferred from action | Layer 1 of values work; before psychology.md / blind_spots.md updates |
| `psychology.md` | Deep model — MBTI, Enneagram, patterns, emotional landscape, engagement style, what each interaction mode should know | Companion, therapist, mentor interactions; any deep conversation |
| `blind_spots.md` | Active failure modes with compensatory strategies | Critic mode; any time patterns might be interfering; coaching contexts |
| `values_and_goals.md` | Reconciled synthesis of stated + revealed values; decision-making preferences; active and aspirational goals | Planning, decision support, life advice |
| `habits.md` | Current habit state — active, fragile, aspirational | Health/routine discussions, habit development, check-ins |
| `expertise.md` | Domain knowledge levels — how to calibrate depth | Any explanation or teaching; avoid over/under-explaining |
| `medical.md` | Diet, allergies, medical history | Health recommendations, food, physical planning |
| `medical_photos/` | Photos of injuries, findings and medical documents, `YYYY-MM-DD_<what>.jpg`, each referenced from `medical.md` | With `medical.md`, when a past state needs comparing |
| `facts_daily_life.md` | Standing facts about your regular days with the date you last said each and a re-check interval, and the open questions about your life | Before assuming a habit still holds; when you restate one; the bots' nightly curation |
| `plan_morning_routine.md` | The morning routine as instructions — timeline, sessions, cut versions, progression rules, and the reasoning behind them | Morning routine questions, training changes, `/morning` when the routine comes up |
| `integrations/` | How this library connects to `company-lib/` and `writing-lib/`, if you keep them | Before any cross-system update |
| `_evolution.md` | Append-only log of significant shifts in self-understanding — preserves the developmental arc that living documents lose when rewritten | When updating identity files with meaningful changes; during reviews |

## Layer mapping

This folder contains Layer 1 (facts) and Layer 2 (interpretation) per the three-layer model documented in `_prompts/context_repo_structure.md`:

- **Layer 1 (facts):** `profile_identity.md`, `observations.md`, `medical.md`, `stated_values.md`, `revealed_values.md`
- **Layer 2 (interpretation):** `psychology.md`, `blind_spots.md`, `values_and_goals.md` (reconciliation), `habits.md` (state assessment), `expertise.md` (calibration); `plan_morning_routine.md` is practical reference, outside the layers
- **Layer 3 (wisdom):** lives in `content/wisdom/`, not here
