---
name: consult
description: "Answer read-only questions from the library: what the record says, when something happened, which patterns it holds."
---

# Consult the record

Answer from the record without turning retrieval into therapy, advice, or a write workflow.

## Read path

1. Take the file from the router table in the root `_index.md` and read the target module's `_index.md`. A single-fact question ends there: read the file or its section and answer.
2. For a subject, run `python3 .claude/tools/library_find.py topic <subject>`; for anything else wider, `find <terms>` (add `--scope logs` for when something was said, `--scope sources` for the original wording) and read what it ranks first, along with the provenance markers on the passages you use and coupled entries in `content/conditions/` and `content/synthesis/threads/`. "What do I think about X" starts with `topic <X>`, which names the position file, then `content/positions/` and `tensions_positions.md`. Read `_prompts/context_repo_structure.md` only when the question spans the layers.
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
