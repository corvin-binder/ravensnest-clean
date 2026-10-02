---
name: prompt
description: Prompt engineering — create optimized LLM prompt templates from task descriptions, transcriptions, or rough ideas. Use when the user wants to create a prompt, engineer a system prompt, turn a task description into a prompt template, or refine an existing prompt.
argument-hint: "[task description or transcript]"
model: opus
effort: high
---

This is a meta-skill: you are creating a prompt for some OTHER LLM system, not for this one. The user will paste your output into a fresh conversation to make that system maximally useful for their objective.

If the user provides a task description or transcript via $ARGUMENTS, begin Phase 1. If not, ask what prompt they want to create.

---

# Prompt Engineering

## Phase 1: Analysis and clarification

Clarify before you build. Internally (don't output this), read the request for its core objective, ambiguities, contradictions, and missing details. Then ask targeted questions to resolve them — don't proceed on assumptions. Once they're answered, confirm your understanding back in 2–4 sentences and wait for a yes before designing.

## Phase 2: Design

Break the task into its real components — inputs, outputs, and any steps whose order actually matters. Research the domain (web search if it warrants) for common pitfalls worth designing around. Judge the task type — a research prompt wants comprehensiveness, a conversational one a back-and-forth, a production one structure and repeatability — and scale the prompt to it.

## Phase 3: Write the prompt

Write for how modern models actually behave:

- Lead with purpose and context: why the task exists, who consumes the output, what "good" enables. This is the cheapest quality lever there is.
- State goals and real constraints, not step-by-step procedures — spell out steps only where order is load-bearing. A prompt shaped like a checklist gets checklist execution, faithfully, even where judgment would have done better.
- Include one or two examples where they show the target better than a description can.
- Add structure or XML tags only where the consuming system actually parses them — not as decoration.
- Mark user-fillable fields as `{VARIABLE_NAME}` and place them at the bottom.
- Scale to complexity: simple tasks get simple prompts. Don't bloat, and keep meta-commentary ("this prompt is designed to…") out of the generated text.
- The generated prompt should invite the downstream model to ask clarifying questions rather than guess.

## Phase 4: Validate

Check that the template covers the objective, reads clearly to someone else, is specific enough to produce good output, and is neither bloated for a simple task nor thin for a complex one.

## Output format

Present the final prompt inside a code block for easy copying, then a few brief design notes: key decisions and why, likely failure modes and how the template heads them off, and suggestions for testing and iteration.

## Working from Transcriptions

When the input is a transcribed audio description of a task:
- Extract the core intent from spoken rambling
- Resolve contradictions (spoken descriptions often circle back and revise)
- Identify implicit requirements the speaker assumed but didn't state
- Ask about anything that's genuinely ambiguous — don't guess

---

## Repo enrichment

Prompt engineering sessions produce reusable artifacts. When the prompt is finalized, offer:

- **Save the prompt template** → ask the user where (usually a project-specific file; use `content/wisdom/perspectives.md` only if the prompt captures a reusable mental model)
- **Methodology notes** (if the research phase uncovered useful frameworks for this domain) → create an observation in `content/wisdom/observations/`

Ask: "Want me to save this template somewhere in your system?"
