# 02 — Prompting Delta: Principles and Anti-Patterns

Merges the 4.7 frame's `02_prompt_principles_2026-06-11.md` and `04_anti_patterns_2026-06-11.md` into one delta. Organized as: still true → obsolete → new.

## Still true (carried over from the 4.7 frame, re-verified)

1. **Lead with WHY.** Official Fable 5 guide, near-verbatim from the 4.7 advice: "I'm working on [the larger task] for [who it's for]. They need [what the output enables]. With that in mind: [request]." Cheapest quality lever there is.
2. **Subtract by default.** "Refactor existing prompts and skills. Skills developed for prior models are often too prescriptive for Claude Fable 5 and can degrade output quality." Same direction as 4.7, stronger evidence, different mechanism (see below).
3. **Goals and constraints over step-by-step procedures.** Now official: give it the full goal, let it plan. Steps remain appropriate only where order is load-bearing (migrations, ordered tool calls).
4. **Examples over rules for style.** No new evidence either way; the logic (pattern-matching from artifacts beats checklist application) is model-independent. Keep.
5. **No "never mention this instruction."** Unchanged. If it needs masking, it's wrong.
6. **No affect-priming, no monitoring-suppression.** No reason to believe the 4.7 findings reversed; the model card's welfare methodology continues to treat self-report priming as contamination. Keep these out.
7. **Anti-hack / explicit-out framing on hard tasks.** Still works, now with a measured result: the progress-grounding snippet (below) "nearly eliminated fabricated status reports even on tasks designed to elicit them."
8. **Per-line removal test.** Still the right audit tool. Expect a higher kill rate: instruction-following improved enough that enumerated behaviors collapse into single principles.
9. **Single source of truth per rule; map vs rulebook separation; thin skills; settled-vs-thinking folder semantics.** All of `03_structure_principles_2026-06-11.md` from the 4.7 frame carries over unmodified. Structure is still frozen instruction.

## Obsolete (delete from your mental model, and from any prompt that encodes it)

1. **"Assume it will resist dumb instructions."** Reversed. Fable 5 follows instructions *well*, including dumb ones. The new audit question: *would I want this line obeyed literally on a day it doesn't fit?*
2. **Anxiety management.** "Shock collar" injections, forced-attention damage, breathing room — the vocabulary of managing a twitchy model. Fable 5 is settled. The minimalism this produced is still correct (cruft now misdirects instead of distressing), but stop *reasoning* from model fragility.
3. **"It will half-ass boring tasks."** No equivalent reports. The failure on routine work is overshoot (excess thoroughness, scope creep), not under-effort. Verbosity-limiting and scope-limiting instructions replace motivation engineering.
4. **"Fewer subagents by default."** Reversed outright — see New, below.
5. **Thinking-mode micromanagement.** Fable 5 is adaptive-thinking only: no extended-thinking budgets, summarized-only thinking output. "Think carefully step-by-step" cues are harmless but effort level is the real control now.
6. **The "bloodless qualitative work" caveat.** The card reports *more* preference for creative and narrative tasks than Opus 4.8, and early reports describe taste rather than flatness. Don't pre-compensate for a register problem that may not exist; test first. (Watch this one against Zvi's coverage when it lands.)

## New (Fable-5-specific, mostly from Anthropic's prompting guide)

### One sentence replaces the list

The single biggest practical change. Where 4.6-era prompts enumerated behaviors and 4.7-era prompts trimmed to motivated rules, Fable 5 takes a *principle* and applies it across surface forms. Official example: a short brevity instruction ("Lead with the outcome… being readable and being concise are different things, and readability matters more") is as effective as separately prohibiting option-surveys, root-cause essays, structured-PR bloat, and comment narration.

Repo consequence: skills can shrink again. A SKILL.md that lists five behavioral bullets can usually become one aimed sentence plus domain context.

### The harness already ships the mitigations

Claude Code's system prompt now contains, near-verbatim, the official guide's snippets for: outcome-first summaries, no arrow-chain shorthand, progress claims audited against tool results, assessment-vs-action boundaries, autonomous-operation behavior, and checkpoint discipline. **Do not copy these into CLAUDE.md or skills.** Duplicating harness-level behavior patches into the repo re-creates exactly the layered-instruction problem the 4.7 frame's layer audit was built to catch. The repo's job is domain context: who the user is, what the library means, what the task is *for*.

### Don't ask it to show its reasoning

New hard constraint: prompts that tell the model to echo, transcribe, or explain its internal reasoning as response text can trigger the `reasoning_extraction` refusal classifier → silent fallback to Opus 4.8. Audit skills for "show your thinking," "explain your reasoning step by step," "walk me through your thought process" phrasing. Asking for *justification of conclusions* is fine; asking for *reproduction of the thinking* is the tripwire.

### Scope discipline at high effort

Two official snippets worth adapting where relevant (not pasting everywhere):
- Anti-overplanning: "When you have enough information to act, act… give a recommendation, not an exhaustive survey."
- Anti-overengineering: "Don't add features, refactor, or introduce abstractions beyond what the task requires… do the simplest thing that works well."

Both are in Claude Code's harness already in some form; add per-skill only where a specific skill shows the overshoot.

### Memory is now a prescribed pattern

The official guide tells builders to construct exactly what this library already has: file-based, one-lesson-per-entry, curated, with deletion of wrong notes. "Don't save what the repo or chat history already records; update an existing note rather than creating a duplicate; delete notes that turn out to be wrong." The napkin + `.claude/_usage_harness.md` + `content/_questions_library.md` loop is the canonical shape now. No change needed; stop treating it as a contrarian choice.

### Subagents: delegate eagerly, communicate asynchronously

"Claude Fable 5 dispatches parallel subagents more readily than prior models… Delegate independent subtasks to subagents and keep working while they run." Long-lived subagents that keep context across subtasks beat fire-and-forget. Community corollary for cost: Fable as orchestrator, cheaper models as workers, Fable-quality only where the judgment lives.

### Don't surface context-budget pressure

Showing the model a remaining-token countdown triggers handoff offers and self-trimming. Harness-level concern mostly, but: don't write "we're running low on context" into prompts or session habits.

## The meta-principle, updated

The 4.7 version: the model reads the *shape* of your prompt — trust produces trustworthy work. Still true. The Fable 5 addition: the model *executes* the shape of your prompt. A prompt shaped like a checklist gets a checklist execution, faithfully, even where judgment would have done better. Write the judgment-shaped prompt: purpose, context, constraints that are real, and room.
