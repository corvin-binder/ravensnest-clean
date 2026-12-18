---
title: Synthesis Index
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Synthesis

The cross-domain integration layer. This is where the most value accumulates over time — patterns that span identity, conditions, people, projects, and wisdom become visible here.

Synthesis documents are persistent artifacts, not ephemeral review outputs. When a weekly review surfaces a pattern, that pattern gets documented here as a living record. Over months, these documents become richer and more connected than any single domain can be.

## How this domain works

Synthesis gets populated from three sources:
1. **Weekly reviews** — cross-domain patterns noticed during `/weekly-review` get documented here
2. **Debriefs and evening captures** — interactions or reflections that connect multiple domains
3. **Direct observation** — any time a cross-domain connection is noticed in conversation

Synthesis documents feed back into `content/conditions/` — when a cross-domain correlation becomes well-understood enough to be a causal claim, it graduates to the pattern map or feedback loops.

## Files

| File | What it contains | Character |
|------|-----------------|-----------|
| `developmental_arcs.md` | Long-running narratives about specific growth edges — trajectories that play out over months or quarters; also holds observed cross-domain correlations (work ↔ energy, social ↔ mood, exercise ↔ focus) until they're causal enough to graduate to `content/conditions/` | Living document with append-only arc entries |
| `queue_deep_integration.md` | High-leverage items the scheduled `/nightly-review` held back in the last two weeks for your answers and a top-model integration pass; older unanswered ones are in `queue_deep_integration_backlog.md` | Working queue: open items with `A:` slots, then one line under Integrated |
| `queue_interaction.md` | What the bots want to raise with you: today's scheduled items, the standing ones that leave only on your word, and an inbox any session adds to (`_prompts/protocol_outreach.md`) | Working queue: Today is rewritten every night by `outreach.py` |
| `notebook_observations.md` | What the nightly run notices about you from logs, chats and passive data, put to you as outreach questions; agent-authored until you answer | Working notebook: Open, then Answered |
| `threads/` | Optional cross-domain hubs for recurring patterns that otherwise require repeated reassembly across modules | Current articulation + couplings + append-only arc log + live edges |
| `weekly_threads/` | Dated weekly synthesis outputs from `/weekly-review` — what patterns emerged this week across domains | One file per week, append-only archive |

Agent-written analyses of the whole library (predictions, inferences, readings) also live here as `analysis_<topic>_<model>.md`, linked in a short list above this section with the model and date. They are unratified agent readings until you engage with them.

## Relationship to other domains

- **content/conditions/** — synthesis surfaces patterns; content/conditions/ refines them into causal models
- **content/identity/** — synthesis may reveal identity shifts that warrant updating identity files
- **content/wisdom/** — synthesis may produce observations or lessons worth capturing in content/wisdom/

Threads are additive navigation and synthesis objects. They do not replace or absorb `content/identity/`, `content/conditions/`, `content/people/`, `content/projects/`, `content/history/`, or `content/wisdom/`.
