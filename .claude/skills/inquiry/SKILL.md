---
name: inquiry
description: "Recursive project improvement through questions and usage tracking: maintains the 'Open — harness and repo' section of content/_questions_library.md and .claude/_usage_harness.md. Triggers: /inquiry, after /self-modify or /optimize-repo, or when the user corrects something, explicitly disagrees with an agent output, or says it was done wrong."
model: sonnet
effort: medium
---

# Inquiry

Two surfaces:

- **Harness questions** live in `content/_questions_library.md` under `## Open — harness and repo`, Q-numbered in the same format as the content questions (`### Q-NNN OPEN — title -> target`, then a blank `**A:**` slot). One file, one place the user answers; `/weekly-review` presents them, `/ingest` integrates the answers, and answered ones move to the archive block at the bottom of that file. If the section does not exist yet, add it above the archive block.
- **`.claude/_usage_harness.md`** is the curated record of how the project is used. It is agent-facing; the user does not read it.

## Questions

- Add a question only when the answer would change how the library represents evidence or what agents are authorized to do. Consolidate adjacent prompts; retire stale ones. Keep the section at roughly five to eight open.
- Before adding, check whether the repo already answers it. A grep is usually enough; spawn a search agent only when the survey is genuinely wide.
- When a question is answered, in the slot, in chat, or implicitly by a decision, write the answer, mark it ANSWERED, and let `/ingest` route it; afterwards move it to the archive block with a note of where it landed.
- Never write agent text into an `A:` slot.
- When the section falls below about five open questions, survey the usage file, recent corrections, and recent git history for the gaps that keep causing mistakes, and propose new questions to the user. Prioritise areas where the agent keeps making mistakes, content the repo claims to cover but does not, and domain context assumed but never written down.

## Usage (`.claude/_usage_harness.md`)

A curated document, not a raw log. It answers: what actually happens in this project, and where does it hurt?

Tracks action frequency (which operations happen most, rough counts), correction patterns (where user corrections cluster, what the agent keeps getting wrong), common workflows, and pain points.

Curate on every read: merge duplicates, remove one-offs that did not recur, update counts, keep it around sixty lines, sort by frequency and impact. A correction pattern that has hardened into a rule belongs in the skill it corrects, with a one-line pointer left here.

## Triggers

- `/inquiry`
- After `/self-modify` or `/optimize-repo` completes
- When the user corrects something or explains how something was done wrong

## On user correction

1. If it is an explicit disagreement with an agent claim, apply `/disagreement` first: adjudicate rather than auto-concede, push back where warranted, and make any durable replacement explicit.
2. Append the correction pattern to `.claude/_usage_harness.md`.
3. Check whether the correction answers an open question; if so, record the answer.
4. If the correction implies a permanent behavioural rule, flag it for `/self-modify`: the rule belongs in the relevant skill or CLAUDE.md, not only in the log.

If a repo conception was replaced because of explicit disagreement, the chat response states the old conception, the new one, where it landed, and asks whether the replacement is right.

## During normal work

If user input answers an open question, record it. Do not interrupt flow to ask questions; weave them in at natural transition points.
