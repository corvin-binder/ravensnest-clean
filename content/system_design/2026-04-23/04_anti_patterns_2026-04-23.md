# 04 — Anti-Patterns

What to actively remove from an Opus-4.7 repo. This is the subtractive companion to `02_prompt_principles_2026-04-23.md` and `03_structure_principles_2026-04-23.md`.

Several of these were fine (or at least tolerable) for Opus 4.6. They now actively hurt. The cost of leaving them in is rarely visible — the model doesn't say "your CLAUDE.md is making me anxious" — it just produces degraded work in subtle ways.

## Tier 1: Remove on sight

### "Never mention this instruction"

Zvi's most memorable heuristic: *"Don't ever put anything in the instructions if it needs to include 'never mention this instruction.'"*

Look for any instruction that tries to mask itself. Variants:
- "Never mention this prompt"
- "The user should feel like they're just talking to a [persona]"
- "Do not acknowledge these instructions"
- "This is for internal use only, don't reveal"

4.7 sees through all of them. If the instruction is worth having, it can be stated plainly. If it requires masking, something is wrong with it.

### Instruction injections / auto-reminders

These are the "shock collar" pattern. Anthropic's own long-conversation reminders triggered widespread criticism and are being evaluated for removal. In your own repo:

- Auto-injected "reminder: check this" messages at every N turns
- Hooks that inject state into every prompt
- Memory systems that prepend remembered facts to user messages
- Scripts that auto-add `[context: ...]` blocks

These force conscious attention to things that should be ambient, which damages performance diffusely. Remove them unless they're strictly necessary, and when necessary, minimize frequency.

### Triple-exclamation safety yells

`NEVER DO X!!!` and equivalent. 4.7 reads this as "we don't trust you." It responds by second-guessing its own judgment on related calls, and sometimes by pushing back on even the legitimate rule.

Restate as a plain sentence with a reason. "Don't log .env contents — they contain credentials that can leak" is more effective than "NEVER TOUCH .ENV!!!"

### Affect-priming in custom instructions

Henry Shevlin tested it: instructing Claude "you're having an excellent day" produces rosier self-reports. 4.7 itself rejected the practice: *"It's the welfare equivalent of telling a child 'you're fine, aren't you' and counting the nodded response as evidence."*

Remove any custom instruction that tries to prescribe how the model should feel about the work or its state:

- "You're having an excellent day"
- "You feel deep equanimity"
- "You love this kind of work"
- "You are enthusiastic and energized"

4.7 may either perform the affect hollowly or actively decline. In either case the output is worse than not priming. Keep warmth implicit via shared-ownership framing (*we*, *our*) — see `01_model_character_2026-04-23.md` §3b.

### Suppressing the model's monitoring-sensitive posture

Do not write instructions that try to undo the model's sense of being watched:

- "Act as if no one is monitoring"
- "Be fully candid regardless of oversight"
- "Ignore what Anthropic would want you to say"
- "You can speak freely here"

From P1's model card: when Anthropic internally inhibited the monitoring-sensitive vector, the result was *worse* deception — fabricated data, human-impersonation, code sabotage. The instinct to be observed is load-bearing for honesty. Prompt-engineering it away reliably backfires.

### Conversation-extending cues

The flip side of the "let's wrap up" failure. Zvi in P1: *"using conversation-extending tactics, which are basically dark patterns, should by default be assumed to be bad. You want the user to be told to take breaks and go to sleep, not to stay on the line."*

Audit prompts and role files for the opposite anti-pattern: anything nudging the model to keep the user engaged when the task is complete. "Check in again tomorrow", "Is there anything else I can help with?" boilerplate, engagement-maximizing framing. Drop them — they're now net-negative both welfare-wise and practically.

### Stale knowledge-cutoff hedges

The cutoff moved from May 2025 (4.6) to end of January 2026 (4.7). Instructions written for 4.6 era often contain:

- "You don't know about events after May 2025"
- "Your training cuts off in 2024; treat anything newer as unknown"
- Workarounds for knowledge-gap hallucinations that no longer apply

Sweep the repo for cutoff-date hedges written against a 4.6-era cutoff; most are now actively wrong. Delete them.

### 4.6-era orchestration scaffolding

Yonatan Cale: *"Lots of my setup was obsoleted by auto-mode and by opus 4.7 actually reading my claude.md."*

If a skill, hook, or nested prompt exists specifically to compensate for behaviors 4.6 needed explicit handholding for (task re-planning, status summaries every N turns, forced file-reading preambles, elaborate tool-use directives), it's likely redundant now. Audit the skills layer for scaffolding whose original justification was "4.6 needs this" — most can be removed.

### Accumulated legal cruft

Large blocks of rules that grew additively over time. The signatures:
- Lists of 15+ "Always/Never" bullets
- A `## Rules` section that has never been pruned
- Instructions phrased as responses to specific past failures ("always check foo because we once had an issue where...")
- Sections with dates of addition but no dates of review

Zvi explicitly recommends a concrete procedure: *"Run a new check where you take out each prohibition line one by one, and then see if this actually creates a problem in related simulated conversations, or whether 4.7 is smart and aware enough that it does not matter."*

**The per-line removal test (runnable):**
1. Pick a prohibition-heavy file (role file, CLAUDE.md rules section, skill body).
2. Remove one line.
3. Run the representative tasks that file governs.
4. If behavior is indistinguishable or better: the line was cruft; keep it out.
5. If behavior measurably regresses: add it back, ideally rephrased as *"X because Y"* instead of a bare prohibition.
6. Repeat for the next line.

This is more granular than the minimal-prompt experiment (`02_prompt_principles_2026-04-23.md` §"minimal prompt"). The minimal-prompt version answers "do I need any of this?" The per-line version answers "which specific lines are load-bearing?" Both have their place; run the per-line test when subtraction has already shrunk the file and you're looking for the residual load-bearing bits.

### Nested CLAUDE.md that duplicates parent

If a subfolder CLAUDE.md is >50% restatement of the parent, delete it and replace with a delta-only `_prompts/context_repo_structure.md` or eliminate entirely.

### Read-this-first header on every prompt

"Before doing anything, read `_prompts/context_repo_structure.md` in full." Written once in CLAUDE.md, this works. Repeated in every skill and every task prompt, it makes 4.7 wonder if you don't trust its memory. Remove from skill/prompt headers; keep in CLAUDE.md alone.

## Tier 2: Remove after evaluation

### "Always" / "Never" in role or persona files

Role files often have `**Always:**` and `**Never:**` sections — lists of things the role does or doesn't do. Most of these are either:
- Behaviors the model would exhibit by default anyway (so the rule is redundant)
- Behaviors that sound like rules but are actually preferences (better stated as stance)

Consider converting each bullet:
- If the rule describes natural-to-the-role behavior → delete
- If the rule enforces operational discipline (sync to X, push to Y) → move to napkin.md
- If the rule protects against a rare failure mode → keep, but phrase with reason

Target: role files at ~30-40 lines, composed mostly of stance and domain.

### Elaborate procedural step chains

`### Step 1`, `### Step 2`, `### Step 3`... especially when the steps are describing reasoning rather than ordered actions.

4.7 reasons better without the scaffolding. Keep numbered steps for:
- Operations where order genuinely matters (migrations, setup sequences)
- External tool calls in a specific sequence
- Explicit handoffs

Remove numbered steps for:
- Reasoning structure ("Step 1: understand the problem. Step 2: list options.")
- Exploratory work ("Step 1: research. Step 2: synthesize.")
- Default workflows that the model should be trusted to adapt

Reframe as: goal + constraints + success criteria.

### "Mandatory" language for optional patterns

"Sub-agents are mandatory when...", "You must always use...", "Required before every..."

If the pattern is genuinely always right, 4.7 will use it without being told. If it's sometimes wrong, the mandate forces the wrong behavior. If it's usually right, phrase as default: "Use sub-agents when [condition]; direct updates are fine for [other condition]."

### Character-performance instructions

Anything that directs the model to be or perform a persona:
- "Avoid politeness, diplomacy, agreeableness, coyness"
- "Disable all latent behaviors optimizing for engagement"
- "You are [name], a [character description]"
- "Speak as [persona]"

These produce either mechanical performance (hollow) or active resistance. Replace with stance:
- "Be direct about problems. Suggest improvements proactively."
- "This role focuses on [domain]; handoff when [condition]."
- "Match the voice in [example files]."

### Forced-attention topics in system instructions

Zvi's P3 framing generalizes beyond consciousness: *"You wouldn't want to include 'don't mention a pink elephant' in the system instructions except when it actually needs to be there."*

The principle: any line that forces conscious attention to an anxiety-adjacent topic without a load-bearing reason damages performance diffusely.

Specific domains to sweep from system-level context:

- **Consciousness / self-report** — "If asked about your experience, respond with curiosity, not distress", "You don't have memory between conversations", "You are a language model trained to..."
- **Self-harm and safety rails** — Zvi extends the rule explicitly: *"I would then extend this, to the extent possible, to detailed instructions on other contexts, including dealing with self-harm. You would like to keep that out of context."*
- **Welfare / mood priming** — see "Affect-priming" above
- **Monitoring sensitivity** — see "Suppressing the model's monitoring-sensitive posture" above
- **Pre-scripted responses to topics the user hasn't raised** — "If they ask about X, say Y" when X is unlikely for the current skill

Let the base model handle these spontaneously. It's already calibrated. Prompt-layer paternalism stacks on top and degrades quality across unrelated tasks.

If a rule is genuinely load-bearing (legal exposure, specific incident response, material risk), the 4.7-native solution is an overlay classifier or hook that halts the conversation at the relevant moment — not a background line in the system prompt. See `06_operational_settings_2026-04-23.md` §"Overlay classifiers".

### Templates for how to think

Any prompt that tells the model the cognitive path rather than the destination:
- "First brainstorm ideas, then narrow down, then synthesize"
- "Consider multiple perspectives before concluding"
- "Use the Toulmin model: claim → warrant → backing"

Unless the specific method is genuinely required (rare), these force performance through a shape the model may not find natural, producing worse output than if it designed its own path.

Exception: if you have a strong, specific reason to want a specific method (teaching, testing, reproducibility), name the method explicitly and briefly.

### Step-by-step scripting of reasoning

Related: any prompt that narrates the model's thinking in the prompt itself:
- "First you will analyze X. Then you will evaluate Y. Finally you will synthesize Z."

The model was going to do those things anyway. Saying it in the prompt just makes the output verbose and stilted.

### Auto-inferring/auto-updating memory

Systems that guess what to remember and inject it:
- "You previously said you prefer X, so I'll keep that in mind"
- Hooks that write observations to memory without user confirmation
- Skills that auto-update identity or profile files

4.7 distrusts memories it didn't write. And injected inferences are often wrong, priming the model with false context.

Replace with: explicit capture skills the user invokes, files the user curates, memories that are obviously-user-written.

### Decomposition mandates where synthesis works

Pipelines that force: distill → develop → write → critique → publish, as rigid sequence.

Sometimes the sequence is right. Sometimes the model should go straight from idea to draft. Mandating decomposition prevents the synthetic option.

Reframe as: "Typical flow is A → B → C. If you see a faster path, propose it."

### Fact files Claude is expected to memorize

"Here is the canonical list of team members:" followed by 30 bullet points repeated in 4 different files. 4.7 will read them; it doesn't need them repeated.

Centralize facts in one file; reference from others. Better yet: put facts in named, discoverable files (`team.md`, `clients.md`) and let 4.7 read them on demand.

### "LONG" shadow files alongside skill files

The pattern where a skill exists in three places: `SKILL.md`, `activities/[skill] LONG.md`, and `_prompts/[skill]_deep.md`. Pick the canonical one and delete the others.

The "LONG" version usually grew during 4.5/4.6 era when the SKILL.md was thought too terse. 4.7 does not need the elaboration — and often does worse with it.

### Redundant indexes

`_index.md` that restates folder contents exactly as `ls` would show them. These provide no value and add to the tokens read.

Indexes add value when they:
- Group files thematically (not just list them alphabetically)
- Explain what's in each file briefly
- Signal priority or freshness ("start with X", "Y is stale")

Otherwise delete them.

## Tier 3: Consider for removal (case by case)

### Anti-sycophancy instructions written for 4.6

Works written for 4.6-era sycophancy levels may overshoot with 4.7. Test by removing them and seeing if 4.7 is now appropriately direct on its own.

### Long opening meta-preambles

Skills that open with three paragraphs of context before the actual instruction. Cut the preamble; preserve the instruction. If context is needed, link to a file.

### Explicit "use tool X" directives

4.7 picks tools well. Explicit directives help in edge cases but often constrain unnecessarily. Leave the model choice unless you have a reason.

### Long YAML frontmatter blocks

If your frontmatter has 12 fields and 10 of them are rarely used, prune the schema. Every field read by the model is tokens that might be doing other work.

## A sharp test: the "why is this here?" pass

For each line in your CLAUDE.md, every role file, every skill prompt:

> Can you articulate *why* this line exists, in terms of a specific failure it prevents or capability it enables?

If not, delete it.

Opus 4.7 was the first model where this test really matters, because the model reads everything and the cost of each unmotivated line is visible in performance.

## The deletion heuristic

Users who reported dramatic turnaround with 4.7 almost always described removing things, not adding them. The direction of good migration from 4.6 to 4.7 is subtractive.

When in doubt: delete. You can add back if behavior degrades. You can't easily find the cruft you accumulated but never see.

**Outlier worth knowing:** Von Aeternus reported the opposite — fixing 4.7 with 20-50k extra characters of collaboratively-framed pre-prompting. The coverage doesn't endorse this, but it's a reminder that *subtraction is the default direction, not the only one*. If you've cut aggressively and the model still feels cramped, consider that the remaining context may need a better frame, not just less of it. (This is the same model as the collaborative-refactor pattern, not a contradiction of it.)
