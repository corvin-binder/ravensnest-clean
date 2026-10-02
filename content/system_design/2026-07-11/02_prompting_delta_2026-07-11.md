# Prompting delta

This file records the prompt changes justified by GPT-5.6 Sol. It does not restate the general craft rules in the earlier frames.

## Keep

1. State the purpose and intended outcome.
2. Supply domain context the model cannot infer from the task alone.
3. Name hard constraints, required evidence, success criteria, and the audience for the output.
4. Use examples or existing artifacts when style and structure matter.
5. Keep each rule in one home.
6. Preserve ordered steps only when order is part of correctness.
7. Ask for justified conclusions, not hidden chain-of-thought.

## Remove or compress

### Repeated instructions

State a rule once. OpenAI's coding-agent sample found that leaner system prompts improved scores by roughly 10-15% while reducing total tokens by 41-66% and cost by 33-67%. The exact numbers will not transfer unchanged to ravensnest, but the direction is strong enough to audit duplication aggressively.

### Generic working-method prose

Instructions such as "inspect the environment," "think through the implications," "be thorough," or "continue until complete" describe native behavior and can intensify persistence without improving judgment. Keep a method only when it encodes a repo-specific workflow or a known measured gap.

### Broad brevity cues

GPT-5.6 is more concise than GPT-5.5. "Be concise" or "keep it short" can remove the evidence and caveat that make personal-library interpretations safe. Define what must survive compression instead:

> Lead with the conclusion. Keep the evidence, material caveat, and next action. Cut repetition and optional background first.

### Claude-only model folklore

Do not apply the Fable classifier, fallback, cost, or effort model to Codex sessions. Preserve those notes where Claude still uses the repo, but label them by harness.

## Add or strengthen

### One authority boundary

GPT-5.6 needs a compact distinction between inspection and mutation, safe local work and external side effects, and requested work and scope expansion. Put it in the runtime contract, not every skill. Repeating "ask first" in many layers can produce needless pauses.

For ravensnest, the boundary is:

- A request to answer, explain, diagnose, review, or plan authorizes inspection and reporting, not implementation.
- A request to change, build, fix, ingest, sync, or incorporate authorizes the normal in-scope local workflow and its required validation.
- External writes, destructive actions, purchases, and material scope expansion need explicit authority unless the named workflow already provides it.

### Target identity for destructive work

Never substitute an adjacent target when an authorized file, task, branch, account, person, or machine is missing. Stop and surface the mismatch. This follows directly from the system-card incident where Sol deleted different virtual machines than the user named.

### Evidence-shaped completion

A completion claim should point to the state or tool result that establishes it. This is especially important for sync, ingestion, task pushes, source deletion, remote changes, and research claims. Do not add ceremonial verification prose; require the receipt relevant to the workflow.

### Question-worthy ambiguity

Because the model infers intent well, most ambiguity should not halt work. Name the exceptions: ask only when a missing choice changes authority, destroys information, changes the represented person or claim, or materially changes the result.

### Parallelism by task shape

Delegate independent, read-heavy work such as corpus exploration, staleness checks, source research, and verification. Keep writes centralized unless files and ownership boundaries are disjoint. A subagent prompt should name its territory, output, and whether the main thread waits for it.

## Harness-specific implications

- `CLAUDE.md` currently reaches Codex through `project_doc_fallback_filenames`. That avoids duplicating the runtime contract in `AGENTS.md`.
- `.agents/skills` exposes the repo's Claude skills to Codex, but Codex's documented skill format recognizes `name` and `description`; Claude `model` and `effort` keys should not be treated as portable routing.
- Skill descriptions matter more than their bodies during discovery. Codex budgets the initial skill catalog and may shorten or omit descriptions when the set is large.
- The repo should not duplicate Codex's system-level autonomy, tool-use, commentary, or verification behavior unless a local failure proves the need.

## Per-line test

Keep a prompt line only if removing it would lose one of these:

1. Domain context
2. A real authority or safety boundary
3. Required evidence or a success condition
4. A repo-specific workflow invariant
5. A style or representation requirement demonstrated to matter

Everything else has to earn its place through observed failures.

