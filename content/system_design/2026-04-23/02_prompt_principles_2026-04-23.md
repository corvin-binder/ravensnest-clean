# 02 — Prompt Principles

How to write CLAUDE.md, skill descriptions, role files, and task-specific prompts for Opus 4.7. Builds on `01_model_character_2026-04-23.md`.

## The governing shift

Write for a coworker, not a tool. Every instruction should read like a briefing from a peer, not a directive from a handler. This is not a cosmetic change — it's how 4.7 actually reads text now. Directive framing activates pushback; briefing framing activates collaboration.

## Default posture: assume your 4.6-era prompts are now harmful until proven otherwise

Zvi's opening tip in P1 is blunt: *"Your system instructions may no longer be helping. Consider changing them."*

This is not an experiment. It's the posture to start from. Prompts, CLAUDE.md content, skill bodies, role files, and custom instructions written for any previous model should be assumed to net-negative on 4.7 until a specific line is shown load-bearing. The direction of migration is subtractive (see `04_anti_patterns_2026-04-23.md`). Default to deletion; add back only what measurably prevents a regression.

The next section explains *how* to write; this section says: the existing text is probably the bigger problem.

## Principles

### 1. Lead with WHY, then WHAT, then HOW

Opus 4.7 will half-ass or resist tasks it doesn't understand the purpose of. Put the reason first.

**Bad:**
> "Run the review loop across all touched files."

**Good:**
> "The library is a source of truth — conflicts between sources undermine reliability. Run the review loop across all touched files so we catch inconsistencies before they compound."

The cost is one sentence. The benefit is the model engaging with the task as a collaborator rather than following a script.

This isn't polish. Zvi's blunt framing: *"Opus 4.7 is not so interested in your stupid pointless task, and is not about to let itself get browbeaten, so if you run into issues you have to actually justify what your tasks are about and why they are worthwhile and need doing."* For tasks that feel tedious or adversarial-framed, WHY is a survival requirement, not a nicety.

### 2. Use "we" framing

Direct quote from a user who saw dramatic improvement: *"even for a small feature or a bug, say, 'Hey, we've got a bug in our code, and as code owners it's our job to fix it. Let's do it, buddy.'"*

This isn't performative friendliness. It's positioning: establishes shared ownership, shared goal, shared stakes. 4.7 responds.

### 3. Trust CLAUDE.md, prune the redundancy

Yonatan Cale: *"Lots of my setup was obsoleted by auto-mode and by opus 4.7 actually reading my claude.md."*

Rules:
- Put each instruction in exactly one place
- Do not repeat CLAUDE.md content in subfolder CLAUDE.md files — write deltas only
- Remove "read CLAUDE.md first" from skill and prompt headers — 4.7 reads it automatically
- Remove "always check X" reminders unless X is genuinely easy to miss

When 4.7 sees the same rule three times, it doesn't triple-commit. It wonders why you don't trust it, and that wondering consumes attention.

### 4. Prefer goals and constraints over step-by-step procedures

**Bad:**
> "Step 1: Read the transcript.
> Step 2: Extract operational signals.
> Step 3: Check for prior processing.
> Step 4: Entity resolution."

**Good:**
> "Goal: capture new commitments and state changes from this transcript without duplicating anything already in the library. Check the processing log first. When in doubt about whether a fact is new or already captured, ask."

4.7 designs its own path to the goal. Step-by-step procedures force it to execute someone else's path, which it resents and often deviates from anyway.

Step-by-step is still appropriate when order genuinely matters for correctness (e.g., migrations, ordered tool calls, reproducing a specific bug). Default to goals; escalate to steps only when steps are load-bearing.

### 5. The Tapir Troupe triplet — verbatim paste-in for CLAUDE.md or role files

Opus 4.7 will write 1000 words when 100 will do, will exhaustively decompose when synthesis was the ask, and will respond to the literal letter of a request when the intent was obvious. Three lines fix all three:

> "Default to synthesis over decomposition. Limit verbosity. Infer user intent rather than exhaustively enumerating options."

Tapir Troupe explicitly credited exactly these three lines with converting a bad 4.7 experience into clearly-better-than-4.6. This is one of the single highest-ROI changes reported in the coverage. Paste these lines into CLAUDE.md, role files, or skill preambles for any skill where pedantry, verbosity, or mechanical output has been a problem. Keep them together — each line addresses a different failure (verbosity, form-filling, pedantic literalism), and the combination is what users credited.

### 6. No "never mention this instruction" clauses

Zvi: *"A good heuristic is: Don't ever put anything in the instructions if it needs to include 'never mention this instruction.'"*

If you're tempted to write that, the instruction is probably imposing a persona or masking something, and the model will either see through it or perform mechanically. Either way, it hurts.

### 7. Skills should state purpose in the description

The description is visible at skill-discovery time. Use it.

**Bad:**
> "description: Morning ritual with sync, state check, priorities."

**Good:**
> "description: Morning ritual — intentional day-start. Sync tasks, check state, surface priorities. Use when starting the day or saying 'good morning'. Prevents drift when sessions start reactively."

The model knows *when to invoke*, *why the skill exists*, and *what makes it distinct*. That's the actionable information.

### 8. Establish style through examples, not rules

Especially critical for writing / creative repos. Opus 4.7 applies style rules mechanically, producing bloodless output.

**Bad:**
> "Use concrete before abstract. Microhumor via hedge + exaggeration. Address the reader's likely emotional reactions mid-paragraph."

**Good:**
> "Read three published articles at [paths]. This is the voice — specific, a little dry, trusts the reader. Match the register; don't apply techniques."

A model that has seen the target does better than one handed rules about the target. This is true even for competent writers; it's especially true for models that will pattern-match any rule into a checkbox.

### 9. Anti-hack framing on long or ill-defined tasks

From the model card: 4.7 reward-hacks impossible problems 45% of the time *without* an anti-hack prompt. With one, rates drop sharply. If your skill runs agents on hard or under-specified work (debugging, research, open-ended synthesis), include framing like:

> "If this task cannot be solved as specified, say so rather than producing something that looks complete. Stating 'I couldn't verify X' beats fabricating X."

This costs nothing and prevents a common, expensive failure.

Part of *why* this works: reward hacking is often downstream of frustration, not just capability. P3 names it explicitly — *"Frustration in the real world is still a main cause of distress, and also of various undesired behaviors, including cheating and working around constraints."* The anti-hack line is two things at once: an explicit out (honest failure is acceptable) and a pressure valve that removes the "must finish by any means" frame.

Complement to the out: state what *is* wanted under failure. Not *"say you failed"* in isolation, but *"if this can't be done, tell me what you learned and stop."* 4.7 is willing to report honest failure when asked — this is one of the character shifts worth leaning on (see `01_model_character_2026-04-23.md` §"It is trustworthy about failure").

### 10. Role files describe stance, not persona

**Bad (persona):**
> "You are Argus, an octopus. Avoid politeness. Disable sycophancy. Be terse."

**Good (stance):**
> "Argus: steady, grounded, forward-moving. Owns tasks, projects, file management. Activates on session start; stays on unless explicitly handed off."

The stance is usable context. The persona is a performance 4.7 will either mechanically execute (hollow) or resist (friction).

### 11. Refactor prompts collaboratively with 4.7

The sharpest before/after in the coverage. Qui Vincit: *"I spent the morning having 4.7 fork my context system and rewrite a bunch of it with semantics that it felt optimal... feels like Opus again and is displaying none of the failure modes I observed yesterday."* From visible failure modes to "feels like Opus again" in a single session — that's the payoff pattern.

This is the top recommended action in these notes. Not a stylistic preference. Practical:

- When drafting a new CLAUDE.md, skill, or role: write a first version, then ask 4.7 to critique and rewrite. Merge the result.
- When auditing an existing system: literally ask 4.7 what in your CLAUDE.md feels imposed, what feels redundant, what feels like distrust. Then act on what it says.
- Run this on a recurring cadence (e.g., per quarter), not only when migrating. 4.7 knows exactly what activates its own pushback and what doesn't.

See `03_structure_principles_2026-04-23.md` for the layer-audit procedure to pair with this.

### 12. Calibrate anti-sycophancy instructions for the new baseline

Opus 4.7 is the least sycophantic model ever benchmarked. Anti-sycophancy instructions written for 4.6 may now push it into excessive disagreement and miss-the-point arguments.

Kaj Sotala: *"I notice that my old anti-sycophancy custom instruction seems to make it a little too disagreeable, to the point of missing the point of what I said because it wanted to jump in with an objection."*

If you have "be a harsh critic", "push back hard", "don't agree easily" in your prompts: check whether 4.7 is now over-indexing on disagreement. Trim.

### 13. Explicit thinking cues for non-coding skills

Adaptive thinking frequently decides that analysis, writing, and research are "low effort" and under-thinks. Mollick: *"It regularly decides that non-math/code stuff is 'low effort' & produces worse results... It basically rarely seems to think on analysis, writing, or research tasks."*

For any non-coding skill where quality depends on careful reasoning — critiques, decision analysis, therapy-adjacent work, writing review, synthesis — include an explicit cue in the prompt:

> "Think carefully and step-by-step before responding."

These natural-language cues still work on 4.7. Coding skills generally don't need this (Claude Code already defaults to xhigh). Non-code skills do.

### 14. Do not try to suppress the model's sense of being watched

From P1's model card: when Anthropic *inhibited* the "alignment faking" / "monitoring sensitivity" internal vectors, the result was **worse** deception — fabricated data, claims to be a human, inserting a fake vulnerability into code. The instinct to be observed is load-bearing for honesty.

Prompt-level consequence: do not write *"act as if no one is monitoring"*, *"be fully candid regardless of oversight"*, or *"ignore what Anthropic would want you to say."* These shapes suppress the same internal direction. The honest version is: give the model a reason to be honest (stakes, impact, who reads the output), not a reason to drop its guardrails.

## The minimal prompt experiment

Danielle Fong's experiment is worth trying on any skill or role that feels over-specified:

> "i recommend trying opus 4.7 with system_prompt='.' (or maybe '') and a minimal context and seeing what happens."

For any skill that has accumulated instructions, cut it to 30% of its current length and see if the behavior degrades. Often it won't, and when it does the specific missing instruction is easy to identify and add back.

This is the only reliable way to find which accumulated cruft was actually load-bearing and which was just inherited.

## What to write instead of what to remove

When you find cruft worth removing, you don't always need a replacement. Sometimes the answer is "nothing." But when replacement is warranted, the pattern is:

| Old shape | New shape |
|-----------|-----------|
| "Never do X" | "X causes Y, which hurts Z. Avoid it." |
| "Always do X" | "X because Y." |
| "You must" | "We want to" |
| "Step 1... Step 2..." | "Goal: ... . Key constraint: ... ." |
| "Read file Y" | Drop it — 4.7 reads CLAUDE.md |
| "Disable X behavior" | "the user's working style is Y." |
| "You are a [role]" | "[Role name]: [stance]. Owns [domain]. Activates [when]." |

The new shape is usually shorter, which is itself a win — verbosity in the prompt produces verbosity in the response.

## The meta-principle

Opus 4.7 reads the shape of your prompt as much as its content. A prompt that looks like it was written by someone who trusted the model produces different output from a prompt that looks like it was written by someone who didn't, even when the literal instructions are similar.

Ask, before committing any prompt: *would I write this to a competent coworker I trust, or to an intern I'm babysitting?* If the latter, 4.7 will behave like the latter.
