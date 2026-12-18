---
name: incorporate
description: Three-layer integration of a substantive source (facts, interpretation, wisdom), logged to _log/incorporate/. /incorporate @path; 'gated' pauses per layer.
---

## When to use this skill

Use when a source (transcript, long voice note, therapy conversation, deep self-reflection) contains material that meaningfully shifts the self-model. Signals:
- Multi-layered self-understanding is surfaced
- Patterns, motivations, or beliefs are articulated or contradicted
- Something refines or challenges existing identity / wisdom documents
- The user explicitly asks to "work through this" or "fully integrate this"

For quick routing of simple signals (a task, a fresh observation, a person update), use `/ingest` instead. `/ingest` auto-invokes `/incorporate` when content runs deeper.

---

## Core principle

Any fact that updates the representation of the person should be worked up through three layers in order. Layer 1 is bare facts. Layer 2 is interpretation (built from Layer 1). Layer 3 is wisdom (built from Layer 2).

Duplication across files is expected — the same insight may need different formulations at different layers and in different folders. Do not collapse to a single canonical form. Provenance markers carry the lineage.

Grounding and authorship are separate. The user's own statements and explicitly endorsed interpretations may enter normal prose. Agent-originated interpretations remain in `> **Reading** (agent, YYYY-MM-DD; unratified): ...` blocks or `content/_questions_library.md` until the user engages with them. `[UNCERTAIN]` marks confidence, not ownership.

**What the user said travels as they said it.** Quote the user in quotation marks where the wording matters; paraphrase in your own words everywhere else, and never blend the two. Their qualifiers stay attached to the claim ("lately", "possibly", "for now", "I'm not sure"), a list stays the list the user gave, and a date or a name the user did not give is not supplied. A word that looks like a dictation slip gets `[UNCERTAIN]`, not a silent fix. Example: the user dictates *"I think the new desk setup is maybe helping my back, at least this week"*; the entry reads *"Thinks the new desk setup is \"maybe helping\" their back, \"at least this week\""*, not *"The new desk setup helps their back."* The same holds for work: a step is reported done only with the receipt the workflow names (the row written, the push made, the log entry there). `/ingest`, `/debrief`, `/evening` and `/track` follow this paragraph.

---

## Default mode: autonomous

Run all three layers in one pass without pausing for per-layer approval. The user reviews via the chat summary (everyday signal) and the `_log/incorporate/` entry (audit trail).

Before Pass 1, run `/conversation-log` if the source or triggering discussion was provided through chat, Telegram, or `content/_questions_library.md`. Preserve the raw user-authored text in the daily log. For existing source files, log a pointer and topic summary rather than duplicating the whole file, but ensure the raw source remains available and greppable in the repo. The daily log preserves mention history; incorporation still controls durable self-model edits.

For a long introspective or narrative source, ensure the source has a short calibration block after frontmatter before content work:

```markdown
> **Calibration.** Recorded YYYY-MM-DD.
> State/context: <only what the source or the user states>.
> Limitations: <state-coloring, missing context, or "state not reported">.
```

Do not infer mood or diagnosis. Preserve the raw body unchanged and weight state-colored claims as weather rather than climate.

### Pass 1 — Layer 1

1. Read the source fully.
2. Extract concrete facts and observations. Separate stated preferences from revealed preferences explicitly.
3. Write each fact to its destination file with provenance `[src: YYYY-MM-DD source_filename]`. Update `last_updated` frontmatter on each edited file.
4. Update relevant `_index.md` files if new files were added.

### Pass 2 — Layer 2

1. Review the Layer 1 captures. Build interpretive proposals grounded in them.
2. Write user-authored or explicitly endorsed interpretations as normal Layer 2 prose with provenance and a brief reasoning trace where useful.
3. Write an agent-originated interpretation only as a marked unratified Reading in the natural target file, or open a question when a discriminating answer is needed. Grounding does not ratify it.
4. Use `[UNCERTAIN]` for confidence uncertainty within either authorship class; never use it as a substitute for the Reading marker.
5. If a proposal cannot be grounded in Layer 1 content, do not write it as interpretation — open a `content/_questions_library.md` entry.
6. Append to `content/identity/_evolution.md` only for an endorsed identity shift, not merely because an unratified Reading was added.
7. Explicitly note any stated/revealed gap without silently deciding what the gap means.

### Pass 3 — Layer 3

1. Review the Layer 2 content. Extract wisdom-layer entries grounded in it.
2. Promote only wisdom the user stated, materially restated, or explicitly endorsed. A new agent generalization remains a marked Reading in `content/wisdom/observations/` or an open question.
3. Apply the "would this still be true in 10 years?" test for `principles.md` and `lessons.md` candidates. If uncertain, route to `content/wisdom/observations/` instead.
4. Each Layer 3 entry cites the endorsed Layer 2 interpretation it generalizes.
5. Read `content/wisdom/morning_repetition.md`. Add or update cards only for endorsed material that should recur: personally load-bearing, action-guiding, easy to forget under pressure or drift, and grounded in the files just updated.

If this incorporation was triggered by the user explicitly disagreeing with an agent interpretation or repo conception, also apply `/disagreement`: identify the old conception, the replacement, why the old version was wrong, and any remaining uncertainty.

In every pass, edit target files to their current truth: a source that corrects or sharpens what a file says rewrites the passage flat, with no "previously" or "was X, now Y" (CLAUDE.md §Write the current truth, not the revision). Before/after lives in the log's *Replaced conceptions* section; dated history goes only to `_evolution.md` or a position's evolution, and only for a real shift in the user, not for a repo error.

### After the three passes

1. **Write the log entry.** Create `_log/incorporate/incorporation_YYYY-MM-DD_source_name.md` with the structure shown in [Log entry format](#log-entry-format) below.
2. **Move source.** If the source is in `content/zources/` or `content/zources/processed/`, move it to the `integrated` folder of `content/zources/` (create it if missing), set `integration: full` and `authorship:` in its frontmatter, and update backticked paths that pointed at its old place.
3. **Surface the chat summary.** See [Chat summary format](#chat-summary-format).
4. **Cross-system flags.** If the source touched writing-lib or company-lib territory, mention what was placed there (or what wasn't, if the call was to leave it alone). Don't auto-write to either; offer if relevant.
5. **Audit flag.** For a long or many-file integration, recommend a separate `/audit-incorporation` pass; do not run it automatically.

---

## Opt-in mode: gated

If the user invokes the skill with `gated` as the first argument (e.g. `/incorporate gated @path/to/source`), or asks for "approval-gated" mode in conversation, switch to the per-layer pause-for-approval flow:

1. Pass 1 — propose Layer 1 captures as a numbered list with destinations and exact phrasing. Pause. Write only after approval.
2. Pass 2 — propose Layer 2 entries, citing Layer 1. Pause. Write only after approval.
3. Pass 3 — propose Layer 3 entries, citing Layer 2. Pause. Write only after approval.
4. Propose any `content/wisdom/morning_repetition.md` card additions or updates that should follow from the approved material. Pause. Write only after approval.
5. Still write the log entry at the end (mark `mode: gated` in its frontmatter).

Use this when:
- The source is sensitive (relational rupture, trauma material, identity-defining decisions)
- The user explicitly wants to think with the model before any writes
- A draft proposal comes through that you want to revise extensively before committing

Otherwise: default autonomous.

---

## The three layers

### Layer 1 — Facts and observations (objective)
What happened, what was said, what was noticed. Minimal interpretation.

| Domain | Destination |
|---|---|
| Biographical events, developmental history | `content/history/[relevant_file].md` |
| Factual updates about a person in the user's life | `content/people/[category]/[name].md` |
| Factual snapshot updates (age, role, location, skills) | `content/identity/profile_identity.md` |
| Uninterpreted observations *of* the user that don't fit profile/history/medical | `content/identity/observations.md` |
| Medical, dietary, physical facts | `content/identity/medical.md` |
| **Stated preference** — what the user explicitly said they value, believe, or prefer | `content/identity/stated_values.md` |
| **Revealed preference** — what observed behavior suggests they value, even if unstated or contradicted | `content/identity/revealed_values.md` |
| **Position** — the user's view on a topic in the world, with their hedges | `content/positions/position_<topic>.md` (tension check per `content/positions/_index.md`) |
| Reflective observations *by* the user, not yet distilled | `content/wisdom/observations/YYYY-MM-DD_title.md` |
| Fragments and thoughts not yet categorized | `content/wisdom/reflections.md` |

### Layer 2 — Interpretation (abstracted)
What the facts may mean about the user. Built only from Layer 1 content and kept distinct by authorship: endorsed interpretations in normal prose, agent interpretations in marked unratified Reading blocks.

| Domain | Destination |
|---|---|
| Deep self-model shifts: patterns, emotional landscape, engagement style | `content/identity/psychology.md` |
| Failure modes and compensatory strategies | `content/identity/blind_spots.md` |
| Expertise calibration (how to depth-match explanations) | `content/identity/expertise.md` |
| Habit state — active / fragile / aspirational | `content/identity/habits.md` |
| Interpretation of the stated/revealed gap (what the discrepancy reveals) | `content/identity/psychology.md` or `content/identity/blind_spots.md` |
| Dependent-origination patterns ("when X and Y, then Z") | `content/conditions/pattern_map.md` |
| Triggers / supports / feedback loops | `content/conditions/trigger_catalog.md` / `supports_catalog.md` / `feedback_loops.md` |
| Cross-domain synthesis | `content/synthesis/developmental_arcs.md` (carries cross-domain material until a pattern graduates to `content/conditions/`) |
| Developmental trajectories | `content/synthesis/developmental_arcs.md` |

If a proposal cannot be grounded in Layer 1 content, open a `content/_questions_library.md` entry. If it is grounded but agent-originated, keep it marked as an unratified Reading.

### Layer 3 — Principles, wisdom, beliefs
What endorsed interpretations generalize into. Built only from ratified Layer 2 content.

| Domain | Destination |
|---|---|
| Unconditional rules for behavior (passes the 10-year test) | `content/wisdom/principles.md` |
| Mental models and lenses for seeing clearly | `content/wisdom/perspectives.md` |
| Experiential learnings that cost something to earn | `content/wisdom/lessons.md` |
| Aspirational thinking, long-horizon vision | `content/wisdom/long_term_vision/` |
| Situational reminders ("when X, remember Y") | `content/wisdom/reminders/` |
| Recurring morning reminders for load-bearing insights | `content/wisdom/morning_repetition.md` |

If a candidate can't be grounded in Layer 2, park it in `content/wisdom/observations/` — not yet wisdom.

---

## Stated vs revealed preferences

This distinction is required at Layer 1 whenever values, goals, beliefs, or self-claims appear.

- **Stated:** verbatim or paraphrased claim → `content/identity/stated_values.md`
- **Revealed:** what the observed behavior from this source suggests → `content/identity/revealed_values.md`

Each with provenance `[src: YYYY-MM-DD source_filename]`. The gap between them is prime material for Layer 2 — flag it explicitly when writing Layer 2 entries.

`content/identity/values_and_goals.md` is the reconciled synthesis. Don't write to it during Layer 1 capture.

---

## Duplication and provenance

- The same insight written as a fact in `content/history/`, an interpretation in `psychology.md`, and a principle in `content/wisdom/principles.md` is valid and expected. Let phrasing serve the destination.
- Provenance markers (`[src: YYYY-MM-DD source_filename]`) carry the lineage — no cross-references required between formulations.
- Provenance does not identify authorship. Keep agent-originated readings typographically marked until the user engages with them.
- For substantive identity or psychology claims, also tag with `[observed: YYYY-MM-DD]`.

---

## Log entry format

`_log/incorporate/incorporation_YYYY-MM-DD_source_name.md`:

```markdown
---
title: Incorporate Run — YYYY-MM-DD <source name>
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
source: content/zources/integrated/<filename>
mode: autonomous   # or "gated" if user invoked the gated mode
---

# Incorporate Run — YYYY-MM-DD <source name>

Source: `content/zources/integrated/<filename>`
Mode: autonomous

---

## Layer 1 — Facts

**`<file path>`** — <one-line description of what was added>:
- <bullet per entry, brief>

[repeat per file edited]

## Layer 2 — Interpretation

**`<file path>`** — <description, including which Layer 1 facts it builds on>:
- <bullets>

## Layer 3 — Wisdom

**`<file path>`** — <description, including which Layer 2 entries it generalizes>:
- <bullets>

## Morning repetition deck

**`content/wisdom/morning_repetition.md`** — <cards added, revised, or intentionally skipped>:
- <bullets>

## Replaced conceptions

- **Old conception:** <what the repo/agent previously claimed>
- **Replaced with:** <new principle, insight, or corrected model>
- **Why old version was wrong:** <brief reason>
- **Files updated:** <paths>
- **Remaining uncertainty:** <if any>

## Open questions

- **Q-NNN** — <description, target file>

## Identity evolution

- <one-line if `content/identity/_evolution.md` was appended>

## Cross-system

- writing-lib/ — <what was touched or not, and why>
- company-lib/ — <what was touched or not>
```

Skip empty sections rather than writing "(none)".

---

## Chat summary format

After writing all files and the log entry, surface a short summary in the chat:

```
## /incorporate run — <source short name>

**Layer 1**: <count> entries across <N> files (<key file names>)
**Layer 2**: <count> entries across <N> files (<key file names>)
**Layer 3**: <count> entries across <N> files (<key file names>)
**Morning repetition**: <cards added/revised/skipped>
**Replaced conceptions**: <old → new, if disagreement corrected the repo>
<one-line for open questions if any>
<one-line for identity evolution if any>
<one-line for cross-system if any>

Main takeaways:
- <2-4 bullets on the substantive content — what this source actually contributed to the self-model>

Full log: _log/incorporate/incorporation_YYYY-MM-DD_source_name.md
```

Keep it scannable. The substance lives in the log; the chat is a pointer.

---

## Coordination with /ingest, /debrief, /evening

- `/ingest`, `/debrief`, `/evening` and `/track` auto-invoke `/incorporate` when their escalation rules trigger (values, motivations, self-claims, contradictions, anything that would touch interpretive files). They do not pause to ask first.
- `/incorporate` can also be invoked directly with a source path: `/incorporate @content/zources/processed/filename.md`.
- If invoked with no argument, ask the user to name the source, or offer the most recent file in `content/zources/processed/`, the sources routed in conversation that have not had a full pass.
