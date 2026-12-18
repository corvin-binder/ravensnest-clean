---
name: audit-incorporation
description: "Read-only audit of an ingestion or incorporation against its source: omissions, lost hedges, provenance errors, unratified readings."
---

# Audit an incorporation

Verify the integrated library against the source rather than against the incorporation report. The unit of loss may be a clause, hedge, cross-connection, or change in epistemic ownership.

## Independence

Prefer an auditor that did not perform the incorporation when the user explicitly authorizes subagents or starts the audit in a fresh session. Otherwise run a separate audit-only pass and disclose that it shares context with the ingestion. Never let the ingester's summary define the inventory.

## Workflow

1. Read the original source and its calibration block in full. Before reading `_log/incorporate/`, inventory each distinct fact, self-claim, hedge, relationship update, causal claim, stated/revealed distinction, offered interpretation, and open question.
2. Read the incorporation log only to identify claimed destinations. Then inspect the actual target files, their applicable indexes, and any touched evolution or morning-deck entries.
3. Classify each inventory item:
   - `integrated` — present and faithful;
   - `partial` — present but missing a material qualifier, connection, or scope;
   - `missing` — absent from every appropriate destination;
   - `misrepresented` — meaning, hedge strength, source state, or authorship changed;
   - `deliberately omitted` — omission follows the routing rules and is justified.
4. Check the failure surfaces deliberately: trimmed quote boundaries, relative dates, source calibration, stated-versus-revealed status, `[UNCERTAIN]`, provenance, duplicate contradictions, and unratified agent readings woven into normal prose.
5. Spot-check every verbatim quote used for a load-bearing claim against a fresh read of the source.

## Report

Lead with the verdict. List only gaps and judgment calls in detail; summarize verified coverage by destination. For every problem, name the source passage, affected file, exact failure, and smallest correction. Distinguish source ambiguity from ingestion error.

Do not edit during the audit. If the user asks for fixes afterward, apply only the reported corrections through the normal source-routing and disagreement rules, then re-check those items.
