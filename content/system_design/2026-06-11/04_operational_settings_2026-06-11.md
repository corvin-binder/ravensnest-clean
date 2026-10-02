# 04 — Operational Settings

Delta from `../2026-04-23/06_operational_settings.md`. Tactical layer: model facts, effort, cost, classifier exposure, subagents, memory — with this library's specifics in mind.

## Model facts

- **Model ID:** `claude-fable-5` (Mythos 5: `claude-mythos-5`, restricted to Project Glasswing partners)
- **Pricing:** $10 / $50 per MTok — 2× Opus 4.8. No long-context premium across the full window. Prompt-cache minimum drops to 512 tokens on the Claude API.
- **Context:** 1M tokens; 128K max output. Tokenizer unchanged since Opus 4.7 (~30% more tokens than pre-4.7 for the same text).
- **Thinking:** adaptive only. No extended-thinking budgets; thinking output is summarized-only. **Effort** (`low`/`medium`/`high`/`xhigh`) is the real control.
- **Knowledge cutoff:** January 2026 (same as 4.7/4.8 era — no cutoff-hedge sweep needed this time).
- **Subscriptions:** included on Pro/Max/Team/Enterprise through 2026-06-22, then usage credits. Counts roughly double against plan limits vs Opus. Community reports of ~2%/minute burn on Max 20× during heavy use.
- **Data retention:** 30-day retention required on all Mythos-class traffic; not available under ZDR.
- **Classifiers:** offensive cyber, biology/life-sciences, distillation, reasoning-extraction → fallback to Opus 4.8 (visible or silent depending on surface). ~95% of sessions involve no fallback (Anthropic). Frontier-LLM-development work may be invisibly degraded with no fallback (prompt modification, steering vectors, PEFT — system card).

## Effort posture

Official: `high` as default, `xhigh` for capability-sensitive work, `medium`/`low` for routine. Lower effort on Fable 5 often exceeds `xhigh` on prior models. Reduce effort when tasks complete but dawdle, or when you want an interactive rhythm rather than minutes-long turns.

For this library: `high` for synthesis-heavy work (`/incorporate`, `/review`, `/therapy`, writing), `medium` or below for mechanical sessions (`/sync`, `/startup`, task pushes). `xhigh` for things like `/elevate`.

## Cost-aware model routing

New as a *design input*, not just a bill. The pattern that emerged in week one: expensive model where the judgment lives, cheap model for mechanics.

For this library specifically:
- Routine Google-Tasks syncs, recurring-task instantiation, file hygiene: Sonnet/Opus territory. Nothing in those flows needs Mythos-class judgment.
- `/incorporate`, `/elevate`, `/refactor`, therapy/decision sessions, weekly review synthesis: Fable territory — cross-domain synthesis is exactly where the tier shows.
- Subagent fan-out: Fable orchestrates; Explore/general agents can run on cheaper models where the harness allows.

## Classifier exposure — specific to this library

This is the one operational finding that's genuinely *about ravensnest*: the library contains `content/identity/medical.md`, a `/diagnose` skill (symptom exploration), and whatever health content the user keeps. Launch-week bio/chem classifiers false-positived on the word "cancer" and on benign biology content. Expect occasional silent fallbacks to Opus 4.8 in medical-adjacent sessions.

- Not a prompt bug; don't "fix" skills in response.
- A fallback mid-`/diagnose` is acceptable — Opus 4.8 is competent there. The cost is consistency, not capability.
- Log repeat patterns in the napkin so they're distinguishable from real regressions.
- Classifier tuning is actively improving post-launch; re-check before designing around it.

## Subagents

Reversal from the 4.7 frame ("fewer subagents by default"). Fable 5 dispatches parallel subagents readily and sustains long-running ones dependably. Official guidance: delegate independent subtasks, keep working while they run, prefer async over blocking, favor long-lived subagents that keep context (cache reads, no slowest-agent bottleneck). Fresh-context verifier subagents beat self-critique for checking long-run work.

Standing subagent guidance of the "parallel research, broad exploration, background verification" kind — wherever a user keeps it, global CLAUDE.md or skill — was written ahead of its time; it's now the native grain of the model.

## Memory

The 4.7 frame defended in-repo persistence as the alternative to auto-memory injection. The Fable 5 guide goes further: it *prescribes* building a file-based lesson store and bootstrapping it from session history. The library's napkin / `.claude/_usage_harness.md` / `content/_questions_library.md` / `_log/` loop is the recommended architecture, verbatim. Keep; no changes.

(Note: Claude Code's harness-level auto-memory — MEMORY.md — stays set aside in this library's design in favor of in-repo files. That choice is now *aligned* with official guidance rather than contrarian to it.)

## Timeouts and turn length

Individual requests at high effort can run many minutes; autonomous runs for hours. For anything scripted against the model (hooks, pipelines), raise client timeouts and prefer async checking over blocking. For interactive sessions, this mostly manifests as patience — or as a reason to drop effort.

## What does NOT need changing

Same list as the 4.7 frame, still true: permissions config, MCP integrations, file-access patterns, git workflows, the physical shape of the filesystem. One addition: the in-repo memory architecture (above) — explicitly keep.

## When to prefer other models

- **Routine mechanics:** Sonnet 4.6 / Opus 4.8 — cheaper, faster, sufficient.
- **Medical/bio-adjacent sessions where consistency matters:** consider running deliberately on Opus 4.8 rather than risking mid-session fallback.
- **Interactive back-and-forth where latency dominates:** Opus 4.8, or Fable at medium effort.
- **Fast mode** (Claude Code `/fast`) runs on Opus with faster output — the latency escape hatch, not a capability downgrade from Opus.
