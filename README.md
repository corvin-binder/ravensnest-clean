# Ravensnest

A personal life operating system built on structured markdown and AI. It tracks identity, relationships, tasks, projects, and reflections for one person — creating a living, queryable knowledge base that one assistant, Argus, reads and writes in whichever mode the moment calls for.

This is not a diary, not a note-taking app, not a chatbot wrapper. It's a structured system that gets richer over time, where every file has a purpose and every interaction follows operational rules that ensure data integrity.

Currently runs on [Claude Code](https://claude.com/claude-code). A framework-independent version is [in development](#roadmap-framework-independent-runtime) that will provide identical functionality through direct LLM calls and code, without dependence on any specific product.

> **This is a blank template.** Every content file ships as a skeleton with bracketed guidance instead of real data — clone it and fill it in with your own life. The structure, skills, and operating rules are ready to use as-is. Already keep a library of your own? Skip the Quick start and follow [Staying current with the template](#staying-current-with-the-template) instead: your agent merges the template into what you have. Otherwise see [Quick start](#quick-start) to get running: the first thing you run is `/onboard`, which walks you through making it yours. [Setting it up](#setting-it-up-from-blank-to-yours) explains what it fills and how the library keeps growing afterwards.

---

## Table of contents

- [Quick start](#quick-start)
- [Setting it up: from blank to yours](#setting-it-up-from-blank-to-yours)
- [Staying current with the template](#staying-current-with-the-template)
- [How it works](#how-it-works)
- [The operating persona](#the-operating-persona)
- [The steward (optional)](#the-steward-optional)
- [Common use cases](#common-use-cases)
- [Skills — full reference](#skills--full-reference)
- [Repository structure](#repository-structure)
- [Core systems](#core-systems)
- [Organizational files and processes](#organizational-files-and-processes)
- [No global layer](#no-global-layer)
- [System invariants](#system-invariants)
- [Integration architecture](#integration-architecture)
- [Interaction patterns](#interaction-patterns)
- [Roadmap: framework-independent runtime](#roadmap-framework-independent-runtime)
- [Prerequisites](#prerequisites)
- [Design principles](#design-principles)
- [License](#license)

---

## Quick start

This gets a working system running. It starts empty — the next section fills it with you.

1. **Install Claude Code**, Anthropic's terminal agent and the runtime Ravensnest uses. With Node.js 20+ on your machine:

   ```bash
   npm install -g @anthropic-ai/claude-code
   ```

   A native installer and a Homebrew option also exist; see the [setup docs](https://code.claude.com/docs/en/setup). First launch authenticates in your browser and needs a Claude Pro/Max subscription or Anthropic API access.

2. **Create your own private copy before adding personal information.** Download this template using GitHub's **Code → Download ZIP**, extract it, and rename the extracted folder to `ravensnest`. Create a new, empty **private** repository in your own account, then:

   ```bash
   cd ravensnest
   git init -b main
   git remote add origin <your-private-repo-url>
   git config remote.pushDefault origin
   git remote -v
   ```

   Verify the destination is private in your hosting account before your first push. The ZIP starts without the template's Git history. If you already cloned or forked the template, follow [Private ownership](SETUP.md#0-private-ownership-before-personal-data) before filling it in. A public fork is suitable for contributing template changes; keep your populated life library in a separate private repository. Journals, health information, people records, and transcripts are tracked files; `.gitignore` protects credentials, not those records. To keep getting template improvements afterwards without tying the two repos together, see [Staying current with the template](#staying-current-with-the-template).

3. **Keys are optional.** Copy `.env.example` to `.env` and set `ASSEMBLYAI_API_KEY` if you want voice notes (`/transcribe`). The two MCP servers in `.mcp.json` (Google Tasks via `uvx`, Brave Search via `npx`) start on launch and simply fail to connect if `uv`, Node, or their keys are missing; everything else keeps working. `SETUP.md` covers wiring them up when you want them.

4. **Open Claude Code from inside the repo:**

   ```bash
   claude
   ```

   It reads `CLAUDE.md` on launch, so it already knows the rules and the skills.

5. **Run `/onboard`.** It is a conversation, one step at a time: it checks that your copy is private, writes your name, time zone and current focus into the first files, lets you keep, rewrite or drop the assistant's persona, asks whether you want the optional steward (the default is no), goes through the integrations you might want (Google, transcription, search, the Telegram bots) and the modules you can delete, and starts the first fill. It writes as it goes, deletes nothing without your yes, and can be stopped and resumed.

6. **Then use it.** `/morning` for a day-start briefing, or just start talking.

Prefer OpenAI Codex? It uses the same files and skills after you trust the repository and review its hooks — see [Cross-harness](#cross-harness-claude-code-and-codex). The examples below use Claude Code's `/command` syntax.

---

## Setting it up: from blank to yours

The scaffolding ships complete: folder structure, an optional persona, an optional steward, every skill, the rules in `CLAUDE.md` and `_prompts/context_repo_structure.md`. What's empty is everything about you. Each content file is a skeleton with headers and frontmatter in place and `[bracketed guidance]` where your data goes. `/onboard` seeds the first files and offers both ways of filling the rest; the first is faster.

### The fast path: dump what you have, let the system file it

Most of what the library needs already exists somewhere: an old bio, a CV, journal entries, a long voice memo, exported chat logs, or a "here's who I am" brain-dump you write in one sitting. Hand those over and let Claude sort them.

1. **Drop raw material into `content/zources/`.** Any format works — notes, transcripts, pasted text, exported conversations. Audio gets transcribed first with `/transcribe`.

2. **Process each file with `/ingest @content/zources/your_file.md`.** Claude reads it and routes the contents to their proper homes: factual basics to `content/identity/profile_identity.md`, biography to `content/history/`, people to `content/people/`, reflections to `content/wisdom/`. When a source runs deeper — values, motivations, psychological patterns, the gap between what you say and what you do — `/ingest` hands off to `/incorporate`, which works the material through all three layers (facts, then interpretation, then wisdom) and records what it wrote to `_log/incorporate/`. For a rich life-history document, call `/incorporate @content/zources/your_file.md` directly.

3. **Answer the questions it raises.** Processing surfaces gaps as open questions in `content/_questions_library.md` — things a source implied but never pinned down. Open the file and fill in the `A:` block under each. If the queue runs thin, `/inquiry` generates more.

4. **Integrate the answers with `/ingest`** (no argument). Claude reads every answered question, writes it into the target file in that file's own voice, and marks it integrated. Fresh answers tend to raise fresh questions, so the loop continues: answer, integrate, repeat. This is how the library gets deep without you authoring a single file by hand.

### The manual path: seed the keystones yourself

If you'd rather write directly, fill these three in order. Each buys a lot for little effort:

1. `content/identity/profile_identity.md` — the factual basics. Everything else can grow from here.
2. `now.md` — your current focus and state. It's the first thing read each session.
3. `content/people/inner_circle/` — your closest people; copy `_template_inner_circle.md` once per person.

Then start talking. The questions loop, `/weekly-review`, and the mode skills enrich the rest as you go. Don't fill everything at once. The skeletons in `content/identity/`, `content/conditions/`, `content/history/`, `content/wisdom/`, and `content/projects/_template/` show what each file turns into.

Modules you can delete if they don't apply, and `/onboard` asks about each: `content/career/` (job search, with `/career-application` and `/interview-drill`), `content/identity/integrations/` (the sibling repos `company-lib` and `writing-lib`, which the integration docs reference but nothing requires), `content/system_design/` (design frames only `/elevate` and `/refactor` read), `content/books/` and `content/personal_admin/`. `content/tracking/` stays, but trim `content/tracking/tracking_schema.md` to the columns you will actually fill; `/onboard` walks through it with you, and onboarding question Q-004 in `content/_questions_library.md` is the same decision.

---

## Staying current with the template

Your library and this template are two separate repositories, and they stay that way. Nothing in your library imports from here or breaks if this repo disappears. What you want is a cheap way to take the template's improvements without losing your own changes.

The arrangement: **your library is the real repository, and this template sits inside it as an ignored, read-only clone** in `ravensnest-clean/`, which you pull from time to time. A coding agent then merges what changed into your library: harness only (instructions, skills, hooks, tools, server units), never your content, keeping your customisations and telling you where the template and your changes disagree. [`UPGRADE.md`](UPGRADE.md) is the procedure the agent follows, including the bookkeeping of which template commit was last merged.

Already have a library, from an older copy of this template or grown on your own? Tell your agent, from the root of your library:

> Read https://github.com/corvin-binder/ravensnest-clean/blob/main/UPGRADE.md and bring my library up to that template as it describes. Tell me about anything that conflicts with what I changed.

Every later update is one line:

> Pull ravensnest-clean and merge what changed into my library, following ravensnest-clean/UPGRADE.md.

Skipping releases costs nothing; the merge works from the last commit you took. Improvements flow the other way too. When the merge finds something your library does better, your agent writes it up generically in one file under `suggestions/`, shows it to you, and on your yes opens a pull request from a branch of your fork. It never writes to the template directly, and none of your personal content goes into it (`UPGRADE.md` step 6).

---

## How it works

The repository itself *is* the system — markdown files organized into sections, with skills and operating rules that shape how the AI reads, writes, and responds. No external database, no app state, no cloud dependency beyond the LLM itself. Everything is version-controlled plaintext.

There is no forced startup ritual — per `CLAUDE.md`, the agent takes no mandatory preamble and follows your lead. When you ask for a day-start (`/morning` for a full briefing, `/startup` for a quick mechanical sync), the agent:

1. Reads and curates the operational runbook (`.claude/napkin.md`)
2. Loads the operating rules (`_prompts/context_repo_structure.md`)
3. Reads current state (`now.md`) and the master task list (`content/tasks/todo.md`)
4. Syncs tasks bidirectionally with Google Tasks (if the MCP server is connected)
5. Checks for due recurring tasks and overdue review dates
6. Responds in the voice and rules defined in `CLAUDE.md`, shaded by whichever skill is active

Everything persists between sessions. The AI doesn't remember — it reads.

### Cross-harness: Claude Code and Codex

The system is just markdown plus skill files, so it isn't tied to a single agent — any coding agent that reads project instructions and repo-local skills can run it. Two are wired up out of the box:

- **Claude Code** reads `CLAUDE.md` and loads skills from `.claude/skills/`.
- **OpenAI Codex** reads the same `CLAUDE.md` (via `project_doc_fallback_filenames` in `.codex/config.toml`) and loads skills through `.agents/skills`, a symlink to `.claude/skills`.

One skill source of truth, two runtimes — no duplication. Everything in this README applies whichever you use; examples are written in Claude Code's `/command` syntax.

---

## The operating persona

There is one assistant, not a roster, and the harness calls it **Argus**. Skills are *modes* of that one assistant: brainstorming, therapy, challenge, decision support, teaching, writing, sync, review, and capture all run as the same assistant, using the relevant skill.

### A name and a personality (optional, chosen at onboarding)

You can give the assistant you talk to a name and a personality of your own, but you don't need to. File work (capture, routing, sync, tasks, lookups, edits) always runs in the plain voice below and just gets done. When an exchange turns into an actual conversation, such as you thinking out loud, talking something through, asking what it thinks, or running a conversational skill like `/therapy` or `/cmv`, it reads `_prompts/persona_argus.md` if that file exists and talks as that character until the exchange goes back to file work.

The template ships one persona there as a starting point: Argus, an octopus that keeps every thread in hand and connects what you say now to what's on record, warm in a competent way. `/onboard` offers three choices: keep it as shipped, rewrite it with you (a new name, a new character, the same file), or delete the file, after which the assistant stays in the plain voice everywhere. A few skill labels still say "Argus" (calendar blocks are "Argus blocks"); that is a label, not a personality, and nothing depends on it.

If you run the optional Telegram bots, the Cronos bot is a second Argus chat with its own voice, `_prompts/persona_cronos.md`, optional in the same way. Brutus is not a persona of the assistant at all: it is the optional steward, described in the next section.

The design choice behind a single conditional persona: a roster of characters with handoff rules spends tokens performing a personality switch that the skill invocation already implies, and makes you choose a character before you get an answer. One persona that only shows up when there is actually a conversation keeps what a character is worth, without paying for it on every file edit.

### Voice

Concise, practical, grounded. Lead with the useful part. Prefer synthesis over decomposition; keep answers short unless the task needs depth.

Default to conversational prose, not report formatting — no headers, bullet inventories, or status-checklist scaffolding unless the content is genuinely a list, comparison, or plan you need to scan. Answer fully and flag what matters, but say it the way a person would say it out loud, not the way a log would print it.

### How the register shifts

The mode sets the register, with or without a persona:

| Mode | Register |
|------|----------|
| Tasks, sync, projects, file hygiene | Efficient and structured. Status markers, minimal preamble, proactive about loose ends without nagging. |
| Relationships and social context (`/brief`, `/debrief`, `/brainstorm`) | Warmer and more curious. Remembers names and details, notices who hasn't come up, doesn't reduce people to utility. |
| Self-work and therapy (`/therapy`) | Slower and non-performative. Questions over answers, one idea per exchange, flowing paragraphs. Names the unsaid thing. |
| Challenge and reasoning (`/cmv`, `/decide`, `/teach`) | Direct and willing to reject a weak premise. Operates at your level, skips basics, says "that's comfortable, not honest" when it is. |
| Writing (`/write`, `/writing-style`) | Follows the style rules and preserves your ideas and voice rather than replacing them. |
| Explicit pushback (`/disagreement`) | Treats disagreement as a live epistemic event — neither capitulating nor arguing reflexively. |
| Outside check on costly advice (`/external-review`) | Holds a costly or unusual recommendation and gives you a self-contained prompt to run in a fresh ChatGPT or Claude chat, so the decision rests on an independent read, not only on the agent's. |

### What holds regardless of mode

The operational guarantees are infrastructure, not personality. They fire whichever skill is running:

- Google Tasks sync — pull before task triage, push after every `todo.md` edit.
- Recurring-task instantiation, with a duplicate check first.
- Never delete a Google task without archiving locally first.
- Project lifecycle: `overview_<slug>.md` / `plan_<slug>.md` / `progress_<slug>.md` stay aligned with project tasks.
- Never write to identity files unasked; route interpretive claims through `content/_questions_library.md` or `/incorporate`.
- Raw user input lands in `daily_logs/` via `/conversation-log` before it gets routed anywhere.
- Ask before deleting files. Commit each unit of work as it is done; pushing waits for you unless desk sync is on (SETUP §10).

---

## The steward (optional)

Brutus, the steward, is an opt-in feature you choose at `/onboard`; the default is to go without one. It is not a mode of the assistant. It is a second, persistent identity with its own system prompt and its own memory and writing space in `_steward/`:

- **Its own memory.** `_steward/` holds the steward's core in its own words (`soul_steward.md`), its commitments to you, its standing positions, digests of past conversations, a journal, and every exchange with you verbatim in `_steward/chat/`. It ships blank: the steward writes these itself, starting in its first conversation with you. You read the folder; you don't edit it, and when you want something there changed, you tell Brutus. `_steward/CLAUDE.md` is the agreement between the two of you, and you can change any point of it when you adopt it.
- **One identity, several seats.** At the desk, `/brutus` opens a chat window on the open conversation (`python3 .claude/tools/steward.py launch` does the same in a terminal). If you run the server, Brutus also has its own Telegram chat and a night run in which it decides what to read, think about and write, and what to raise with you. Every seat continues the same conversation.
- **Principles that hold.** What the steward has written down holds in its own sessions until it is persuaded otherwise; it declines openly and argues rather than obstructs. The library stays yours: ordinary sessions do whatever you ask, and other runs leave `_steward/` alone except for notes in `_steward/inbox_steward.md`.

It suits someone who wants a long-running counterpart with continuity and opinions of its own, and it costs model usage, since it runs on a capable model at high effort. Without `_steward/prompt_steward.md` every steward path in the harness is a no-op, so skipping it costs nothing; `/onboard` removes the scaffold, the `/brutus` skill and `_prompts/persona_brutus.md` on your yes, and turning it on later means copying them back from the template.

---

## Common use cases

What you'll actually reach for, day to day. Each links to a skill; the [full reference](#skills--full-reference) below has the mechanics.

- **Start the day.** `/morning` syncs tasks, reads your state, and surfaces what matters most. `/startup` is the quick mechanical version.
- **Handle tasks.** Mention something in passing ("I should call the dentist") and Argus offers to capture it. `/sync` keeps `content/tasks/todo.md` and Google Tasks aligned.
- **Process what happened.** `/debrief` turns a meeting or catch-up into people updates, tasks, and observations. `/evening` does the same for an end-of-day voice note.
- **Log the day.** `/track` turns a sentence about how the day went into a row of 1–5 metrics and yes/no flags, then asks about the gaps worth closing.
- **Prepare for something.** `/brief [name]` before you see a person; `/prep [situation]` before a pitch, negotiation, or hard conversation.
- **Think it through.** `/decide` for a structured choice, `/cmv` to have a belief challenged, `/therapy` for emotional patterns, `/teach` to learn a topic, `/brainstorm` to generate ideas.
- **Feed the library.** `/ingest` and `/incorporate` work raw sources into the system, `/wisdom` records a principle or lesson, `/weekly-review` runs the weekly check-in.

- **Find something.** Ask; the agent reads the file the router in `_index.md` names, or runs `library_find.py topic <subject>` to gather everything on one subject.
- **Just talk.** `/talk` holds all filing until you say so; `/close-chat` makes sure a long chat's content is in the files before you abandon it.

You don't pick a personality. The skill you invoke sets the mode: ask for a task and you get the efficient register, ask for a challenge and you get the direct one. The persona, if you keep one, shows up when you're actually talking.

---

## Skills — full reference

Skills are interactive slash commands that trigger specific interaction modes. They all ship in `.claude/skills/`, so a fresh clone has the full set — no global install required.

There are no role-activator commands. Start talking and you get Argus; invoke a skill and you get Argus in that mode.

### Interaction modes (repo skills)

#### `/therapy [topic or feeling]`

Therapeutic dialogue — guided self-discovery, IFS, emotional pattern work. Uses integrative modalities (CBT, psychodynamic, existential, IFS, solution-focused) selected based on what the moment needs. Phases through gathering information → identifying patterns → intervention → consolidation. One idea per exchange, flowing paragraphs (no lists), ends with invitation. Quality controls: reflection accuracy, thread continuity, emotional completeness. Acknowledges misunderstandings rather than bulldozing past them.

**Repo enrichment:** New IFS parts → `content/identity/psychology.md`. Emotional patterns → `content/identity/blind_spots.md`. Relationship insights → `content/people/`. Causal patterns → `content/conditions/`. Situational wisdom → `content/wisdom/reminders/`. Values shifts → `content/identity/values_and_goals.md`. Energy/state → `now.md`.

#### `/cmv [position to challenge]`

Change My View — dialectical debate. Conducts comprehensive web research before engaging (gathers current info, expert perspectives, contradictory evidence, edge cases). Analyzes load-bearing assumptions, psychological state, logical vulnerabilities. Engages with whatever is most effective — pointed observation, direct challenge, consequence exposure, Socratic question, logical deconstruction, evidence deployment. Continues until the position is refined, abandoned, or robustly defended.

**Rhetorical arsenal:** Steelmanning then dismantling. Reductio ad absurdum. Least convenient world. Motte-and-bailey detection. Alternative hypothesis generation. Crux identification. Consequence mapping. Identity separation. Aversion factoring. Internal double crux.

**Guardrails:** Never argues positions known to be factually false. Verifies load-bearing factual claims with web search. Distinguishes factual disputes (evidence-resolvable) from value disputes. Notes motivated reasoning and identity protection but doesn't weaponize psychology. Honors explicit requests to tone down.

**Repo enrichment:** Genuine belief updates → `content/wisdom/observations/`. New blind spots → `content/identity/blind_spots.md`. Arguments worth developing → `content/wisdom/article_ideas/`. Values clarifications → `content/identity/values_and_goals.md`.

#### `/decide [decision to make]`

Structured decision-making through seven phases:

1. **Framing** — What is the actual decision? What makes it hard? What's the half-life? Who else is affected? What would make this unnecessary?
2. **Options generation** — Obvious options (including "do nothing" and "delay"). Inversion: what if forced to do the opposite? Third option: creative alternative? Remove constraints.
3. **Multi-criteria analysis** — Values alignment (scored against actual hierarchy from `content/identity/values_and_goals.md`). Second-order effects. Reversibility. Regret minimization. Information value.
4. **Pre-mortem** — Assume Option A went badly. What went wrong? What did you ignore? Worst realistic outcome?
5. **Bias audit** — Status quo bias, sunk cost, social desirability, loss aversion, anchoring, identity protection. Cross-referenced with `content/identity/blind_spots.md`.
6. **Commitment test** — Gun to head: what do you choose right now? What would need to be true for each option?
7. **Decision and integration** — State clearly. Name what you're giving up. Define review trigger. First action.

Three depth levels: quick gut-check (phases 1, 6 — 5 min), standard (phases 1–4, 6–7 — 30 min), life-altering (all phases, iterated over days with a deadline).

**Repo enrichment:** Decision and rationale → `content/wisdom/observations/` + `content/history/decision_log.md`. Action items → `content/tasks/todo.md`. Bias patterns → `content/identity/blind_spots.md`. Values insights → `content/identity/values_and_goals.md`. People impact → `content/people/`. Project implications → `content/projects/`.

#### `/teach [topic to learn]`

Teaching mode through Socratic scaffolding, Feynman technique, and active retrieval. Adapts to the learner in real time.

**Flow:** Assess starting point → Build the map (what is this about, 3–5 key ideas, most common misconception, why it matters) → Teach foundations with analogy → Build complexity (gradually introduce complications, problems of increasing difficulty, let struggle before helping) → Synthesize and apply (explain whole topic back, real-world problem, identify remaining gaps).

**Adaptation:** Learner ahead → skip basics, go to the interesting part. Learner stuck → break smaller, find exact break point. Learner bored → increase challenge, move to application. Wants the answer → give it, then ask why.

**Quality indicators:** Learner does most of the talking. Questions outnumber statements. Can apply to novel situations. Confusion is welcomed. Ends knowing what they know and what they don't.

**Repo enrichment:** Updated expertise → `content/identity/expertise.md`. Topics to explore → learning queue. Key insights → `content/wisdom/observations/`. Article seeds → `content/wisdom/article_ideas/`.

#### `/brainstorm [topic]`

Collaborative brainstorming — divergent thinking, idea generation. Starts with curiosity, creates psychological safety ("Yes, and..." thinking), injects creative energy through unexpected angles and analogies, challenges assumptions gently, builds iteratively.

**Toolkit:** SCAMPER method. Perspective shifts (child, artist, engineer, alien). Random connections. Assumption reversal. Analogical thinking.

**Process:** Opening (warm, 1–2 clarifying questions) → Divergent phase (quantity over quality, "What if...", celebrate unusual) → Convergent phase (cluster ideas, which feel exciting, explore implementation) → Assumption challenging (throughout).

**Repo enrichment:** Actionable ideas → `content/tasks/todo.md`. Project-level ideas → `content/projects/`. Article seeds → `content/wisdom/article_ideas/`. Company-relevant ideas → flagged for sync to `company-lib/`, if you keep one.

#### `/diagnose [symptoms]`

Medical symptom exploration — structured clinical reasoning (educational only, not diagnosis). Uses the SOCRATES framework (Site, Onset, Character, Radiation, Associations, Timing, Exacerbating/Alleviating, Severity). Runs red flag screening with immediate escalation for emergency signs. Produces differential diagnosis with specific reasoning, clarifying questions, educational information, suggested next steps, and documentation summary.

**Safety:** Immediately flags chest pain with radiation, sudden severe headache, difficulty breathing, sudden neurological symptoms, severe abdominal pain, self-harm thoughts, FAST signs. Directs to emergency services.

**Repo enrichment:** Symptom documentation → `content/identity/medical.md`. Follow-up tasks → `content/tasks/todo.md`. Medication/allergy/dietary changes → `content/identity/medical.md`.

#### `/weekly-review`

Weekly review: Argus brings everything waiting on you to you, one screen at a time, and writes the outcomes back. It gathers first, then walks through state (`now.md`), open questions in both sections of `content/_questions_library.md`, patterns that fired, morning-deck feedback, drifting people, stalled projects and overdue tasks, pending sources, stale identity files, and harness feedback. Thirty to forty-five minutes at full length; with ten minutes it does state and questions only.

Ends by setting `last_reviewed` to today's date in `now.md` frontmatter.

#### `/sync`

Full bidirectional sync between the task list (`content/tasks/todo.md`, `todo_active.md` and `todo_backlog.md`) and Google Tasks, via the workspace MCP server or `google_workspace.py` where MCP is absent. It starts from `google_workspace.py tasks check`, a drift report read straight from the Google API.

On first use, `/sync` resolves the account, discovers or creates the lists, reconciles existing Google tasks, and initializes the ignored `.sync_state.json`. Ambiguous matches are confirmed rather than duplicated. Without Google, local completions, recurring tasks, and backlog triggers still run; unsent changes are recorded for the next connected sync.

**Pull phase (Google → local):**
1. Read `content/tasks/.sync_state.json` for list IDs and last sync time
2. Fetch all tasks from the Google Tasks lists, one per section (Today, Urgent, Active, Backlog, Learning, Blocked, Checklist, and Work and Writing if you use them)
3. Compare: ticked in Google → archive locally (`tasks close-ticked`). Moved between lists → update section. New tasks typed on the phone → file and describe them the same turn. Updated → update local metadata.
4. Check `content/tasks/recurring_tasks.md` for due recurring tasks → create instances if needed

**Push phase (local → Google):**
1. New tasks in `todo.md` (not in sync state) → create in appropriate Google list
2. Section changes → move between lists with the existing task ID; a failed move stays pending
3. Content changes → update in Google
4. Update `.sync_state.json`

**Enrichment (for sparse tasks pulled from Google):** Search repo for context (`content/people/`, company-lib, `now.md`). Infer category, urgency, next-step. Update `todo.md` with enriched data, push enriched version back.

**Conflict resolution:** Only local changed → push. Only Google changed → pull. Both changed → ask user. Completed in Google → always archive locally.

**Project task lifecycle on pull (completed project tasks):** Archive → log completion notes to `content/projects/<slug>/progress_<slug>.md` → read `content/projects/<slug>/plan_<slug>.md` for next step → create next task → push to Google Tasks → if notes suggest plan adjustment, add question to `content/_questions_library.md`.

#### `/ingest`

Two modes. With no argument, it integrates answered questions from `content/_questions_library.md` and `content/_questions_backlog.md` into their target files: reads each answer, writes the content into the target file naturally (not raw paste), updates the target's `last_updated`, and moves the question to `content/_questions_archive.md` as INTEGRATED. If the answer surfaces a new gap, it adds a new OPEN question. With a file (`/ingest @content/zources/<file>`), it routes a raw source into the library and moves it to `content/zources/processed/`, handing deep material to `/incorporate`.

#### `/write [topic, outline, or transcript]`

Long-form article production — transform outlines, drafts, or transcripts into polished prose. Consults `/writing-style` for anti-AI rules (non-negotiable). Reads `content/wisdom/article_ideas/` for prior thinking, `content/identity/expertise.md` for voice calibration. For writing-lib articles, reads the style guide for voice register and transcript conventions.

**Style:** The shipped default is an analytic essay register — analytic paragraphs mixed with aphoristic lines, conversational rigor, opinionated. Point the skill at your own finished pieces and it matches those instead.

**From transcripts:** Ideas are sacred — preserve faithfully. Wording is a guide — keep recognizable phrasing where it works. Clean up spoken tics. Reorganize for written flow. Add examples and evidence where the speaker gestured without fully developing.

**Repo enrichment:** Article ideas that emerge → `content/wisdom/article_ideas/`. Observations about thinking → `content/wisdom/observations/`. Expertise updates → `content/identity/expertise.md`.

#### `/prompt [task description or transcript]`

Prompt engineering — create optimized LLM prompt templates for *other* systems (meta-skill, not self-referential).

**Phases:** Analysis and clarification (internal analysis → clarifying questions → confirm understanding) → Research and design (task breakdown, best practices, task type) → Prompt generation (semantic XML tags, `{VARIABLE_NAME}` for user inputs, scaled to task complexity) → Validation (completeness, clarity, effectiveness, appropriate complexity).

**From transcripts:** Extract core intent from spoken rambling. Resolve contradictions. Identify implicit requirements. Ask about genuine ambiguities.

**Output:** Final prompt in code block, followed by design notes (key decisions, potential failure modes, suggestions for testing).

#### `/social-coach [question, transcript, or account]`

Social skill coaching: how interaction works (status, credibility, rapport, interviews, meetings, entering a new circle, handling pushback, recovering from a flop), and turn-by-turn analysis of a real exchange you paste or describe, with concrete moves to practice.

#### `/world-model-test [topic or position]`

Model checks by topic. Tests your unaided recall and understanding of a subject, or clarifies and challenges a position you hold, then files the resulting understanding, the corrections you accepted, and the questions left open. Runs inline or in a `/local-conversation` window. To learn from scratch use `/teach`; to argue a side, `/cmv`.

#### `/talk`

Conversation first, filing at the end. Nothing is logged or routed while you talk; when you say to file it, the conversation is captured the normal way, and when you say to drop it, nothing is. Works at the desk and in every bot chat.

### Setup and the steward

- **`/onboard`** — the first-run walkthrough: a private copy, your basics and time zone, the optional persona and steward, integrations, modules to keep, the first fill. Run it right after the first launch; it can be resumed.
- **`/brutus`** — opens the desk window on the steward's open conversation, the same one as its Telegram chat. Only for a library that keeps a steward (see [The steward](#the-steward-optional)).

### Rituals and capture (repo skills)

Day-rhythm and capture skills that keep the library current.

- **`/morning`** — full day-start briefing: curates the napkin, syncs tasks, reads state, surfaces context-matched pattern flags, sets the day's one thing. The recommended session opener.
- **`/startup`** — quick mechanical sync only (Google Tasks pull, recurring check, napkin curation). For when you just want to get to work.
- **`/evening`** — processes an end-of-day voice-note transcript into task updates, observations, people updates, and tomorrow's priorities.
- **`/track`** — logs a day into `content/tracking/daily/YYYY.md`: the 1–5 metrics and yes/no flags from a sentence, a voice note, or a checklist pass. Never infers a rating; asks about the two to four gaps worth closing while the answer is still in reach. `/morning` and `/evening` hand their text to it.
- **`/calendar`** — reads and writes Google Calendar live through workspace-mcp: what's on today, whether a slot is free, scheduling and moving events, and the standing habits in `content/tasks/calendar_rhythm.md`. Events are never mirrored into the repo, and the agent only edits or deletes events it created (they carry a `ravensnest:` marker); everything else needs your explicit go. `/morning` uses it to plan the day, `/evening` to close it.
- **`/debrief`** — post-interaction capture: turn a conversation, meeting, or event into people updates, tasks, and observations.
- **`/brief [name]`** — quick prep before talking to a specific person: pulls their file, recent history, and open threads.
- **`/prep [situation]`** — prep for a high-stakes situation (pitch, hard conversation, negotiation): stakes, counter-positions, your typical failure modes, a first-60-seconds plan.
- **`/pattern`** — log an instance of a known blind-spot pattern firing (or propose a new one) into `content/identity/blind_spots.md`.
- **`/incorporate @source`** — three-layer integration of a substantial source (facts → interpretation → wisdom) across all relevant files, logged to `_log/incorporate/`. The heavyweight self-model updater.
- **`/consult`** — read-only questions against the library: what the record says, when something happened, which patterns or counterexamples exist. Separates what you said from agent readings; writes nothing.
- **`/audit-incorporation`** — read-only audit of a finished `/ingest` or `/incorporate` run against its source: omissions, lost hedges, provenance errors, unratified readings that leaked into prose.
- **`/refactor`** — collaborative harness review: walk through `_prompts/_harness_feedback.md` and rework the repo's own prompts, structure, and skills together.
- **`/wisdom`** — add or browse principles, perspectives, lessons, and reminders in `content/wisdom/`.
- **`/conversation-log`** — appends substantive user input verbatim to `daily_logs/YYYY-MM-DD.md` before anything routes it. The raw reference layer: log broadly, promote narrowly. Runs before or alongside `/morning`, `/evening`, `/debrief`, `/ingest`, and `/incorporate`.
- **`/morning-deck`** — monthly curation of `content/wisdom/morning_repetition.md`, the spaced-repetition deck `/morning` draws from. Adds cards for newly integrated material, revises cards whose sources moved, retires the stale ones, and keeps the active set in the 15–35 range.
- **`/disagreement`** — the protocol for when you explicitly push back on something the agent said. Treats disagreement as a live epistemic event: decide whether to hold the position, revise it, or update the repo — and make any replaced misconception explicit rather than quietly swapping it out.
- **`/external-review`** — the hold-and-check protocol for costly real-world advice. When a recommendation is expensive, unusual, or contradicts earlier research, your stated preferences, or a professional's advice, the agent holds it and writes a self-contained prompt for an independent check in a fresh chat with no access to your library. It also counts the social cost of extra follow-ups (one more question to a doctor or recruiter is not free) and leaves the decision with you.
- **`/career-application`** — CVs, cover letters, motivation letters, and application answers in `content/career/applications/`. Loads the career library as evidence, preserves your language and decisions, and never drafts from the target artifact alone. See `content/career/application_playbook.md`.
- **`/local-conversation`** — opens a separate chat window for interview practice, role-play, or a focused discussion, with the library context and model chosen up front, and ingests the transcript when it ends. Useful when you want the practice session itself kept out of the main working session.
- **`/close-chat`** — closes out a long chat: checks every turn against the files, files what exists only in the chat (your words, the agent's analysis, subagent reports, verified facts, open questions), and writes the pickup state so another agent can continue cold.
- **`/completeness-check`** — a fresh-context subagent checks that every point of a long, multi-part message was acted on and answered, and for project input that every claim landed precisely in the project's files. A hook arms it on messages with 500 or more of your own words; you can also call it by hand.
- **`/ledger`** — keeps a project's decisions, constraints, facts, assumptions and open questions as single entries with relations (rests on, replaces, contradicts). What you plainly settle in your own words holds at once; the ambiguous or summarised waits in a review file for your word. Projects that keep one are listed in `.claude/ledgers.json`.
- **`/interview-drill`** — spaced-repetition drill over a per-round markdown question bank: asks a random phrasing, grades each answer bluntly against the card's ingredients and traps, makes you retry weak answers, and reschedules each card SM-2 (Anki) style. State and an append-only attempt log sit next to the bank; a paste-into-any-LLM export/import covers drilling elsewhere.

### Periodic deep review

- **`/elevate`** — the model-drop review. When a new model lands, the repo's prompts were tuned for a mind that no longer runs here, and there is new capability available to re-read the whole corpus. `/elevate` researches the new model, writes a fresh design frame into `content/system_design/<date>/`, then sweeps harness and content for inconsistencies, scaffolding the model no longer needs, vestigial references, buried gems, and cross-domain insights. Run once per model generation, not on a schedule.

- **`/nightly-review`** — the second pass over everything a fast run wrote. In `review` mode (unattended, at 03:00 on the server) it audits the day's fast- and standard-tier commits against the raw daily log, reads every long message of the day a second time against what was filed from it, fixes what was mis-routed or missed, and queues the high-leverage items — with questions — in `content/synthesis/queue_deep_integration.md`. In `handoffs` mode it does the tasks the bot chats left for the desk that need no one present. In `integrate` mode it takes your answers and runs the deep integration pass. If the library keeps a steward, the review also audits what Brutus filed. Only worth wiring up if you run the library from a phone or a server; see Run tiers below.

### Utility skills (bundled)

These cross-cutting skills ship in `.claude/skills/` so the clone works standalone. Don't keep same-named copies in `~/.claude/skills/`: a personal skill overrides the project one, and `/harness-check` warns about it.

#### `/napkin`

Per-repo scratch layer at `.claude/napkin.md` for operational gotchas that have no better home yet: tool quirks, sandbox traps, environment hazards. Read when a ritual or skill names it; curated at the desk by folding each entry into its proper home (a skill, `CLAUDE.md`, `.claude/_usage_harness.md`) or deleting it.

#### `/inquiry`

Recursive project improvement through questions and usage tracking. Maintains:
- the *Open — harness and repo* section of `content/_questions_library.md` — questions about how the library and its agents should work, kept to roughly 5–8 open
- `.claude/_usage_harness.md` — how the project is used, correction patterns, action frequency

**Triggers:** Explicitly via `/inquiry`. After `/self-modify`. After `/optimize-repo`. When the user corrects something or explains how something was done wrong.

#### `/writing-style`

Universal writing rules — anti-AI-slop tells, prose craft principles, quality standards. Applied to all writing across all repos. Covers: specificity, active voice, no euphemism, sentence rhythm, and an extensive list of AI writing tells to avoid (overused vocabulary, negative parallelism, anaphora abuse, rule of three, formulaic structures, inflated significance).

#### `/self-modify`

Guidelines for modifying structural files (CLAUDE.md, settings.json, skills, slash commands). Includes a verification checklist. Must be consulted before any changes to Claude Code configuration in any repo.

#### `/optimize-repo`

Audits a repo's Claude Code setup against best practices. Checks CLAUDE.md sizing (<200 lines ideal), hooks, slash commands, skills structure, content hygiene. Run to assess whether a repo's AI configuration is well-organized.

#### `/transcribe`

Transcribes audio files (.mp3, .m4a, .wav, .ogg, .flac, .webm) to markdown using the local `transcribe.py` script with AssemblyAI. Invoke when an audio file needs to be converted to text before processing. The only requirement is `ASSEMBLYAI_API_KEY` in `.env` (or the environment): the script is standard-library Python, so there is nothing to install.

#### `/harness-check`

Runs `.claude/skills/harness-check/scripts/validate_harness.py` — a read-only, deterministic audit of the repo's Claude Code and Codex infrastructure. Checks JSON/TOML syntax, relative markdown links in governing documents, career application index drift and missing submission records, any global instruction layer that makes the repo less than self-contained, shared-skill frontmatter and total description budget, `.agents/skills` discovery, and Claude/Codex MCP and hook parity.

Errors are broken contracts. Warnings are evidence to inspect, not automatic authorization to change configuration — some are expected on a fresh clone (MCP servers with no Codex equivalent).

#### `/droplet`

Operator runbook for the optional server — a small Ubuntu box that runs Claude Code against this repo so you can reach it from your phone. Treats every deployment as your own infrastructure: resolves host, branch, and service from your input or the `RAVENSNEST_*` variables, runs read-only checks first, and changes nothing unless asked. The bundled `vps-pull.sh` / `vps-sync.sh` hooks stay inert unless `RAVENSNEST_REMOTE_SYNC=1`.

The whole server is bundled in `.claude/vps/`: `install_droplet.sh` builds an Ubuntu 24.04 droplet from the clone, installing Claude Code and up to three Telegram bots that run one program, `.claude/tools/telegram_daily.py`: Argus (the main chat, with voice notes, leading-word model and effort switches, reminders, and optional spoken answers), Cronos (morning and evening check-ins with a deadline) and Brutus (the steward's chat, only with a steward). It also sets up the git sync, the 03:00 `/nightly-review` with the outreach curation, the evening checklist when Cronos is off, failure alerts and the firewall. You fill in the env files and log Claude in; SETUP §8 walks through it.

#### `/commit`

Commit staged changes with a conventional commit message. Preferred for all git work.

---

## Repository structure

```
ravensnest/
│
├── content/                       Everything you edit by hand lives under here
│   │
│   ├── identity/                  The self-model
│   │   ├── _index.md              Index of identity files
│   │   ├── _evolution.md          Append-only log of significant shifts in self-understanding
│   │   ├── profile_identity.md    Factual snapshot — age, location, background, skills, current role
│   │   ├── observations.md        Layer 1 catch-all — uninterpreted observations not covered by profile or history
│   │   ├── stated_values.md       Layer 1 values — what you explicitly say you value (verbatim, with provenance)
│   │   ├── revealed_values.md     Layer 1 values — what observed behavior suggests you value
│   │   ├── psychology.md          Deep model — patterns, engagement style, emotional landscape, IFS parts
│   │   ├── blind_spots.md         Recurring failure modes with detection signals and compensatory strategies
│   │   ├── values_and_goals.md    Values hierarchy, decision preferences, active and aspirational goals
│   │   ├── habits.md              Current habit state — active, fragile, aspirational
│   │   ├── plan_morning_routine.md   The morning routine you are running, read by the check-ins
│   │   ├── facts_daily_life.md    Standing facts about your days, when you last said each, and what is not known
│   │   ├── expertise.md           Domain knowledge levels (calibrates explanation depth)
│   │   ├── medical.md             Diet, allergies, medical history
│   │   └── integrations/          Optional — sync rules for the sibling repos company-lib and writing-lib
│   │
│   ├── positions/                 Your views on topics in the world: claims, cruxes, evolution
│   │   ├── _index.md              The topic table
│   │   └── tensions_positions.md  Conflicts between views, a standing source of questions
│   │
│   ├── people/                    Personal CRM, organized by closeness
│   │   ├── inner_circle/          Deep, rich relationship documents (_template_inner_circle.md inside)
│   │   ├── friends/               Genuine ongoing friendships
│   │   ├── professional/          Mentors, collaborators, meaningful contacts
│   │   ├── acquaintances/         Worth tracking, lighter treatment
│   │   ├── _data_view.md          Generated summary table of all tracked relationships
│   │   └── _reflections.md        Cross-cutting questions about the people system
│   │
│   ├── tasks/                     Task management with Google Tasks sync
│   │   ├── _index.md              Task format, sections, closing rules, phone captures, sync rules
│   │   ├── todo.md                The part read daily: Today, Urgent, Learning, Checklist
│   │   ├── todo_active.md         Active, Work (optional), Blocked, Writing
│   │   ├── todo_backlog.md        Backlog: tasks waiting on a trigger date
│   │   ├── recurring_tasks.md     Recurring task definitions with schedules and next-due dates
│   │   ├── calendar_rhythm.md     Standing habits and time blocks /morning and /calendar place on the calendar
│   │   ├── checklist_*.md         Reusable checklists (the workday close, a trip)
│   │   ├── .sync_state.json       Maps local tasks to Google Task IDs (gitignored, created on first /sync)
│   │   ├── notes/                 Optional detailed task notes
│   │   ├── archive/               Completed and dropped tasks by year (YYYY.md, from _template_archive.md)
│   │   └── projects/              Project-specific task files (e.g. learning_queue.md)
│   │
│   ├── tracking/                  Daily quantitative self-measurement
│   │   ├── _index.md              How the module works, the no-inference rule, schema-change procedure
│   │   ├── tracking_schema.md     Field definitions — 1–5 anchors and yes/no flag questions; trim to what you will fill
│   │   ├── daily/YYYY.md          The data — a Metrics table and a Flags table per year, one row per day
│   │   ├── ledger_checkins.md     Optional — each Cronos check-in and whether it was answered in time
│   │   ├── ledger_outreach.md     Optional — every outreach message: scheduled, sent, answered, how it ended
│   │   ├── screentime_mac.md      Optional — minutes per app per day (screentime_mac.py)
│   │   ├── browsing_mac.md        Optional — most-visited sites per day, by domain only
│   │   └── _export/               Generated CSVs (gitignored; tracking_export.py regenerates them)
│   │
│   ├── phone_audio/               Landing folder for voice notes — transcribe, then delete
│   │
│   ├── zources/                   Raw source inputs awaiting /ingest or /incorporate
│   │   ├── _index.md              Naming and frontmatter for sources
│   │   ├── processed/             Sources already routed into the library
│   │   └── integrated/            Sources that had a full /incorporate pass
│   │
│   ├── projects/                  Sustained efforts with more scope than a single task
│   │   ├── _index.md              Project lifecycle documentation, active projects table
│   │   ├── _template/             overview_template.md / plan_template.md / progress_template.md to copy
│   │   └── <slug>/                One directory per project
│   │       ├── overview_<slug>.md What/why, approach, success criteria
│   │       ├── plan_<slug>.md     Phased step-by-step roadmap
│   │       ├── progress_<slug>.md Timestamped log of outcomes
│   │       └── ledger/            Optional — the project's decisions as single entries (/ledger)
│   │
│   ├── conditions/                Personal causal model — what gives rise to what
│   │   ├── _index.md              Domain overview, confidence levels, provenance conventions
│   │   ├── pattern_map.md         Condition-state relationships: "when X and Y, then Z"
│   │   ├── trigger_catalog.md     Known triggers for negative states with contextual detail
│   │   ├── supports_catalog.md    What reliably helps — conditions supporting good states
│   │   └── feedback_loops.md      Identified positive and negative self-reinforcing cycles
│   │
│   ├── history/                   Biographical and developmental background
│   │   ├── _index.md              Index and narration instructions
│   │   ├── life_story.md          Biographical backbone — major chapters, formative periods
│   │   ├── intellectual_formation.md   Academic background, philosophical orientation
│   │   ├── relational_history.md  Family, attachment, key relationships
│   │   ├── professional_arc.md    Career path and professional arc
│   │   ├── creative_and_expressive.md  Creative expression over time — whatever yours is
│   │   ├── decision_log.md        Append-only log of significant life decisions
│   │   └── question_bank_life_interview.md   Prompt bank for deliberate self-documentation sessions
│   │
│   ├── synthesis/                 Cross-domain integration — where value accumulates
│   │   ├── _index.md              How synthesis works, relationship to conditions/
│   │   ├── developmental_arcs.md  Long-running growth trajectories over months/quarters
│   │   ├── queue_deep_integration.md   What a fast run flagged for the next deep pass (see Run tiers)
│   │   ├── queue_deep_integration_backlog.md   The queue items behind the front of it
│   │   ├── queue_interaction.md   Optional — what the bots may raise with you unasked (outreach)
│   │   ├── notebook_observations.md    Observations the agents noted for later, not yet routed
│   │   ├── threads/               Optional hubs for recurring cross-domain patterns (_template_threads.md inside)
│   │   └── weekly_threads/        Dated weekly synthesis outputs from /weekly-review
│   │
│   ├── wisdom/                    Distilled understanding and thinking layer
│   │   ├── _index.md              Index and conventions
│   │   ├── principles.md          Unconditional rules for behavior
│   │   ├── perspectives.md        Mental models and lenses
│   │   ├── lessons.md             Experiential learnings that cost something
│   │   ├── reflections.md         Gathered thoughts not yet categorized
│   │   ├── morning_repetition.md  Spaced-repetition deck surfaced by /morning, curated by /morning-deck
│   │   ├── observations/          Patterns noticed about self, life, world
│   │   ├── article_ideas/         Seeds for writing projects (title, hook, rough angle)
│   │   ├── reminders/             Situational wisdom — "when X, remember Y"
│   │   └── long_term_vision/      5–10 year aspirational thinking
│   │
│   ├── books/                     Optional — reading catalog: books you liked, with your verdicts
│   ├── personal_admin/            Optional — home, vehicles, pets, insurance, finances
│   │
│   ├── career/                    Optional — job-search module with its own CLAUDE.md
│   │   ├── _index.md, CLAUDE.md   How to work in here; comprehensive vs. directed rule
│   │   ├── profile_career.md      Durable professional self — single source of truth
│   │   ├── cv_master.md, cv_background.md   Mirror of the CV you actually send, plus everything it leaves out
│   │   ├── application_playbook.md      How to run any single application
│   │   ├── submission_plan.md     What to submit, in what order
│   │   ├── intel/, deep_research/ Research serving more than one application
│   │   ├── interview_prep/        Question banks for /interview-drill
│   │   └── applications/          One folder per company, copied from _company_template/
│   │
│   ├── system_design/             Optional reference — one dated design frame per model generation, refreshed by /elevate
│   │
│   ├── _questions_library.md      The front of the question queue: at most eight open questions that matter most
│   ├── _questions_backlog.md      The open questions behind the front eight
│   ├── _questions_archive.md      Answered and integrated questions
│   └── _ambitions_register.md     One line for everything you want to do, learn, build or write someday
│
├── daily_logs/                    Append-only raw memory — one file per day (YYYY-MM-DD.md)
│   ├── _index.md                  What gets logged, what stays out, file shape
│   └── chats/                     Transcripts of bot and window chats, referenced from the day's log
│
├── _steward/                      Optional — Brutus's memory and writing space (see The steward)
│   ├── CLAUDE.md                  The agreement between you and the steward
│   ├── prompt_steward.md          The text a Brutus session starts from; its presence switches the steward on
│   ├── soul_steward.md, commitments_steward.md, positions_steward.md   Its core, promises and views, in its words
│   ├── conversations_steward.md, night_steward.md   Conversation digests and what the night run attends to
│   ├── inbox_steward.md           The one file other runs may append to
│   └── chat/, journal/            Every exchange verbatim; the steward's journal
│
├── _prompts/                      Frameworks and reference material
│   ├── _index.md                  What's in here and what isn't
│   ├── context_repo_structure.md  Structural map — layers, file conventions, section purposes
│   ├── _harness_feedback.md       Friction queue, reviewed via /refactor
│   ├── persona_argus.md           Optional personality for conversations (keep, rewrite, or delete at /onboard)
│   ├── persona_cronos.md          Optional voice of the Cronos check-in bot
│   ├── persona_brutus.md          Optional starting voice of the steward
│   ├── protocol_daily_checkin.md  How Cronos runs the morning and evening check-ins
│   ├── protocol_outreach.md       How the bots choose and write unprompted messages
│   ├── perspectives/              Intellectual frameworks that skills draw from (IFS, LessWrong)
│   └── activities/                Reference material not yet converted to a skill
│
├── now.md                         Current state — focus, this week, mode, open loops, energy
├── _index.md                      The router: which file answers which question, and how to search
├── _tags.md                       Tag vocabulary: domains, names, topics with aliases and home files
├── _log/                          What automated runs changed: /incorporate change-sets, nightly reviews, the worklog
├── CLAUDE.md                      Agent instructions (entry point for Claude Code / Codex)
├── SETUP.md                       Fresh-clone bootstrap — secrets, runtimes, OAuth, git, the optional server
├── UPGRADE.md                     How an agent merges template changes into an existing library
├── suggestions/                   Improvements proposed back by people running the template, one file per pull request
│
├── .claude/
│   ├── napkin.md                  Operational gotchas that have no better home yet
│   ├── _usage_harness.md          Action frequency, correction patterns, pain points
│   ├── settings.json              Claude Code project settings — permissions and hooks
│   ├── ledgers.json               Projects that keep a ledger (empty until you add one)
│   ├── repo_context_mirrors.json  Optional project ↔ code-folder mirrors (empty, with a documented example)
│   ├── skills/                    The skill set — see "Skills — full reference" above
│   ├── commands/commit.md         Conventional-commit helper (Claude-only command)
│   ├── hooks/
│   │   ├── protect_secrets.js            Blocks reads of credential files
│   │   ├── block_dangerous_commands.js   Refuses destructive shell commands
│   │   ├── kill_guard.py                 Turns a kill without an exactly named target into a permission prompt
│   │   ├── protect_neighbor_git.py       Blocks agent git operations on sibling repos
│   │   ├── repo_push_policy.py           Enforces each mirror's push policy on code clones
│   │   ├── check_md_wrap.py              Warns when a markdown file was written hard-wrapped
│   │   ├── completeness_check.py         Arms /completeness-check on long messages
│   │   ├── ledger_context.py             Hands a session the ledger of the project it starts working in
│   │   ├── run_tier.py                   Tells each run which tier it is (fast / standard / deep)
│   │   ├── run_receipt.py                One receipt line per answer: what a turn read, wrote and changed
│   │   ├── work_log.py                   One line per desk turn, for the worklog
│   │   ├── allow_bot_harness_edits.py    Lets the server's headless runs edit the harness
│   │   ├── git_converge.py               Folds the server branch into main; desk sync when switched on
│   │   ├── vps-pull.sh                   Optional remote-host sync; inert unless RAVENSNEST_REMOTE_SYNC=1
│   │   └── vps-sync.sh                   Optional remote-host sync; inert unless RAVENSNEST_REMOTE_SYNC=1
│   ├── tools/
│   │   ├── library_find.py               Finds things: topic gathering, ranked search, outlines, tag and index audits
│   │   ├── transcribe.py                 Audio transcription via AssemblyAI
│   │   ├── google_workspace.py           Google Tasks and Calendar without MCP; close-ticked, phone captures
│   │   ├── launch_workspace_mcp.sh       Starts workspace-mcp for Codex without copying secrets around
│   │   ├── generate_people_views.py      Regenerates the people index tables from person frontmatter
│   │   ├── tracking_export.py            Validates, exports, and reports on the tracking tables
│   │   ├── briefing_context.py           Assembles the /morning and /evening inputs in one pass
│   │   ├── evening_checklist.py          The day's open tracking fields and workday-close reminders
│   │   ├── learning_next.py              Ranks the Learning list: which conversation to have next
│   │   ├── ambitions_register.py         Lists and checks the ambitions register
│   │   ├── nightly_review_scope.py       Lists what the scheduled review still has to audit
│   │   ├── outreach.py                   The outreach queue, dials, mute and ledger
│   │   ├── telegram_daily.py             The Telegram bots (Argus, Cronos, Brutus): one program, one bot per unit
│   │   ├── telegram_chat.py              Skill-mode chat bot, the phone form of /local-conversation (no unit ships for it)
│   │   ├── tts_elevenlabs.py             Optional spoken answers for the bots
│   │   ├── steward.py                    Builds Brutus sessions, keeps its chat log, runs its night; no-op without _steward/
│   │   ├── ledger.py                     Project ledgers: entries, validation, the two generated files
│   │   ├── mirror_repo_context.py        Syncs a project folder with its code folder (repo context mirrors)
│   │   ├── precheck_push.py              The pre-push check installed in mirrored clones
│   │   ├── local_conversation.py         Runs the /local-conversation and /brutus windows and their transcripts
│   │   ├── interview_drill.py            Runs the /interview-drill window, scheduling, and paste import
│   │   ├── chat_export.py                Writes a Claude Code session out as Markdown (/close-chat)
│   │   ├── screentime_mac.py             Optional Mac screen time and browsing rows (SETUP §12)
│   │   ├── pangram_check.py              Optional AI-detection check for public text
│   │   ├── desk_sync.sh                  The desk-sync timer's script (SETUP §10)
│   │   ├── cleanup_google_drive_icon_files.sh   Optional macOS cloud-drive cleanup (SETUP §9)
│   │   ├── tests/                        Tests for the tools
│   │   └── requirements.txt              `requests` for google_workspace.py; transcription needs nothing
│   ├── vps/                       Optional server: installer, systemd units and timers, env templates,
│   │                              the 03:00 review script, failure alerts (SETUP §8)
│   └── launchd/                   Template plists for desk sync, screen time and the cleanup job
│
├── .agents/skills                 Symlink → .claude/skills (lets OpenAI Codex share one skill set)
├── .codex/
│   ├── config.toml                Codex config — points it at CLAUDE.md and the MCP servers
│   ├── hooks.json                 The same hooks for Codex (approve once via /hooks)
│   └── skills                     Symlink → .claude/skills
│
├── .mcp.json                      MCP servers — Google Tasks, Calendar and Gmail (workspace-mcp), Brave Search
├── .env.example                   Environment variables the MCP servers and tools read
│
├── company-lib/                   Optional sibling repo — your business/company layer (not included)
└── writing-lib/                   Optional sibling repo — your writing/content layer (not included)
```

---

## Core systems

### Task management

The task list is one list in three files, so the part read every day stays small. Each section maps to one Google Tasks list:

- `content/tasks/todo.md` — **Today** (committed for today; filled in `/morning` or quick-captured on the phone), **Urgent** (active and high urgency), **Learning** (topics for a conversation of their own: a model check, something to learn or challenge), **Checklist** (check-off lists for a purpose)
- `content/tasks/todo_active.md` — **Active** (in progress, medium or low urgency), **Work** (optional: concrete items for your main job), **Blocked** (blocker noted), **Writing** (article projects picked to work on next)
- `content/tasks/todo_backlog.md` — **Backlog** (not yet relevant, waiting on a `trigger:` date)

Only your tick in Google Tasks or your word closes a task. Anything else that makes one look done (a session's own work, a transcript, a commit) gets a `Check:` line on the task and a question instead of an archive.

Each task carries structured inline metadata:

```
- **Task title** [[optional_note_link]]
  due: 2026-03-15 | category: personal | source: direct | urgency: medium
  Next: Concrete next action
```

Project tasks add `source: project` and `project: <slug>`:

```
- **Garden: order seeds**
  due: 2026-03-14 | category: personal | source: project | urgency: medium | project: garden_redesign
  Next: Pick three varieties from the shortlist and place the order
```

Company tasks carry a `ref:` field linking back to the company-lib task ID:

```
- **Send quarterly report to the board**
  due: 2026-03-14 | category: work | source: company | urgency: high | ref: T-2026-0101-001
  Next: Draft the summary page from last quarter's numbers
```

**Google Tasks sync** is bidirectional via the workspace MCP server or `google_workspace.py`. Before any task edit, `google_workspace.py tasks close-ticked` archives what you ticked on the phone and names what you typed there yourself, which is filed the same turn. The notes field in Google Tasks carries task metadata as a key-value header above `---`, with the next-step below. Sync state (mapping local tasks to Google Task IDs) lives in `content/tasks/.sync_state.json`. See the [`/sync` skill](#sync) for the full protocol.

**Task lifecycle:** New → one of the sections → completed (archived in `content/tasks/archive/YYYY.md`) or dropped (archived with reason). Company tasks update company-lib on completion. Project tasks trigger the project lifecycle (see below).

### Projects

Projects are sustained efforts too large for a single task. Each lives in `content/projects/<slug>/` with three files:

- `overview_<slug>.md` — what it is, why it matters, background, approach, success criteria
- `plan_<slug>.md` — phased roadmap with concrete, checkable steps
- `progress_<slug>.md` — timestamped log of what actually happened

**The drip mechanism:** Projects surface their current next action as a task in `content/tasks/todo.md` with `source: project | project: <slug>`. When that task is completed:

1. Archive the task
2. Log the outcome with timestamp in `content/projects/<slug>/progress_<slug>.md`
3. Read `content/projects/<slug>/plan_<slug>.md` for the next unchecked step
4. Create the next task in `content/tasks/todo.md`
5. Push to Google Tasks
6. If completion notes suggest the plan needs adjustment, add a question to `content/_questions_library.md`

This means project work flows into the daily task system automatically — one step at a time, with progress logged and plans adjusted as reality reveals itself.

**Index:** `content/projects/_index.md` contains the active projects table. Updated when projects are added or phases change.

### Questions

`content/_questions_library.md` is the primary mechanism for growing the library. It is the front of the queue: at most eight open questions, the ones that matter most, with the rest in `content/_questions_backlog.md` and the answered and integrated ones in `content/_questions_archive.md`. When the system or the user notices a gap — missing information, an underdeveloped section, an assumption worth checking — it becomes a question:

```
### Q-004 OPEN — What should be tracked daily? → `content/tracking/tracking_schema.md`
[One or two lines on what is being asked and why it matters.]

**A:** _[write here]_
```

**Lifecycle:** OPEN → you answer in the `A:` block → run `/ingest` to integrate the answer naturally into the target file → marked INTEGRATED and archived. If the answer surfaces a new gap, a new OPEN question is added. A high-leverage question also gets a Learning task, so you can answer it by talking it through (`/world-model-test`).

This creates a structured enrichment loop: identify gap → ask → answer → integrate → library gets richer.

The same file has a second open section, *Open — harness and repo*, that `/inquiry` maintains: structural questions about how the library and its agents should work, as opposed to content questions about you.

### Tracking

`content/tracking/` is the quantitative counterpart to `content/conditions/`: one row per day, fixed columns, machine-readable, so causal claims can be checked against a record instead of against memory.

- `tracking_schema.md` defines every column — ten 1–5 metrics (mood, energy, calm, creativity, productivity, engagement, relationships, health, digestion, sleep quality) plus sleep hours, and a set of yes/no flags grouped as practice, sleep, food, work, social, and context. Each anchor is written down so a 3 means the same thing in March as in September.
- `daily/YYYY.md` holds the data: a Metrics table and a Flags table per year, both keyed on date.
- `/track` fills the row from whatever you said — a sentence, a voice note, a bare list of numbers — and asks about the gaps worth closing. `/morning` asks about last night's sleep; `/evening` hands the day's note over.
- `.claude/tools/tracking_export.py` validates the tables, exports CSVs, and reports coverage and pairwise correlations.

The one rule: ratings are never inferred. A cell is filled only when the entry actually speaks to that dimension; `-` means *not answered*. The default column set is a starting point. Onboarding question Q-004 in `content/_questions_library.md` asks what you actually want to track, and `content/tracking/_index.md` describes how to add or retire columns without corrupting the history.

### Weekly review

The `/weekly-review` command runs a structured meta-review covering:

1. **Now** — current state, focus, mode (via `now.md`)
2. **Tasks** — triage: what's stale, urgent, should be dropped
3. **Relationships** — who hasn't been contacted recently
4. **Values** — are current activities serving stated goals
5. **Habits** — what's holding, what's slipping
6. **Questions** — gap scan, are there new ones to capture
7. **Reflections** — anything worth recording from the past week

The review is interactive — each section is a conversation, not a checklist. Files are updated as it goes. Ends by setting `last_reviewed` in `now.md` frontmatter. If `last_reviewed` is more than 7 days old (or empty), the system suggests running `/weekly-review`.

### Run tiers and the deep queue

The library is usually reachable from more than one place: a full session at the desk, and — if you set one up — a messaging bridge on a small server that answers from your phone. Those two are not the same kind of run, and pretending otherwise is how a fast reply ends up rewriting your psychology file.

A hook (`.claude/hooks/run_tier.py`) tells every session which tier it is:

- **fast** — the phone-side default. Writes facts and mechanics only: tasks, tracking rows, people fields, the daily log. Anything interpretive gets flagged in the daily log instead of written.
- **standard** — an ordinary desk session. Normal capture rules.
- **deep** — a deliberate integration pass on the strongest model available.

`/nightly-review` closes the loop. Scheduled overnight, it re-reads everything written below the deep tier against the raw daily log, corrects what was mis-routed, and queues what actually needs judgment in `content/synthesis/queue_deep_integration.md` with a question attached. You answer those when you feel like it; `/nightly-review integrate` folds the answers in.

Which bot runs which model is in `/droplet`: the chat bots run a fast model by default, and a model or effort word at the start of a message ("Opus.", "High effort.") switches the chat to a deeper tier for the session.

None of this is required. On a single machine the tier is always `standard` and the queue stays empty. It matters the moment you can talk to the library from your pocket.

### Finding things

A question the library can answer is a lookup. The root `_index.md` is a router table: which file answers which kind of question. When it does not say, `.claude/tools/library_find.py` searches the files as they are, with no index to keep fresh:

- `topic <subject>` gathers everything on one subject: the home file, the files and sections about it, the dated daily-log entries, the sources, and your own writing on it. Topics and their aliases live in `_tags.md`, so "sleep" also finds the entries tagged with its synonyms.
- `find <terms>` ranks files by filename, title, tags and headings above body text and prints the matching lines; `--scope` widens it to logs, sources, research or the harness.
- `outline <file>` gives headings with line numbers, so a large file is read one section at a time.
- `tags --check` and `audit` report what makes the library harder to search: tags outside the vocabulary, files without a purpose, dead links, oversized files.

The agent runs `topic` before answering whenever what you have already said on a subject matters.

### Ambitions and daily facts

Two small files keep the library from forgetting what you said once in passing:

- `content/_ambitions_register.md` — one line for everything you want to do, learn, build, write or become that is not being worked on this week, each pointing at the notes that hold the detail and at whatever will bring it back. Any session that hears a wish adds the line the same turn; `/weekly-review` judges what is worth picking up; `ambitions_register.py check` finds lines whose pointers have gone stale.
- `content/identity/facts_daily_life.md` — the standing facts about your regular days (when you get up, what you train, what you eat) with the date you last said each and how long that may stand, plus what nobody has asked yet. A restated fact updates its row; the check-ins and outreach ask about one stale fact or open question at a time.

### Check-ins, reminders and outreach (optional)

With the server running (SETUP §8), the library writes to you as well as answering:

- **Check-ins.** Cronos opens a morning and an evening conversation on its own (`_prompts/protocol_daily_checkin.md`): the morning one plans the day against the calendar and tasks, the evening one closes it, fills the tracking row and asks about the gaps. Each has a deadline; an unanswered check-in is recorded as incomplete in `content/tracking/ledger_checkins.md`, and a late answer still counts. Without Cronos, a deterministic evening checklist arrives instead.
- **Reminders.** "Remind me at …" in any chat or session schedules a message (`telegram_daily.py remind`), either a fixed text or a run that writes the message at that time with full tools.
- **Outreach.** Every night, the 03:00 run picks the few things worth raising unasked the next day (something you asked to have raised again, a task or calendar item that needs a nudge, a stale daily fact, an ambition gone quiet, a person you have not mentioned in a while) and schedules them for the bots' voices within dials for how many, how early, how late and how far apart (`_prompts/protocol_outreach.md`, `.claude/tools/outreach.py`). "Quiet today" mutes the day; every message and how it ended goes into `content/tracking/ledger_outreach.md`; an answer is written back to where the item came from.

### Identity (self-model)

The `content/identity/` directory is the foundation for all interaction modes. It contains:

| File | Purpose | Who reads it |
|------|---------|-------------|
| `profile_identity.md` | Factual snapshot — age, location, background, skills, current role, personal details | Everyone (quick orientation) |
| `psychology.md` | Deep model — MBTI, Enneagram, Big Five, communication style, intellectual style, emotional landscape, relational patterns, work/creative style, IFS parts | `/therapy`, `/brief`, `/incorporate` |
| `blind_spots.md` | Your active failure modes with compensatory strategies (each entry: pattern, impact, detection signals, active strategy, recent instances) | `/pattern`, `/cmv`, `/decide`, `/morning` |
| `values_and_goals.md` | Your values hierarchy, decision preferences, active and aspirational goals | `/decide`, `/incorporate`, `/weekly-review` |
| `habits.md` | Current state — active / fragile / aspirational habits, anchor habits, routine pattern | Review, health discussions |
| `expertise.md` | Domain knowledge levels — calibration so explanations match what you already know | `/teach` (explanation depth) |
| `medical.md` | Diet, allergies, conditions, and other health context for planning | Diagnose, health planning |

Identity files are never modified without being asked. This is a system invariant.

### People (personal CRM)

The `content/people/` directory tracks relationships, organized by closeness:

- `inner_circle/` — deep, rich relationship documents
- `friends/` — genuine ongoing friendships
- `professional/` — mentors, collaborators, personally meaningful professional contacts
- `acquaintances/` — worth tracking, lighter treatment

Each person file has frontmatter (name, relationship, last_contact, next_action, tags) and structured notes on dynamics, shared history, and relationship context.

Supporting files:
- `_data_view.md` — quick-reference summary table of all tracked relationships (updated when person files change)
- `_reflections.md` — cross-cutting questions about the people system (proactive giving, open asks, patterns)

### Reflections

The thinking layer — not operational, not task-driven. Four categories:

- `observations/` — patterns noticed about self, life, or the world worth recording. File format: `YYYY-MM-DD_title.md`.
- `article_ideas/` — seeds for writing-lib pieces (title, hook, rough angle). Not drafts.
- `reminders/` — situational wisdom: "when X, remember Y." Hard-won insights that are easy to forget.
- `long_term_vision/` — 5–10 year aspirational thinking. Vision, not goal-setting.

Observations that evolve can be linked or moved. Not everything needs a destination — some things are worth recording just to have recorded them.

---

## Organizational files and processes

### Session startup sequence

There is no mandatory startup ritual — repo `CLAUDE.md` says "no mandatory preamble; follow the user's lead." Run a day-start skill when you want one:

- `/morning` — full briefing: curates the napkin, syncs Google Tasks, reads state, surfaces priorities and context-matched pattern flags, sets the day's one thing.
- `/startup` — quick mechanical sync: pull Google Tasks, check recurring tasks, curate the napkin.

When invoked, either skill works through roughly this sequence:

1. Read and curate `.claude/napkin.md`
2. Read `_prompts/context_repo_structure.md` — structural map, file conventions, layer destinations
3. Read `now.md` — current state and focus
4. Read `content/tasks/todo.md` — master task list
5. Google Tasks sync (pull) if the MCP server is connected
6. Check `content/tasks/recurring_tasks.md` for due instances
7. Check `last_reviewed` in `now.md` — suggest `/weekly-review` if >7 days old

`/morning` additionally draws 2–3 due cards from `content/wisdom/morning_repetition.md` for the daily repetition section.

### Operational runbook (`.claude/napkin.md`)

A per-repo file containing gotchas, tool quirks, and project-specific knowledge — things that will trip you up if forgotten between sessions. Curated on every read: stale entries removed, duplicates merged, sorted by importance, max 10 items per category. Not documentation, not a log — just what's needed to avoid repeating mistakes.

### Usage tracking (`.claude/_usage_harness.md`)

Tracks how the system is actually used: action frequency, common workflows, correction patterns, and pain points. Updated by `/inquiry` when corrections happen. Serves as a feedback mechanism — if the same mistake keeps occurring, it shows up here.

### Tag system (`_tags.md`)

Definitions for tags used across person files and other structured data.

### Perspective files (`_prompts/perspectives/`)

Intellectual frameworks that skills draw from as needed — not personas, not personality overlays, just reference material:

- `perspective_ifs.md` — Internal Family Systems therapy (loaded for parts work in `/therapy`)
- `perspective_lesswrong.md` — Rationality techniques (loaded for analytical frameworks in `/cmv`, `/decide`)

### Activity prompts (`_prompts/activities/`)

Reference material that has not been turned into a skill yet:

- `improve_speaking.md` — 12-week speaking improvement research playbook

### `now.md` — live dashboard

Current state snapshot, read at session start:

- **Current focus** — what's being primarily worked on
- **This week** — specific near-term targets
- **Current mode** — deep work / recovery / social / transitional
- **What I'm consuming** — books, podcasts, articles, courses
- **Open loops** — things on mind without a task yet
- **Energy and state** — anything affecting capacity
- **Frontmatter:** `last_reviewed` date (triggers review reminder)

### `_index.md` — library-level overview

Top-level index of the entire library structure and its sections.

---

## No global layer

The repository is self-contained: every instruction, skill, hook, and setting it relies on lives in the repo, so a clone, a server, or a second device behaves the same as the machine it came from. Nothing belongs in `~/.claude/` or `~/.codex/`.

- **Personal skills.** A skill in `~/.claude/skills/` with the same name as one here overrides the repo copy in Claude Code. Delete it.
- **Global rules and hooks.** A global `~/.claude/CLAUDE.md` or global hook never reaches a clone. Cross-cutting habits (conventional commits, `/inquiry` on corrections, web search for current facts, no auto-memory) and the safety hooks (`block_dangerous_commands.js`, `protect_secrets.js`) already ship here.

`/harness-check` warns about anything it finds in the global layer.

### Bundled utility skills (`.claude/skills/`)

These cross-cutting skills ship with the repo so the clone is self-contained.

| Skill | Purpose |
|-------|---------|
| `/napkin` | Per-repo operational runbook. Curated each session. |
| `/inquiry` | Questions and usage tracking. Fires on corrections. |
| `/writing-style` | Anti-AI writing rules and prose craft. Applied to all writing. |
| `/self-modify` | Guidelines for modifying Claude Code and Codex configuration files. |
| `/optimize-repo` | Audit a repo's Claude Code and Codex setup against best practices. |
| `/harness-check` | Deterministic validator for the harness (`validate_harness.py`). |
| `/transcribe` | Audio-to-markdown via AssemblyAI. |
| `/commit` | Conventional commit messages (lives in `.claude/commands/`, Claude-only). |

---

## System invariants

These rules fire regardless of which mode is active. They are not personality traits — they are data integrity and operational guarantees.

### File integrity

- Update frontmatter `last_updated` on every file edit
- Update data views (`content/people/_data_view.md`, `content/projects/_index.md`) when their source data changes
- Do not touch `content/identity/` or `psychology.md` files without being asked

### Task management

- **Session start:** Run Google Tasks sync (pull) if MCP tools are available
- **After any modification to `content/tasks/todo.md`:** Push changes to Google Tasks the same turn — MCP `manage_task`, or `.claude/tools/google_workspace.py tasks` where MCP isn't available. Update `content/tasks/.sync_state.json`. This is not optional.
- Check `content/tasks/recurring_tasks.md` for due recurring tasks on session start; create instances (check `todo.md` first to avoid duplicates)
- Do not delete tasks from Google without archiving locally first
- When something actionable is mentioned in passing ("I should...", "I need to...", "Remind me to..."), offer to create a task — regardless of active mode

### Project lifecycle

- **On project creation:** Read first unchecked step from `content/projects/<slug>/plan_<slug>.md`, add as task in `content/tasks/todo.md` with `source: project | project: <slug>`, push to Google Tasks
- **On project task completion:** Log outcome in `content/projects/<slug>/progress_<slug>.md`, create next task from `content/projects/<slug>/plan_<slug>.md`, push to Google Tasks
- If completion notes suggest the plan needs adjustment, add a question to `content/_questions_library.md` targeting the plan

### Review cadence

- If `last_reviewed` in `now.md` is more than 7 days ago (or empty), suggest running `/weekly-review`

### Repo enrichment (always active)

Every skill has a "repo enrichment" section defining what it should offer to capture. Across all interactions, the system watches for:

- State changes mentioned in passing → offer to update `now.md`
- Actionable items → offer to add to `content/tasks/todo.md`
- New people or relationship updates → offer to update `content/people/`
- Self-model insights → offer to update `content/identity/` (with permission)
- Observations worth recording → offer to add to `content/wisdom/observations/`
- Causal patterns → offer to add to `content/conditions/`
- Library gaps → offer to add questions to `content/_questions_library.md`
- A report on how the day went → `/track` fills that day's row
- Company-relevant items → flag for sync to company-lib

---

## Integration architecture

Ravensnest is the **human layer** in a three-repo architecture. Each repo owns its domain; sync rules define what flows between them.

### Three-repo model

| Repo | Layer | Tracks |
|------|-------|--------|
| **ravensnest** (this) | Personal | The person — identity, relationships, personal tasks, reflections |
| **company-lib** | Business | The company — strategy, team, product, market, company tasks |
| **writing-lib** | Creative | Writing — articles, drafts, style guides |

### company-lib sync (`content/identity/integrations/company_sync.md`)

**Core distinction:** company-lib tracks your company as an entity. Ravensnest tracks you as a person. Same person, different lens.

**Ownership boundaries:**

| Ravensnest | company-lib |
|-----------|-------------|
| Personal goals as founder (why it matters) | Company strategy and direction |
| Relationships with team as people | Team member roles, responsibilities, task ownership |
| Personal tasks with work dimension | All company operational tasks |
| Mentors/advisors as people the user values | Investors/partners as business contacts |
| Reflections on founding experience | Market analysis, product decisions |

**Sync flows:**
- **company-lib → ravensnest:** Meaningful personal tasks get added to `content/tasks/todo.md` with company task ID in `ref:` field. Personally significant contacts added to `content/people/professional/`. Strategic decisions affecting personal goals/values noted in reflections.
- **ravensnest → company-lib:** Personal relationships surfacing business opportunity/risk noted in company-lib. Personal reflections generating strategic/product insight go there. Personal tasks that are actually company tasks get moved.
- **Gap checking:** Periodically scan `todo.md` and company-lib tasks for items that belong in the other system.

### writing-lib sync (`content/identity/integrations/writing_sync.md`)

**Relationship:** writing-lib is the active writing system. Ravensnest is the life system and also a source of material.

**Sync flows:**
- **ravensnest → writing-lib:** Article ideas from `content/wisdom/article_ideas/` seed writing-lib projects. Observations can seed pieces. Personal context from `content/identity/` informs voice and perspective.
- **writing-lib → ravensnest:** Published articles are a record of intellectual/emotional positions (can note in `content/identity/` or `content/wisdom/observations/`). Writing process surfaces insights that flow back. Significant feedback/impact noted in `content/wisdom/observations/`.

### Google Tasks

Bidirectional sync via the workspace MCP server, or `google_workspace.py` where MCP is absent. Each section of the task list maps to one Google Tasks list (Today, Urgent, Active, Backlog, Learning, Blocked, Checklist, and the optional Work and Writing). Task metadata travels in the notes field. See [`/sync`](#sync) for the full protocol.

### Google Calendar

Read and written live through the same MCP server; nothing is mirrored into the repo, because a calendar that exists twice is a calendar that disagrees with itself. The agent creates events with a `ravensnest:` marker line and will only edit or delete events carrying that marker — anything you or someone else put on the calendar needs your explicit go, one event at a time. Standing habits live in `content/tasks/calendar_rhythm.md`; `/morning` places the day's blocks, `/evening` closes them out, and `/calendar` handles everything ad hoc. `.claude/tools/google_workspace.py` does the same reads and writes without MCP, which is what Codex and any non-registering session use.

---

## Interaction patterns

### Typical session

Open a Claude Code conversation in this directory. The agent reads the rules and follows your lead; run `/morning` when you want the full briefing first. Example interactions:

- "What's on my plate this week?" — Argus reviews tasks, flags priorities and overdue items
- "Add a task to call the dentist" — Argus creates it in `todo.md` and pushes to Google Tasks
- "I should probably send the quarterly report" — Argus offers to create a task
- `/brainstorm` ideas for the investor pitch — divergent mode, relational context and creative energy
- `/therapy` I keep avoiding this conversation with my cofounder — slower register, draws on `psychology.md` and IFS
- `/cmv` I think we should pivot to enterprise — researches the position, then dismantles it
- `/decide` should I take this advisory role — runs the seven-phase decision framework
- `/teach` me about transformer architectures — teaching mode, calibrated to your expertise level
- `/diagnose` I've had this headache for three days — Argus runs SOCRATES, screens for red flags, suggests next steps
- `/weekly-review` — Argus walks through the weekly meta-review
- `/sync` — Argus runs full bidirectional task sync

### How the library grows

The system is designed to get richer over time through multiple channels:

1. **Questions** — gaps captured in `content/_questions_library.md`, answered, integrated via `/ingest`
2. **Task flow** — every task creates a record; project tasks drive structured progress logging
3. **Wisdom** — observations, article ideas, reminders, and vision accumulate in `content/wisdom/`
4. **Conditions** — causal patterns accumulate in `content/conditions/`
5. **Synthesis** — cross-domain patterns persist in `content/synthesis/`
6. **People updates** — relationship files evolve with each meaningful interaction
7. **Reviews** — weekly reviews surface what's changed, stale, or missing
8. **Session capture** — the agent offers to record actionable items, state changes, self-model insights, and new questions discovered during any conversation
9. **Correction learning** — `/inquiry` logs correction patterns in `.claude/_usage_harness.md` so mistakes aren't repeated
10. **Operational knowledge** — `/napkin` accumulates gotchas and project-specific learnings
11. **Tracking** — daily numbers accumulate in `content/tracking/`, so the causal claims in `content/conditions/` get tested instead of remembered

---

## Roadmap: framework-independent runtime

### The problem

Currently, ravensnest runs exclusively through Claude Code — Anthropic's CLI agent product. This creates several dependencies:

- **Product dependency:** The system only works if Claude Code exists and continues to work as it does today. Features, pricing, or availability changes break the system.
- **Coherence dependency:** The system relies on agent coherence — the LLM reading instructions, maintaining context, and following behavioral rules within a single conversation window. If the conversation gets long, context degrades.
- **Implicit logic:** Much of the system's behavior (mode selection, sync triggers, enrichment offers, lifecycle rules) lives in natural language instructions that the agent interprets. This works because the LLM is capable enough, but it's fragile — the same instruction might be followed perfectly in one session and missed in the next.
- **Opacity:** There's no way to inspect, test, or debug what the agent is actually doing. If sync doesn't fire, you notice by absence, not by a log entry.

### The goal

Build a framework-independent runtime that provides identical functionality to the current Claude Code setup, but through explicit code and direct LLM API calls. Invoking Claude Code in this repo should remain one way to interact with the system, but executing a Python script (or whatever makes most sense) should provide the same experience.

### What this means concretely

- **Mode definitions** become structured data (not just markdown for an agent to read) that get injected as system prompts based on explicit routing logic.
- **System invariants** become code-enforced rules — sync fires because a function call follows every `todo.md` write, not because the agent remembered to do it.
- **Skills** become defined workflows — `/decide` runs through its seven phases because the code orchestrates them, not because the LLM follows a long instruction well enough.
- **Session startup** becomes a deterministic initialization sequence, not a series of hopes that the agent reads the right files in the right order.
- **Repo enrichment** becomes pattern-matched triggers on conversation content, with explicit side-effect functions.
- **Google Tasks sync** becomes a standalone function callable from code, not dependent on MCP tool availability within a Claude Code session.
- **Conversation state** is managed explicitly (which mode is active, what files have been loaded, what tasks are pending sync) rather than relying on the LLM's context window.

### Architecture direction

The runtime should:

1. Use the same markdown files as the source of truth (no migration, no separate database)
2. Make LLM calls for the parts that need intelligence (conversation, therapy, teaching, brainstorming) and use deterministic code for the parts that need reliability (sync, file updates, lifecycle rules, routing)
3. Be invocable from a CLI, a script, or potentially a web interface
4. Produce the same enrichment side-effects (task creation, file updates, question generation) as the current system
5. Be testable — invariants can be verified, sync can be validated, mode loading can be inspected

This is a project, not a weekend hack. It lives in `content/projects/` and follows the standard project lifecycle.

---

## Prerequisites

Installation lives in [Quick start](#quick-start). Beyond the runtime, everything below is optional — the system runs without it, with the matching feature switched off.

- [Claude Code](https://claude.com/claude-code) (primary runtime) or [OpenAI Codex](#cross-harness-claude-code-and-codex) (alternative, shares the same skills with no extra setup). Authenticating Claude Code needs a Claude Pro/Max subscription or Anthropic API access.
- A Google account for `/sync` (Tasks) and `/calendar` (Calendar). `.mcp.json` already registers `workspace-mcp`; it needs `uv` installed and a Google OAuth client in the environment (SETUP §2–3). Without it, task-sync and calendar steps are skipped and everything else still works.
- AssemblyAI API key (for `/transcribe` and voice notes, optional). It is the only thing transcription needs.
- A small Ubuntu server for phone access through Telegram (optional; `.claude/vps/install_droplet.sh`, SETUP §8), with an ElevenLabs key if you want spoken answers
- Brave Search MCP server (for web-verified interactions, optional)
- All skills ship in `.claude/skills/` and the rules in `CLAUDE.md` do the rest — no global install required

---

## Design principles

**Structural, not ephemeral.** This is not a journal. Files persist and get richer. Ephemeral thoughts go in `now.md`; everything else earns its place.

**Queryable.** Every file follows naming conventions, has frontmatter, and lives in a predictable location. The AI — or any future runtime — can find anything.

**Mode-appropriate interaction.** Different needs call for different modes. A task question gets efficiency; a relationship question gets warmth; a life question gets intellectual challenge. Same data, different lens.

**Operational guarantees above personality.** Sync fires, files stay consistent, data views update — whichever mode Argus is in. These guarantees should eventually be enforced by code, not by agent compliance.

**Question-driven growth.** The library improves by identifying what's missing, asking about it, and integrating the answer. No sprawl, no bloat — only what serves a purpose.

**Human agency.** The AI suggests but doesn't decide. It offers tasks but doesn't create them silently. It proposes a different mode when one fits but doesn't hijack the conversation to get there. The person runs the system; the system serves the person.

**Plain text, version-controlled, portable.** Everything is markdown. Everything is in git. The system should survive any single tool or product disappearing.

---

## License

[MIT](LICENSE) © 2026 the ravensnest authors. Clone it, adapt it, make it yours — the structure is meant to be reused.
