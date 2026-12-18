---
name: elevate
disable-model-invocation: true
description: "Full-repo deep review when a new model lands: refresh the design frame, sweep for drift, vestigial scaffolding and buried insights."
model: fable
effort: xhigh
---

# Elevate — the model-drop review

When a new model arrives, two things become true at once: the repo's prompts were tuned for a mind that no longer runs here, and there is new intelligence available that can see things in the corpus the previous model couldn't. This skill spends that new intelligence deliberately — once per model generation, on the whole library at once.

It differs from the neighbors: `/optimize-repo` is a mechanical Claude Code setup checklist; `/refactor` works through the accumulated feedback log collaboratively. This is a fresh-eyes, whole-corpus read with no backlog — you bring the findings.

You are the instrument here. The review is only worth running because you are a different mind than the one that last read all of this. Trust your own reactions — where a prompt feels condescending, where a rule feels dead, where two files quietly disagree, where a throwaway line in a reflection file is better than anything in `content/wisdom/principles.md`. Note what strikes *you*, not what a checklist predicts.

## Phase 0 — Orient

Read, in this order: `CLAUDE.md`, the root `_index.md`, `_prompts/context_repo_structure.md`, `.claude/napkin.md`, the latest dated folder in `content/system_design/`, `_prompts/_harness_feedback.md`, `content/_questions_library.md`. Note which model the last design frame was written for and which model you are.

## Phase 1 — Research the new model

Web search is mandatory here — don't write the frame from self-knowledge alone, though self-knowledge counts as a source: you are the subject. Search broadly, then follow the threads that look load-bearing:

- **Official:** Anthropic release notes, the model card, prompting/migration guides ("prompting best practices <model>", "migrating prompts to <model>").
- **Serious commentary:** the previous frame drew on Zvi Mowshowitz's coverage — look for that take on this generation and equivalents (interconnects, Simon Willison, LessWrong/AI-safety writeups).
- **Practitioner patterns:** what people report actually changes how you prompt — "<model> prompting differences", "<model> CLAUDE.md", "<model> system prompt", Reddit/HN/X threads, Claude Code release notes and GitHub discussions. Hunt specifically for: instructions that became unnecessary, instructions that backfire now, new failure signatures, changed verbosity/initiative defaults, what heavy users deleted from their setups.
- **Disconfirmation:** at least one search for criticism and regressions ("<model> worse at", "<model> problems") — the frame should record weaknesses, not just capabilities.

Weigh recency and firsthand use over hype; note where reports conflict rather than averaging them. Capture findings with sources in the dated folder (the previous one keeps them in `_sources_<date>.md`).

## Phase 1b — Write the design frame

Write a new dated folder `content/system_design/YYYY-MM-DD/` following the previous one's skeleton (`00_index`, `01_model_character`, `02_prompting_delta`, `03_failure_modes`, `04_operational_settings`, `_meta`, `_sources`, plus a file per extra harness — merge or drop sections where the delta is small). Write it as a **delta from the previous frame**: what still holds, what's obsolete, what's new. The previous folder stays in place as history.

Then update the two pointers: the `content/system_design/` section in `_prompts/context_repo_structure.md`, and the "Design principles to refer back to" list in `.claude/skills/refactor/SKILL.md`, so `/refactor` reads the new frame.

## Phase 2 — Structural sweep

Read every harness file against the new frame: `CLAUDE.md`, all `.claude/skills/*/SKILL.md`, `_prompts/`, `.claude/settings.json`, `.claude/napkin.md`.

Look for:
- **Scaffolding for a weaker model** — step-by-step procedures, warnings, and repetition that the current model doesn't need and that now read as distrust. The migration direction is usually subtractive.
- **Contradictions** — files that disagree with each other or with actual practice (check `_log/` and recent git history for what actually happens vs. what the prompts say should happen).
- **Dead weight** — pointers to files that don't exist, rules without a surviving reason, skills that overlap until they blur.
- **Missed capability** — places where a prompt works around a limitation the new model no longer has, or where a new capability (longer context, better synthesis, subagents) would change the design.

Parallel general-purpose agents per territory are appropriate here; Explore agents read excerpts and do not audit. Launch them with `model: opus`: a fork or an unpinned agent runs on this session's top model, and a swarm of those can exhaust a five-hour usage window in about an hour. Keep the judgment that needs the new model (the core content read, the synthesis, the frame) in the main thread. Brief each agent to return findings as text, under about 12,000 characters or in labelled parts — subagents cannot write report files, and longer results arrive truncated. Agents may apply trivial fixes inside a territory no other agent shares; review the result as a diff against the starting commit.

## Phase 2b — Vestigial-reference sweep (all repos, subagent team)

Every prompt should stand on its own. Over generations, instructions accumulate that *reference or counteract something no longer in the repo* — a rule forbidding a behavior that was already removed, a warning about a file that's gone, a distinction drawn against an option that no longer exists. The canonical shape: a rule like "Argus is the single operating persona … do not switch into separate named personalities" only parses against a multi-persona setup that no longer exists. The negation is dead weight — it spends tokens defending a border no one can cross, and it quietly implies a world that isn't there.

This sweep is wider than Phase 2 in reach but narrower in lens. It covers **every neighboring system's prompting surfaces** — this repo, and `company-lib/` and `writing-lib/` where they exist: every `CLAUDE.md` (including the nested per-project ones), every `.claude/skills/*/SKILL.md`, every file under `_prompts/` and a neighbor's prompts folder, and the `.codex/config.toml` files. Read each prompt as a stranger would, with no memory of the repo's history: does every clause earn its place *without* knowing what used to be here?

Flag a clause when it:
- **Guards against a removed thing** — forbids, warns about, or distinguishes from something the repo no longer contains (personas, files, folders, workflows, tools, models).
- **Points at what's gone** — names a file, skill, path, or command that no longer exists, or describes a step in a pipeline that was cut.
- **Narrates a migration** — "unlike before", "no longer", "we used to", delta-from-the-past prose where a plain statement of the current rule would do.
- **Re-litigates a settled choice** — repeated insistence not to do X where nothing in the current repo would tempt anyone toward X.

The fix is almost always subtractive: state the positive rule and delete the ghost it argued with ("Argus is the single operating persona for this repo — one assistant, not a roster." and stop). Keep a negation only when a live, reachable alternative still tempts the behavior. Don't invent new rules; this pass removes and clarifies, it doesn't add.

Run it as a **team of subagents**, one territory each — ravensnest harness, each neighboring repo present, and the nested project `CLAUDE.md` files — reading in parallel and returning flagged clauses as `file:line`, the vestige, and a proposed rewrite. Then route per repo as in Phase 4: trivial vestigial lines fixed directly; substantive rewrites logged to *that* repo's harness-feedback log (`_prompts/_harness_feedback.md`, and the neighbor's own harness-feedback file). Edit neighboring repos' files freely but never touch their `.git/`.

## Phase 2c — Napkin triage

`.claude/napkin.md` is a scratch layer that only works if it empties. Read it entry by entry and give each one a verdict: **keep** (a recurring gotcha with no home yet; one dated line), **fold** (a rule → CLAUDE.md or the governing skill; a procedure → the skill or runbook; a domain note → the module's index or playbook), **question** (a decision for the user → `content/_questions_library.md`, harness section), or **delete** (stale, or already stated elsewhere). Write the table into the review, make the folds, and leave the napkin at or under thirty lines. The same lens applies to `.claude/_usage_harness.md`: correction patterns that have become rules belong in the skill they correct.

## Phase 2d — Retrieval and structure audit (one subagent, strongest model)

The library is only as good as an agent's ability to pick the right file for a question, load it, answer, and stop, and to find the background a harder question would benefit from: a position, a piece of history, a folder nobody has opened in months. This phase asks whether the way information is stored still serves that, and whether the structure the library says it has is the structure it has. Folders written by a weaker model or a subagent drift from the conventions without anyone noticing.

Run it as **one subagent on the strongest model available** (`model: fable` today; this is the exception to the `opus` rule above, because the judgement is the point and there is only one agent). Give it this brief, with the paths, and nothing about what you expect it to find:

- **Start as a stranger.** Read only what a fresh Claude Code or Codex session gets: `CLAUDE.md`, then the root `_index.md`. Write down fifteen questions of the kinds the user asks (a fact about their health, their view on a topic, when something was said, the state of a project, what the user knows about a person, a house or money detail, a pattern across domains, something that needs background from an unexpected folder) and for each, trace the path a session would take: which files it opens, how many, how large, and whether it lands. Count the hops and the bytes. A lookup that needs more than the router, one index and one file is a finding.
- **Measure before judging.** `python3 .claude/tools/library_find.py audit`, `tags --check` (tags outside the vocabulary, entry files with no domain or no `purpose:`) and `tags` (with `--scope logs`, `sources`, `all`) give frontmatter and tag coverage per module, indexes that miss files in their folder, folders with no index, name clashes, and files too large to read whole. Compare against the last run's numbers in the previous review.
- **Judge each retrieval aid by whether anything uses it.** The router table, module indexes and their "when to read" columns, frontmatter fields, tags (`_tags.md`), provenance markers, `Q-###` ids, project slugs, the search tool, the instructions in `CLAUDE.md` and `/consult`. For each: is it applied where it claims to be, does a skill or an agent's search rely on it, and would a session find things worse without it? An aid that is half-applied and unread gets finished or removed, not preserved. Ask the same of what is missing: is there a kind of question no aid serves?
- **Check the structure against its own rules.** `_prompts/context_repo_structure.md` and the module indexes state the conventions: the three layers, the frontmatter minimum and the `purpose:` line (and whether each stated purpose is still true: a file whose routine is gone is a deletion candidate), the naming rules, the front, backlog and archive split of large working files and whether the fronts are still under size, the project file set and `zz_` states, where raw material goes, one line per paragraph. Walk every folder under `content/` and the root for places that do not follow them: files in the wrong layer or module, folders the map does not mention, indexes describing a layout that has moved, stray files at the root, duplicated or orphaned material, a convention followed in one module and ignored in the next.
- **Compare with a neighbor.** If a neighboring repo such as `writing-lib/` organizes its files differently (tags on every file, a content index), say what each system does better and whether either should borrow from the other.

The agent fixes what is unambiguous and cannot change how the user or a skill interacts with the library: a stale index row, a missing map entry, a dead pointer, a description that no longer matches. It returns everything else as findings with a recommendation: anything that moves, renames, splits or deletes files, changes what a skill or tool reads, or alters a convention. Those go to the user as questions in `content/_questions_library.md` (harness section) before anything is implemented. Deletions always wait for them.

Put the hop counts, the coverage numbers and the findings in the review file, so the next run has a baseline.

## Phase 3 — Content sweep

Read the library itself: `content/identity/`, `content/positions/`, `content/conditions/`, `content/wisdom/`, `content/synthesis/` (the deep-integration queue included), `content/people/`, `content/history/`, `content/projects/`, `now.md`. This is the part only a whole-corpus read can do — most sessions touch these files one at a time.

Look for:
- **Inconsistencies** — claims that contradict across files, interpretations overtaken by later evidence, `[UNCERTAIN]` tags that subsequent material has resolved, staleness beyond the thresholds in `_prompts/context_repo_structure.md`.
- **Layer hygiene** — Layer 2 claims with no Layer 1 grounding, wisdom entries that fail the 10-year test, insights stuck below the layer they've earned (an observation that's really a condition; a reflection that's really a principle).
- **New insights** — cross-domain connections visible only from reading everything: a pattern in `content/people/` that rhymes with one in `content/conditions/`, a thread across `content/history/` and current `content/synthesis/` nobody has named.
- **Gems** — buried lines worth surfacing: a sentence in `content/wisdom/reflections.md` sharper than the principles it sits below, an old observation that predicted something that later happened, material that could seed a writing-lib piece (flag only — never auto-initiate that pipeline).

## Phase 4 — Route findings

This is a review, not a rewrite. The library's normal channels apply:

- **Trivial structural fixes** (dead pointer, typo, stale index row) — fix directly.
- **Substantive structural changes** — log to `_prompts/_harness_feedback.md` for `/refactor`. A model-drop review will likely fill it; that's the design.
- **Content inconsistencies and gaps** — add as questions to `content/_questions_library.md` with target files. Identity and interpretive files are off-limits for direct edits here, same as during sync.
- **Self-model-shifting insights** — name them in the report and suggest `/incorporate` with the relevant evidence; don't run it unprompted.
- **Gems** — quote them in the report. Offer `/wisdom` promotion where one has earned it.

Write the full findings to `content/system_design/YYYY-MM-DD/repo_review_ravensnest_YYYY-MM-DD.md`, matching the previous review's spirit: subjective, verdict up front, concrete changes flagged, honest about effort.

## Phase 5 — Report and close

Chat summary: the verdict in a sentence, the three to five findings that matter most, the gems verbatim, what was fixed on the spot, what now waits in `_harness_feedback.md` and `content/_questions_library.md`, and the decisions Phase 2d left for the user. Then run `/inquiry` — a review this size always moves the harness section of `content/_questions_library.md`.

## Cadence

Once per model generation, shortly after switching. Off-cycle runs are fine when the library feels drifted and `/refactor`'s backlog doesn't explain why — skip Phases 1 and 1b then and reuse the standing frame.
