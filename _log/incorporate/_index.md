---
title: Incorporate Log Index
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Incorporate Log

One file per `/incorporate` run. Each file records what was written across Layer 1, 2, and 3, plus any open questions, evolution entries, or cross-system flags surfaced.

`/incorporate` runs autonomously by default — it does not pause for per-layer approval. The log here is the review surface: skim when you want, ignore when you don't. The chat summary is the everyday signal; this folder is the audit trail.

## File naming

`YYYY-MM-DD_source_name.md` — one file per source processed.

## When to read

- Reviewing what changed in a recent ingestion
- Auditing whether a layer's writes still represent what you would have written yourself
- Tracing where a specific claim in `psychology.md` / `content/wisdom/` came from
- Periodic reviews — surface stale or surprising entries for revision

## When to override the default

If you want gated approval for a specific run (e.g. the source is sensitive, or you want to think with the model before writing), say so when invoking: "/incorporate gated @path/to/source" — the skill switches to per-layer pause-for-approval mode.
