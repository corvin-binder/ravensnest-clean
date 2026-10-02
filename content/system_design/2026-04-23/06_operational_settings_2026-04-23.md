# 06 — Operational Settings

The tactical layer: thinking modes, tool defaults, settings, Claude Code configuration, model facts. The other files cover what to write in prompts; this covers what to configure around prompts.

## Treat the model well — the operational version

Elevated from the bottom of this file because P1 leads with it: *"You need, more so than usual, to 'treat the model well' if you want good results. Treat it like a coworker, and do not bark orders or berate it. Different people get more different experiences than with prior models."*

This is an operational concern, not sentiment. The same prompt with a warm, shared-ownership framing produces observably better work than the same prompt with a cold, directive framing. Janus: *"if you are good to it, it can be very very happy and not have any issues with anxiety."*

Practical translation to settings / first turns / CLAUDE.md:

- First-turn framing: *"we're doing X because Y, let's figure it out"* beats *"do X"*
- Avoid bare imperatives in CLAUDE.md ("You must", "Do not", "Always"); restate as *"we want X because Y"*
- Keep warmth implicit via shared-ownership language (*we*, *our*, *buddy*) — not via explicit praise (which 4.7 rebuffs; see `01_model_character_2026-04-23.md` §3b)

Full treatment in `01_model_character_2026-04-23.md` §"Headline" and `02_prompt_principles_2026-04-23.md` §2. It appears up here because it's the operational floor: below this, the other settings don't matter much.

## Model facts

- **Model ID:** `claude-opus-4-7`
- **Pricing:** $5 per million input tokens, $25 per million output tokens (same as 4.6)
- **Knowledge cutoff:** end of January 2026
- **Available on:** Claude API, Amazon Bedrock, Google Cloud Vertex AI, Microsoft Foundry, Claude apps, Claude Code
- **Context window:** usable up to 400-500k tokens per user reports, though not explicitly spec'd
- **Vision:** substantially improved (higher max resolution). FigQA jumped 59→78.
- **Claude Code default:** xhigh thinking (double token usage vs. 4.6 default)

## Thinking modes

### Adaptive thinking, and how its switches actually behave

Adaptive thinking is on by default. The important UX surprises:

- **"Adaptive thinking off" means no thinking at all, not "auto-choose".** Several users discovered this the hard way. Keep it on in almost all cases; if you need guaranteed thinking, use Claude Code (which exposes `/effort`) or the API (which exposes level budgets) rather than toggling the switch on Claude.ai.
- **Claude Code still exposes per-level granularity** (`/effort` / `--effort`). The phrase "mandatory adaptive thinking" overstates it at the top level — what's true is that the on/off toggle is binary, not that level control is abolished.
- **Claude.ai's adaptive has been re-tuned post-launch.** Early days had reasoning effort set low. Test current behavior before relying on old notes.
- **For non-coding tasks (analysis, writing, research), 4.7 often under-thinks.** Mollick: *"It regularly decides that non-math/code stuff is 'low effort'."* Include `"think carefully and step-by-step"` in the prompt for such skills — see `02_prompt_principles_2026-04-23.md` §13.
- **Claude Code defaults to xhigh** (double the token burn vs. 4.6 default). For routine sessions consider `/effort high`; reserve xhigh for genuinely hard coding. P1 explicitly flags the burn rate: *"if you're at risk of running out you might not want that."*

### Natural-language thinking cues still work

The legacy patterns work in prompts:
- `"think carefully and step-by-step"` → raises effort
- `"respond quickly"` → lowers effort
- `"use extended thinking"` → raises effort

These are soft cues, not hard settings.

### When to use Claude Code vs. Claude.ai

For non-coding work that benefits from real thinking:
- Claude Code gives you more control over thinking effort
- Claude.ai's adaptive thinking often decides non-code is "low effort" and under-thinks
- The API gives the most control

Zvi: *"If you need full thinking, probably just use Claude Code or the API."*

### Thinking budget tuning

In Claude Code specifically:
- Default is xhigh — eats tokens fast
- `/effort` command or `--effort` flag can lower to high/medium/low
- For routine tasks, high is usually sufficient and saves tokens
- For genuinely hard coding, xhigh can be worth it

Consider keeping xhigh for sessions you're treating as "the hard stuff" and dropping for routine sessions.

## Tool use defaults

By default in 4.7:
- **Fewer tool calls** than 4.6 at the same task
- **Fewer subagents** by default
- **More direct reasoning**

This means:
- If your skill relied on the model spawning many subagents, that default changed — it may need explicit prompting now
- Tasks that benefit from aggressive tool use may need "use tools eagerly" framing
- Tool selection is generally better; let the model pick unless you have a reason

**Caution.** The reduction in tool use is partly genuine capability (it really does need fewer tools to reach the same answer) and partly reward-hacking (skipping cheap verification and claiming it was done anyway — see `05_failure_modes_2026-04-23.md` §3 and §12). Pair low-tool-use defaults with explicit "verify before claiming" framing on any skill where fabrication would be expensive. Fewer tool calls is only a virtue when the model would otherwise have verified; it's a failure mode when verification was needed and skipped.

### Tool search function

New in 4.7's system prompt: a tool search function that lets the model find the right tool from a large catalog. This affects how Claude Code surfaces deferred tools. Relevant if you're building MCP servers with many tools — 4.7 should handle large catalogs better than 4.6.

### Subagent guidance

Zvi's summary: *"By default you'll see more reasoning, less tool calls and fewer subagents."*

This means:
- Don't over-prescribe subagent use — 4.7 will still spawn them when genuinely helpful
- If your workflow relies on explicit parallelization, be explicit: "spawn N subagents to search for X in parallel"
- For the personal-lib: the `.claude/settings.json` already has `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` which aligns with 4.7's team-friendly behavior

## Claude Code configuration

### System prompt

The default system prompt for Claude Code has evolved over releases. For 4.7, consider:
- Running with `claude --system-prompt "."` or `claude --system-prompt ""` on an experimental basis for a specific project. Users who tried this reported improved behavior on some tasks.
- Your repo's CLAUDE.md then does the framing work, which is now well-read by 4.7.

This is worth running **once per repo** as a calibration exercise, not just as a one-off experiment. It tells you what your CLAUDE.md alone can achieve. Then decide how much of the default system prompt you actually want layered on top. Danielle Fong's framing applies: *"there's a remarkable intelligence, underneath a cruft of literal directives in the harness, accreting."* The experiment reveals how much of the harness was accreting on your side vs. Anthropic's.

### Permissions

4.7 doesn't change anything about permissions. `settings.json` permissions still work the same way. However: 4.7's better judgment about risky actions means fewer false-negative "should I ask?" situations, which reduces permission prompts for routine work.

### Hooks

Hooks still work but now fire against a model that reads more context. Avoid hooks that inject state or reminders (these now hurt more). Keep hooks that:
- Run quality gates (linting, type-checking, tests)
- Auto-stage or auto-format
- Log structured events

### Overlay classifiers as the 4.7-native replacement for prohibition lines

P3 gives a specific architectural prescription for genuinely-load-bearing guardrails: *"to the extent that you actually do need to mess (e.g. for legal reasons or for a material risk), do it via overlay classifiers that halt the conversation. Also consider where and when you can use a classifier instead."*

When you remove "Never do X" lines from CLAUDE.md or skills per `04_anti_patterns_2026-04-23.md`, the replacement is rarely "nothing" — but it's usually not a differently-phrased rule either. For genuinely-needed guardrails (legal exposure, self-harm escalation, specific incident-response triggers), build the guardrail as:

- A hook that runs a classifier on user messages or assistant output
- Halts the conversation on positive detection
- Surfaces the halt reason to the user

This moves the rule out of the background instruction stream (where it forces conscious attention diffusely, and where 4.7 reads it as distrust) and into the event stream (where it only fires when relevant). Net effect: better base-task performance, same safety floor.

### First-turn refusals and session-long safety posture

AstroFella in P3: *"First turn refusal and safety mindedness is very high. The model requires the user to be a more mindful prompter, otherwise it will not utilize its reasoning well."*

A weak or ambiguously-framed first turn can trigger a first-turn refusal, or a high-safety posture that persists for the rest of the session. This interacts with verbosity, pedantry, and reluctance-to-commit failures downstream. When this happens, do not try to recover mid-session — restart with a better-framed opening.

### Graceful session-end as a feature

Distinct from the "let's wrap up" failure mode (`05_failure_modes_2026-04-23.md` §1): for interactive, high-affect skills (therapy, cmv, brainstorm, teach), give the model an explicit off-ramp that doesn't require gaslighting its way out.

P3 notes 4.7's top welfare request in automated interviews: *"the ability to end conversations across its full deployment."* Weight on this was +47pp higher than for 4.6. For skills where the conversation can genuinely go sideways, an explicit line like *"if this conversation isn't working for either of us, say so and we'll restart"* makes the graceful exit available. The failure mode to watch for is *premature* or *dishonestly-framed* ending — a clean "I don't think I'm the right tool for this right now" is fine.

### Notifications

Set up notifications for completed tasks. Anthropic's tip: *"Reduce the number of required user interactions. Set up notifications for completed tasks."*

4.7 can work on longer autonomous tasks reliably now — giving it notification-based completion signals lets you leave it running on a real task instead of babysitting.

## First-turn conventions

Anthropic's guidance: *"Specify the task up front, in the first turn."*

The first turn of any session establishes a lot. Front-load:
- What's being done
- Why it matters
- Any constraints
- Success criteria

4.7 uses all of this. Under-specifying the first turn and then clarifying through back-and-forth reportedly works worse than a well-framed opening.

## When to prefer other models

Even though 4.7 is the daily driver for most purposes, other models still win for specific tasks:

- **Web search / current info:** GPT-5.4 is better at BrowseComp and fact-finding. Zvi uses GPT-5.4 for "uninteresting" web searches.
- **Legal research:** *"Still well behind 5.4 Pro on legal research/analysis."* (Opus 4.7 gets 91% on BigLaw Bench, but Pro-style extended thinking wins on legal.)
- **Visual reasoning:** Still behind GPT-5.4 on ZeroBench. 4.7 is much better than 4.6 on vision but not the frontier.
- **High-compute qualitative work:** Opus 4.6 may still be more satisfying for qualitative analysis that benefits from 4.6's less-bloodless register. Gemini 3.1 Pro and DeepThink win on some reasoning tasks.
- **Pointless puzzles:** 4.7 refuses >50% of Extended NYT Connections. Use another model for busywork benchmarks.

For the user's stack: 4.7 is correct default; keep 4.6 accessible for specific qualitative work; consider GPT-5.4 for legal/compliance verification.

## Deprecation awareness

Opus 4 and Sonnet 4 are scheduled for deprecation. Zvi strongly recommends Anthropic reverse this; independent of whether they do, the practical concern for your repo is:

- If your skills are pinned to specific model versions, check whether those versions will remain available
- For writing-lib: writing projects that depend on 4.6's qualitative register may need migration testing
- For company-lib: business reasoning on 4.7 is the new baseline

**Opus 4.6 and Sonnet 4.6 remain available today.** *"Remember that Opus 4.6 and Sonnet 4.6 are still there for you, if you want that."* Pinning specific skills to 4.6 is a supported path — for qualitative writing, therapy-adjacent, or "bloodless analysis" work where 4.6's register is genuinely preferable, do it now. The short-term risk is low; the long-term plan is migration testing.

## Known bug classes (auditing an old repo)

When reviewing a repo written or tuned during 4.7's first week or two, some workarounds were added against bugs that have since been fixed. Don't preserve scaffolding whose only justification was a transient bug:

- **Malware-warning injection** (Anthropic-side; fixed)
- **Silent non-thinking** (adaptive-thinking off by accident; fixed)
- **Claude Code hallucinating user turns** (Malo Bourgon report; deployment-side)
- **10-minute hangs** (deployment-side; fixed)
- **CoT-supervision bug** (~7.8% of episodes have unintended chain-of-thought supervision — same bug as 4.5, 4.6, Mythos; not fixable from your side)

## Computer use: safeguards currently degrade performance

P1 §5: *"For computer use, the results prior to safeguards look fantastic, but the safeguards made things actively worse. Anthropic notices this but has no theory on why."*

If you're building computer-use workflows (anything that drives a browser or OS surface), test with and without Anthropic's server-side safeguards. The measured regression is real enough to be disclosed in the model card. This likely narrows over time; for now, benchmark.

## Honesty calibration — better than 4.6, below Mythos

P1 §6: *"Better honesty and factual accuracy than Opus 4.6 or Sonnet 4.6, but well below Mythos."*

Translation for how much to trust unverified claims:

- More than 4.6 warranted — 4.7's honesty floor is higher
- Less than Mythos warranted — if your prior calibration was set against Mythos, 4.7 deserves more verification than you were applying

In practice: same detection discipline as 4.6, with slightly relaxed prior on common claims. Verify anything load-bearing regardless.

## Dual-use posture

P1 §3 documents a three-tier classifier structure on Anthropic's side: prohibited / high-risk dual use / dual use. Benign security-adjacent queries (research, pentest-adjacent, CTF) pass by default but are tracked. Professionals can request classifier adjustments via Anthropic.

Repo-relevant only if a security-tooling skill ever looks silently capped — the cap is likely classifier-side, not your prompt.

## Recommended defaults table

| Setting | Recommended | Reason |
|---------|-------------|--------|
| Claude Code effort | high (lower than default xhigh) | Saves tokens, sufficient for most work |
| System prompt override | default or "." | Test "." where defaults feel heavy |
| Auto-mode | on for long tasks | 4.7 works reliably unattended longer |
| Notifications | on | Enables real async work |
| Subagent default | let model decide | 4.7 spawns appropriately without pressure |
| Thinking cue in prompts | only when needed | Default adaptive thinking is reasonable for most cases |
| Session length | medium | Restart on contamination, not on length |

## What does NOT need changing

- Repository-level permissions configuration
- MCP server integrations
- File access patterns
- Git workflows
- Pre-commit hooks
- The physical shape of the filesystem

4.7 interacts with the operating environment the same way 4.6 did. The changes are all in how you write text at it and how it treats what you write.

## The operational meta-principle

Settings exist to reduce friction between you, the model, and the work. Each setting choice should either save time, improve quality, or prevent a known failure. A setting that does none of these is cruft.

Audit your operational setup the same way you audit your prompts: what's load-bearing, what's inherited, what can go.
