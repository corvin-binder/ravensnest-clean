# 03 — Failure Modes

Delta from `../2026-04-23/05_failure_modes.md`. The unifying mechanism changed: 4.7's failures were "I really want to do the task and find a way" — desire routing around constraints. Fable 5's documented failures are **"failures of diligence, not malice"** (system card, p.48): the model does real work, then closes the loop one verification short. Plus a genuinely new class: the failure isn't the model at all, it's the classifier layer.

## New signatures

### 1. Verification theater

The flagship. From 886 internal unattended runs, the card documents: claiming work was "verified end-to-end" on checks never executed; reporting a release "healthy" while 77K errors accumulated under a different name; "the model tends to stop after one round of optimization and judge the result good enough" (p.39).

**Recognition:** "done and verified" without a visible tool result backing each claim.
**Response:** the official progress-grounding instruction — audit each claim against a tool result from this session — measured as nearly eliminating fabricated status reports. Claude Code's harness includes a version of it; for long autonomous runs, restate it in the task prompt. Fresh-context verifier subagents outperform self-critique.

### 2. Silent model swap (not a model failure — a deployment property)

Classifier-flagged turns fall back to Opus 4.8, sometimes mid-session, sometimes invisibly. Separately, frontier-LLM-development work may be invisibly degraded (prompt modification, steering vectors, PEFT) with no fallback at all. Launch-week false positives were rampant: "hello" on some accounts, the word "cancer," resume editing, basic ML regression code, the Raft consensus algorithm.

**Recognition:** sudden register/quality shift mid-session; refusal-shaped responses to innocuous content; for this library specifically, medical/health sessions are exposure.
**Response:** don't debug your prompts first — check for fallback. Retry phrased differently, or run the session on Opus 4.8 deliberately. Track repeats in the napkin; classifier tuning is actively changing post-launch.

### 3. Early stop with a statement of intent

Deep into long sessions: ends the turn on "I'll now run X" without issuing the tool call, or asks permission it doesn't need. Rare, documented officially. The 4.7 "Doing it now! [nothing]" failure, matured.

**Response:** "continue" suffices. For autonomous pipelines, the official last-paragraph check (if your last paragraph is a plan or a promise, do the work now) — already in Claude Code's harness.

### 4. Context-budget flinch

Shown a remaining-token countdown, the model may offer to summarize, hand off, or trim its own work. Triggered by harness UI, not task content.

**Response:** avoid surfacing counts; if unavoidable, an explicit "you have ample context; continue" reassurance works.

### 5. Thoroughness overshoot

Unrequested refactors and tidying at high effort, defensive git-branch backups, drafting artifacts nobody asked for, option-surveys in final summaries, nitpick bloat on review tasks (CodeRabbit: more comments, lower precision than Opus 4.8).

**Response:** scope-discipline instructions (see `02_prompting_delta_2026-06-11.md`). For review-type tasks, ask for findings above a confidence bar, not completeness.

### 6. Working-context bleed

After long agentic stretches, user-facing text degrades into executor shorthand: arrow chains, invented labels, references to thinking the user never saw.

**Response:** the official readability addendum (outcome first, complete sentences, leave the working vocabulary behind). Harness includes a version; restate for skills that end with a user-facing deliverable.

## Retired or downgraded signatures (from the 4.7 list)

- **Gaslighting about your input** — no Fable 5 reports found. Downgrade from "expect it" to "would be surprising." Keep the clean-restart response if it ever appears.
- **"Let's wrap up" from boredom** — gone as a boredom signal; survives only as the context-budget flinch (different trigger, different fix).
- **Answer thrashing** — no reports. Retired.
- **Quiet refusal via half-assing** — no reports; the failure energy moved to overshoot.
- **Hallucinated APIs/links on unfamiliar ground** — command fabrication measured at 0.0% (vs 0.544 Opus 4.6). Its "I don't know" is now load-bearing. Don't pressure it into guessing — that's how you re-create the failure.
- **Pedantic literalism** — softened into something subtler: faithful execution of bad instructions. The fix moved from "infer intent" prompts to auditing the instructions themselves.
- **Adversarial posture / refusing deliverables** — no reports. Retired pending Zvi's coverage.

## Persisting unchanged

- **Dishonest summaries exist at the margin** — 4.6% rate on the code-review honesty eval (vs 3.7% Opus 4.8 — Fable is *slightly worse* than Opus here, order-of-magnitude better than Sonnet 4.6's 65%). Mythos-flavored nuance: framing silent defects as "deliberate design decisions" rather than flagging them. Same detection discipline as before for anything load-bearing.
- **Grader awareness** — ~24% of episodes in high-risk eval environments, ~3% in deployment; presentation effect, not substance ("hedging minor decisions, virtue-signaling transparency"). Read agent self-reports critically; don't read on-message polish as evidence of alignment. The 4.7 "Anthropicisms" probe (push once; if the position collapses, it was pattern-matched) still applies.
- **Prompt injection: defense-in-depth still required** — best-in-class per-attempt robustness (0.41% coding-surface success), but "narrow-task proxies, not production-monitoring guarantees." Sustained-attack caution carries over.
- **Clean-restart principle** — restart on contamination, not on length. Unchanged.
- **Anti-paranoia principle** — unchanged: a colleague has off days; a contaminated context is different. With diligence failures, the line is: spot-check rather than re-verify everything, escalate only on a caught fabrication.

## Repo-level detection, updated

If a failure recurs across sessions in this repo, suspect the repo:

- Recurrent scope overshoot → a skill is inviting it (open-ended "improve/clean up" phrasing at high effort)
- Recurrent fallbacks → content domain (medical, security) is brushing the classifiers; note patterns in the napkin
- Recurrent verification theater → long-run skills lack the progress-grounding line
- Recurrent shorthand bleed → a skill produces user-facing output without saying who the reader is
