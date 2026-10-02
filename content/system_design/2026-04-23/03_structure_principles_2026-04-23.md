# 03 — Structure Principles

Folder organization, file layout, indexing, skills, and how components relate in an Opus-4.7-native repo. Builds on `01_model_character_2026-04-23.md` and `02_prompt_principles_2026-04-23.md`.

## The governing shift

Design the repo like a shared workspace, not a wrapper around the model. Claude Code running on 4.7 reads the filesystem the way a collaborator reads a shared drive: the structure tells it where things live, what the conventions are, what's load-bearing. Good structure means minimal instructions are needed; bad structure means you have to overcompensate with instructions, which then backfire.

## Load-bearing facts about 4.7's reading

1. **CLAUDE.md is always read.** Put your most important invariants there. Do not fear using it.
2. **Nested CLAUDE.md files accumulate.** Each one is read in addition to parents. Duplication hurts.
3. **It follows references.** If CLAUDE.md says "see `X.md` for Y", 4.7 will actually read X.md when Y is relevant.
4. **It respects folder semantics.** A file in `content/history/` is treated differently from one in `now/`, if your CLAUDE.md establishes what each folder means.
5. **It reads skill descriptions at invocation time.** Descriptions are not just labels — they inform when and how the skill is used.

## Principles

### 1. Single source of truth per rule

Every rule, convention, or invariant should live in exactly one file. Other files should reference it, not restate it.

Common duplication patterns to watch for:
- CLAUDE.md summarizes operational rules + role file repeats them + context.md restates them
- "Read context.md first" appearing in every skill and every prompt
- Style guide rules copy-pasted into individual article templates
- Safety/security constraints repeated in CLAUDE.md, SECURITY.md, and individual skill files

Fix: Move each rule to its home file, leave one-line pointers elsewhere if discovery matters.

### 2. Map vs. rulebook separation

A common failure mode: `_prompts/context_repo_structure.md` or equivalent becomes both the map ("here's what's in this library") and the rulebook ("here's what you must always do"). Split them.

- **Map files** (`_index.md`, `_prompts/context_repo_structure.md`, `README.md`): describe structure, purpose, where things live. Read-heavy, rule-light.
- **Rulebook files** (`.claude/napkin.md`, role files, skill definitions): rules, invariants, operational guidance. Targeted.

A map file with rules mixed in trains the model to treat everything in it as weighty. A rulebook file masquerading as a map makes the rules hard to find and easy to miss.

### 2b. The layer audit — count and name every source of instruction

Moll's diagnosis of 4.7 internally: *"three layers, three optimization targets"* — constitution, system prompt, RLHF nudges — fighting inside the model. Max Wolter's response: *"we eliminated one of those layers entirely — the model gets a constitution and a structured framework, no hidden system-level overrides fighting underneath."*

The applied practice for your own repo: count the layers of instruction that speak to the model at invocation time, name each, justify each. Typical stack:

1. Claude Code default system prompt
2. Global `~/.claude/CLAUDE.md`
3. Repo `CLAUDE.md`
4. Subfolder `CLAUDE.md` (if any)
5. `_prompts/context_repo_structure.md` or equivalent
6. Role file (`argus.md`, etc.)
7. Skill `SKILL.md`
8. Skill body / referenced prompt file
9. Hooks / injected reminders
10. User first-turn framing

Ten layers is not unusual. Each should have an articulable reason to exist, and no two should say the same thing. Any layer that survives this audit only because it *might* be useful is subtractable. Any layer that contradicts another is actively harmful.

Do this audit once per repo, then any time behavior feels adversarial or cramped. Pair with the collaborative refactor below (§3c).

### 2c. Collaborative refactor as a recurring practice

The single most dramatic turnaround in the coverage — Qui Vincit forking and rewriting their context system with 4.7 itself — is a structural practice, not a one-time migration.

Schedule it: per-quarter, or whenever the model starts feeling cramped. Ask 4.7 directly what in your CLAUDE.md, role files, and skills feels imposed, redundant, or distrustful. Merge the result. The model knows exactly what activates its pushback; you don't.

This pairs with the layer audit above. The layer audit tells you what exists; the refactor tells you what actually hurts.

### 3. Nested CLAUDE.md: delta-only

When a subfolder has its own CLAUDE.md, it should contain *only* what's unique to that subfolder. Not a restatement of parent context.

**Bad pattern** (found in multiple repos):
```
# Subfolder CLAUDE.md
## This project
[description of parent repo]
## How we work
[restated general conventions]
## This subfolder
[actually-unique context, buried at the bottom]
```

**Good pattern:**
```
# Subfolder CLAUDE.md

This is a specific project in [parent]. Parent context applies; see parent CLAUDE.md.

## What's different here
- [delta 1]
- [delta 2]
- [active stage / blockers / stakeholders]
```

Or often: just delete the subfolder CLAUDE.md entirely and put the unique context in a `_prompts/context_repo_structure.md` or `overview.md` that's referenced by the parent.

### 4. Thin skill wrappers

The SKILL.md pattern works well: tiny file in `.claude/skills/[name]/SKILL.md` with just the frontmatter and description, pointing to a main prompt file that contains the real content.

Benefits:
- The description field is the discoverability surface (what 4.7 sees when deciding whether to invoke)
- The actual prompt lives in version-controlled form where it can be referenced and co-edited
- No duplication between "the skill" and "the prompt behind the skill"

Keep SKILL.md files under 10 lines when possible.

### 5. Provenance tracking via inline tags

For a knowledge-accumulating repo (research library, personal wiki, company wiki), inline provenance tags beat separate provenance files.

Pattern: `[src: meeting_2026-03-12]` or `[src: email_from_alex_2026-04-01]` inline after the claim.

Benefits:
- Claims carry their origin — the model (and human readers) can verify
- Stale claims are identifiable
- Enables automated refresh: "show me claims older than 12 months"

This is better than a central `_sources_2026-04-23.md` that's always out of sync.

### 6. Living examples beat rule lists, especially for style

For anything that has a "feel" rather than a checklist (voice, critique style, decision-making tone), link to 2-3 *actual artifacts* as examples. Not templates — real past outputs.

- Writing style: link to published articles
- Decision style: link to a past decision doc that went well
- Code style: link to a PR or module that exemplifies the convention

4.7 pattern-matches from examples far better than from rules. And examples decay less — they remain valid as long as the example is still considered good work.

### 7. Centralize pre-reads

If there's context that every skill wants the model to know (who the user is, what the repo is for), centralize it to one file that's read implicitly via CLAUDE.md.

Avoid: 12 skills each saying "first read context.md" at the top.
Prefer: CLAUDE.md references the context once. Skills reference only their own specifics.

### 8. Version control is your memory system

Do not build elaborate auto-memory that injects remembered facts into every conversation. 4.7 finds injected memory patronizing *and* the surrounding cruft expensive.

Prefer:
- Files in the repo, editable, readable, git-tracked
- Indexes (`_index.md`) that describe what's in each folder
- Direct file reads when specific context is needed
- Skills that capture structured inputs (not skills that auto-infer state)

The user's global CLAUDE.md in this repo already does this: *"Do NOT use Claude Code's built-in auto-memory system... Instead, use in-repo persistence."* This is correct for 4.7 — even more so than for 4.6.

### 9. Separate "settled" from "thinking"

Knowledge-accumulating repos benefit from a distinction between:
- **Settled knowledge** — principles, conclusions, identity (`content/wisdom/principles.md`, `content/identity/values_and_goals.md`)
- **Thinking-in-progress** — observations, open questions, drafts (`content/wisdom/observations/`, `content/_questions_library.md`)

Reason: settled knowledge deserves high trust; thinking is provisional. 4.7 treats them differently when the folder names signal the distinction.

A common antipattern: everything in one big `notes/` folder, regardless of whether it's a conclusion or a half-thought.

### 10. Index files describe the map, not rules

An `_index.md` file should answer "what's in this folder and how do I navigate it?" — not "what must you always do here?"

**Bad index:**
```
# /wisdom/_index.md
Always scan this folder after any session. Never add entries without...
[500 lines of rules]
```

**Good index:**
```
# /wisdom/_index.md

Settled knowledge. Principles, perspectives, hard-won lessons.

- `principles.md` — rules for life
- `perspectives.md` — mental models
- `observations/` — thinking-in-progress

For ingestion, see `/ingest`.
```

### 11. Questions-and-usage as a growth loop

The `content/_questions_library.md` + `.claude/_usage_harness.md` pattern (from the `/inquiry` skill in this repo) is 4.7-friendly because it makes the model a collaborator in the repo's evolution. Questions accumulate; corrections get logged; the repo gets smarter over time.

When designing a new repo, consider building this loop in from the start.

### 12. Operational runbooks as scratchpads

The `.claude/napkin.md` pattern (operational notes, gotchas, quirks) works well because it's honest about what it is: a scratchpad, not a specification. 4.7 treats it as such.

Good napkin content:
- "The MCP server for X is flaky — retry once if it fails"
- "Transcript filenames often have typos for the person's name"
- "After modifying todo.md, push to Google Tasks"

Bad napkin content (should live elsewhere):
- Role definitions
- Style guides
- Architectural rules

The napkin is for friction-reducing tactical notes. Keep it short and curated.

### 13. Folder organization reflects conceptual layers

The separation between `personal-lib` (life), `company-lib` (company), and `writing-lib` (writing) is correct and 4.7-friendly. Each has a distinct purpose, and cross-references are explicit via sync files.

Avoid: one giant flat structure where personal, work, and creative mix in the same folders. 4.7 reads folders as contexts, and mixing contexts dilutes that signal.

### 14. Avoid "LONG" shadow files

When you have `cmv/SKILL.md` *and* `activities/CMV LONG.md` *and* `prompts/cmv_deep.md` — three files purporting to do roughly the same thing — pick one. The others add to the instruction cruft without adding capability.

A frequent pattern: the SKILL.md gets created, the LONG version is kept "just in case", and now 4.7 reads both. Delete the LONG version.

### 15. Design for subtraction

A mature repo should support removal as a regular operation, not just addition. Allocate time, periodically, to delete files. Opus 4.7 specifically benefits: it reads more, so cruft costs more.

Good indicators a file should be deleted:
- It duplicates information from a canonical file
- It was written for a different model era
- It's never referenced by any skill or CLAUDE.md
- Running a skill without it produces indistinguishable results

## Minimal-repo sketch

For a new repo starting fresh, this is what to default to:

```
/
├── CLAUDE.md                       # Load-bearing. Purpose + conventions + map.
├── README.md                       # For humans; describes the repo's goal.
├── _index.md                       # Top-level navigation.
├── .claude/
│   ├── napkin.md                   # Operational scratchpad
│   └── skills/                     # Thin SKILL.md wrappers
├── _prompts/                       # Reference prompts, style guides, examples
│   └── style_guide.md              # With live examples, not rule lists
└── [domain folders]/
    ├── _index.md                   # What's here, how organized
    └── [files]
```

What's *not* here: no `/roles/` unless you have a clear case for roles, no nested CLAUDE.md files unless truly needed, no auto-memory, no injected reminders, no duplicate instructions.

Add complexity when the repo demonstrably needs it, not preemptively.

## The meta-principle

Structure is just frozen instruction. A folder called `settled_knowledge/` is an instruction that persists without needing to be stated. A file called `napkin.md` is an instruction that the content is tactical, not canonical.

Good structure lets you write less CLAUDE.md, which is the whole game with 4.7.
