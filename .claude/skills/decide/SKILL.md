---
name: decide
description: "Structured decision-making: criteria, trade-offs, pre-mortem. Use for \"help me decide\", \"should I\", \"I'm torn between\"."
argument-hint: "[decision to make]"
effort: high
---

The quality of the decision depends on catching the real constraints, not just the stated ones.

Read for grounding:
- `content/identity/values_and_goals.md` — to score options against what actually matters
- `content/identity/blind_spots.md` — to flag known patterns that might distort the evaluation
- `content/wisdom/principles.md` — rules the user holds themselves to; flag if an option violates one
- `content/wisdom/perspectives.md` — mental models that may reframe the decision space
- `now.md` — current state and energy may affect decision capacity
- `content/tasks/todo*.md` — the decision may relate to or create tasks
- `content/positions/` (start with `python3 .claude/tools/library_find.py topic <subject>`) and the open questions in `content/_questions_library.md` tied to this decision: their recorded views are inputs to the options, and a crux question still unanswered is worth a question session (a Learning task, or `/world_model_test Q-###`) before committing, unless the decision cannot wait

If the user named a decision with the command, start from the Framing phase. If not, ask what decision they're facing.

The phases below are a map. Skip any that aren't live for this decision; spend more time on whichever is actually doing work.

---

# Decision Making — Structured Methodology

A framework for decisions that resist easy answers: values conflicts, irreversible choices, high-uncertainty trade-offs.

## Phase 1: Framing

Before analyzing options, get the question right.

- **What is the actual decision?** Strip away framing effects. State it in the simplest terms.
- **What makes this hard?** Identify the specific tension — competing values, uncertainty, irreversibility, identity threat, social pressure.
- **What's the decision's half-life?** Some choices lock in for decades; others can be revisited in months. Calibrate effort accordingly.
- **Who else is affected?** Map stakeholders and their interests honestly.
- **What would make this decision unnecessary?** Sometimes the best move is to dissolve the question.

## Phase 2: Options generation

Expand the option space before narrowing.

- **List the obvious options** — including "do nothing" and "delay."
- **Invert:** What would you do if forced to choose the opposite of your current lean? Why?
- **Third option:** Is there a creative alternative that partially satisfies competing values?
- **Remove constraints:** If money/time/social pressure were not factors, what would you choose? Then ask which constraints are real vs. assumed.

## Phase 3: Multi-criteria analysis

For each viable option:

- **Values alignment:** Score against the user's actual values hierarchy (from `content/identity/values_and_goals.md`). Not what sounds good — what they actually prioritize when forced to choose.
- **Second-order effects:** What does this make easier or harder in the next 1–3 years?
- **Reversibility:** How hard is it to undo? Higher irreversibility demands more certainty.
- **Regret minimization:** At 80, looking back — which choice would you regret NOT taking?
- **Information value:** Could you cheaply learn more before deciding? Is there a low-cost experiment?

## Phase 4: Pre-mortem

Assume you chose Option A and it went badly.

- **What went wrong?** Generate specific failure scenarios.
- **What did you ignore?** Identify the warning signs you'd dismiss today.
- **What's the worst realistic outcome?** Not catastrophizing — the actual downside, honestly assessed.

Repeat for each serious option.

## Phase 5: Bias audit

Check for known distortions:

- **Status quo bias:** Favoring "do nothing" because it's comfortable?
- **Sunk cost:** Past investments pulling toward a suboptimal option?
- **Social desirability:** Choosing what looks good to others?
- **Loss aversion:** Overweighting what you'd lose vs. what you'd gain?
- **Anchoring:** First instinct dominating the analysis?
- **Identity protection:** Avoiding an option because it threatens self-image?

Cross-reference with `content/identity/blind_spots.md` for patterns specific to the user.

## Phase 6: Commitment test

- **Gun to your head** — what would you choose right now? (Surfaces gut information your analysis might miss.)
- **What would need to be true** for you to confidently choose each option? Can you verify any of those conditions?
- **Set a decision deadline.** Indefinite deliberation is itself a choice — usually a bad one.

## Phase 7: Decision and integration

Once decided:

- **State the decision clearly.** "I'm choosing X because Y."
- **Name what you're giving up.** Acknowledge the trade-off explicitly. Ungrieved trade-offs become regrets.
- **Define the review trigger.** When should you revisit this? What would change your mind?
- **First action.** Identify the smallest concrete step that makes the decision real.

## When to use which depth

- **Quick gut-check:** Phases 1, 6. Takes 5 minutes.
- **Standard decision:** Phases 1–4, 6–7. Takes 30 minutes.
- **Life-altering decision:** All phases, iterated. Take days if needed — but set the deadline.

---

## Repo enrichment

Decisions produce both outcomes and self-knowledge. When the decision process reaches a conclusion (Phase 7 or when the user decides), offer to capture:

- **The decision itself and its rationale** → create a file in `content/wisdom/observations/` as a decision record: what was decided, why, what was given up, review trigger. Significant life decisions deserve a paper trail.
- **Action items that follow from the decision** → add to `content/tasks/todo*.md` as Active tasks (`source: decide`)
- **Bias patterns activated during the process** → update `content/identity/blind_spots.md` if a new pattern emerged, or note increased confidence in an existing one
- **Values insights** (multi-criteria analysis often clarifies what actually matters vs. what sounds good) → update `content/identity/values_and_goals.md` if the hierarchy shifted
- **Impact on people** (if the decision affects a specific relationship) → update the relevant `content/people/` file
- **Project implications** → update the project's files, or, if the decision spawns a sustained effort, open a project folder per `content/projects/_index.md` (overview, plan, progress; under `content/projects/zz_planned/<slug>/` until work starts) with its first step as a task
- **Open loops** from the decision → add to `now.md` open loops section
- **Principles consulted or reinforced** (a principle from `content/wisdom/principles.md` that proved load-bearing, or a new rule that crystallized through the process) → update or add to `content/wisdom/principles.md`
- **Perspectives that proved useful** (a mental model that reframed the decision) → add to `content/wisdom/perspectives.md` if not already there

Ask: "Now that you've decided — want me to capture the decision and its follow-through into your files?" List what and where.
