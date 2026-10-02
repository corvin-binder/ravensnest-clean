---
name: consult
description: Read-only library answers about facts, dates, relationships, patterns, counterexamples, or gaps. Not for therapy, debate, decisions, ingestion, or edits.
---

# Consult the record

Answer from the record without turning retrieval into therapy, advice, or a write workflow.

## Read path

1. Read `_prompts/context_repo_structure.md`, then every applicable root-to-target `_index.md` and `CLAUDE.md`.
2. For "what do I think about X", start in `content/positions/` (and `tensions_positions.md`). Use `_index.md` and `rg` to find the files named by the question, their provenance markers, relevant `content/synthesis/threads/`, and coupled entries in `content/conditions/`.
3. Read current-state files when the question is current, history when it is chronological, and the raw source when a hedge or quotation matters.
4. Do not answer from a summary or profile alone when a more specific record exists.

## Answer discipline

- Separate what the user directly said or endorsed from observed facts, marked agent readings, and any new interpretation offered now.
- Carry source calibration and meaningful hedges into the answer. Put concrete counterevidence beside totalizing claims when the record contains it.
- Attribute unratified material explicitly. Never report a `> **Reading**` block as the user's view.
- Say when the record is silent, stale, internally inconsistent, or sampled from an unrepresentative period.
- Cite local files and existing provenance compactly; quote only from a fresh read of the source passage.
- Keep the response proportional to the question. Consult informs; it does not press.

If a factual-looking question is actually a live difficulty, say that the record can answer the factual part and offer the relevant dialogue mode. Do not switch modes silently.

## Writes

Write nothing by default. If the user asks to preserve a correction, reading, or question, route it through the normal workflow and preserve epistemic ownership. A new interpretation offered during consult stays unratified unless the user engages with it.
