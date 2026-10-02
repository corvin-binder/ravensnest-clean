# Operational settings

This file covers the setup this frame was written against: Codex CLI 0.144.1, `gpt-5.6-sol`, and `model_reasoning_effort = "ultra"` on 2026-07-11.

## Model facts

- Model: GPT-5.6 Sol, the flagship tier in the GPT-5.6 family.
- Context: 1,050,000 tokens.
- Maximum output: 128,000 tokens.
- Knowledge cutoff: 2026-02-16.
- API price: $5 per million input tokens, $0.50 cached input, $30 output. Inputs above 272K receive long-context multipliers.
- Modalities: text and image input; text output.
- Tool support: web search, file search, image generation, code interpreter, hosted shell, apply patch, skills, computer use, MCP, and tool search in the Responses API.
- Safeguards: real-time cyber and biology classifiers can pause or refuse generation.

## Tiers

- Sol: demanding synthesis, ambiguous multi-step work, and quality-first review.
- Terra: read-heavy scans, supporting analysis, and lower-cost subagents.
- Luna: routine high-volume work where the task is bounded and easy to verify.

These are capability tiers, not personalities. Route by task shape and evidence, not by prestige.

## Effort

The API exposes `none`, `low`, `medium`, `high`, `xhigh`, and `max`. Codex also exposes `ultra`, which uses the deepest supported reasoning and proactive subagent orchestration.

Official migration guidance says to preserve the previous effort as a baseline, then compare one level lower. The practical posture for ravensnest:

- Ultra: `/elevate`, unusually broad `/incorporate` runs, or a review whose territories divide cleanly.
- High or xhigh: therapy, decisions, deep writing, and single-thread synthesis where quality has a visible evaluation criterion.
- Medium: most interactive library work.
- Low or Terra: mechanical scans, file hygiene, and supporting subagent reads.

Do not encode this as Claude `model`/`effort` frontmatter and assume Codex will honor it. Codex model routing belongs in Codex configuration or custom agent files.

## Subagents

Ultra may delegate proactively. Good uses here:

- one territory per corpus sweep;
- independent source research and disconfirmation;
- fresh-context verification;
- large-file or git-history scans that would pollute the main thread.

Keep the main thread responsible for judgment, cross-territory synthesis, and edits. Parallel write-heavy workflows risk conflicts and ambiguous ownership. Codex currently limits direct nesting by default, so design one useful fan-out rather than agent trees for their own sake.

## Context and skills

The long window supports whole-corpus work, but the initial skill list has a separate budget: at most 2% of the model context or 8,000 characters when the window is unknown. Ravensnest exposes more than thirty skills, plus any global duplicates a user installs. Descriptions must put the trigger and boundary first.

Codex reads `CLAUDE.md` here because `.codex/config.toml` lists it as a project-document fallback. It discovers the repo skills through `.agents/skills`, which symlinks to `.claude/skills`. This makes the content available but does not translate Claude settings, hooks, permissions, or model pins into Codex equivalents.

## Cost and product limits

API token efficiency does not predict subscription consumption directly. Ultra includes multiple agents, and each agent performs separate model and tool work. Early reports of rapid quota burn are too fresh to treat as a stable rule. Track local sessions before making permanent routing changes.

## Verification posture

At higher effort, verify boundaries before adding more persistence:

1. Did every destructive or external action target the exact authorized object?
2. Did the run use only credentials and accounts in scope?
3. Does each completion claim have a state or tool receipt?
4. Did validation measure the intended outcome rather than a proxy the model could manipulate?

## No immediate change needed

- The three-layer content architecture.
- File-based raw memory and provenance.
- The preference for existing files over new ones.
- Scoped sandboxing and explicit approval for destructive or external actions.
- The current use of subagents for read-heavy whole-repo work.

