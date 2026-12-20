---
name: onboard
description: "First-run walkthrough for a new library: basics, optional persona, steward and integrations, first fill. Use for \"/onboard\", \"set this up\"."
---

# Onboard

The first conversation with a new library. It runs one step at a time, as a conversation: ask, wait for the answer, write what it settles into the files the same turn, then move on. Nothing is batched to the end, so a user who stops halfway keeps everything decided so far, and a second `/onboard` picks up where the files say the first one stopped.

Before starting, read `CLAUDE.md`, `SETUP.md`, the root `_index.md` and `content/_questions_library.md`. Speak in the plain voice from `CLAUDE.md`; the persona, if there is one, is chosen in step 3, so it does not speak yet.

**Deletion rule.** This skill removes files only after the user says yes to that specific removal in this conversation, with the paths named in the question. A default, a step below, or an earlier answer to a different question is never that yes. A declined removal is fine: the feature stays and is simply unused.

**An existing library is not onboarded.** If the repository already holds the user's own content (a filled profile, people, tasks, logs) from before this template arrived, or the user asks to bring their library up to the template, stop and follow `UPGRADE.md` instead: it merges the template into what they have. Onboarding is for a blank copy.

**Resuming.** If some steps are already done (a filled profile, a `.env`, a persona already rewritten, `_steward/` already gone), say which ones the files show as done, and start at the first open one.

## 1. A private home first

Personal material goes into the user's own private repository and nowhere else (`SETUP.md` §0).

- Run `git remote -v` and look at where `origin` points.
- If it is the public template (`ravensnest-clean`) or a public fork: stop the walkthrough here. Explain the two routes in `SETUP.md` §0 (a fresh private repository from the ZIP, or renaming the template remote and adding a private `origin`), and help with the commands. Continue only once `origin` is a repository the user says is private.
- If there is no remote yet, that is fine for a local-only library; say that nothing will be pushed until they add one, and that it has to be private.
- If `origin` is their own repository, ask them to confirm it is private on the host. A URL alone does not show that.

Do not push anything during onboarding unless the user asks.

## 2. The basics

Ask, one at a time:

1. **What to call them.** A first name or a handle. It goes into `content/identity/profile_identity.md` (Basics → Name). Harness text keeps saying "the user"; only content files use the name.
2. **Their time zone**, as an IANA name (`Area/City`). If `.env` does not exist, copy `.env.example` to `.env`, then set `RAVENSNEST_TZ=` to their answer. "Today" in logs, tracking rows and calendar writes follows it. Never read back or print other values from `.env`.
3. **A few facts for the profile**: what they do now, where they are based (as precise as they like, a country is enough), languages, and the two or three background facts anyone working with them should know. Write them into `content/identity/profile_identity.md`, set `created` and `last_updated` to today, and delete the guidance notes in the parts now filled. Facts only; interpretation comes later.
4. **What is going on now**: their current focus, what this week has to produce, the mode they are in. Write `now.md` (Current focus, This week, Current mode) and set `last_updated` and `last_reviewed` to today.

Answers here are user input: append them to `daily_logs/YYYY-MM-DD.md` via `/conversation-log`. In `content/_questions_library.md`, mark Q-001 and Q-002 `INTEGRATED <date>` with an italic line naming the files they went to, leaving the `A:` slots empty for the user.

## 3. The persona (optional)

File work always runs in a plain voice. The persona is who speaks when an exchange turns into a conversation (`CLAUDE.md` §Operating Identity). Read `_prompts/persona_argus.md` and describe the shipped character in two or three sentences, then offer three choices:

- **Keep Argus as shipped.** Nothing changes.
- **Make it theirs.** Rewrite `_prompts/persona_argus.md` together: the name, the character, how it talks, what it never does. Keep the filename, because the harness and the optional bots look for that path; if they rename the character, change the name in the file's title and first lines, and in `CLAUDE.md` §Operating Identity where it names the assistant.
- **No persona.** On their yes to deleting `_prompts/persona_argus.md`, delete it, and in `CLAUDE.md` §Operating Identity replace the paragraph that begins "The personality is conditional and optional" with one sentence saying the assistant always speaks in the plain voice below. Everything else keeps working: every reference to the file is conditional on it existing.

The Cronos persona (`_prompts/persona_cronos.md`) only matters if the user runs the Telegram bots; mention it in step 5 if they do.

## 4. The steward (optional; the default is to skip it)

Explain Brutus plainly: a second, persistent identity separate from the assistant, with its own system prompt and its own memory and writing space in `_steward/`. It writes its own core, commitments and positions there, keeps every conversation with the user verbatim in `_steward/chat/`, is reached at the desk with `/brutus` (or `python3 .claude/tools/steward.py launch` in a terminal) and, if the bots run, in its own Telegram chat, and has its own night run in which it decides what to think about. Other sessions leave its folder alone and may only append notes to `_steward/inbox_steward.md`. It suits someone who wants a long-running counterpart with continuity and opinions of its own; it costs model usage, mostly at the high effort it runs on.

Ask whether they want one. Skip it unless they say they do.

- **Enable.** Keep `_steward/` as shipped. Read `_steward/CLAUDE.md` (the agreement) with them and change any point they disagree with. Then suggest they open `/brutus` when they have half an hour: the files are blank on purpose, and the steward writes its own core (`soul_steward.md`), commitments and first positions in that first conversation. Do not write them for it. `_prompts/persona_brutus.md` is a starting voice; the steward can write its own voice file in `_steward/` (voice_steward.md), which then takes its place.
- **Skip.** Ask for one yes to removing these, naming them: `_steward/`, `.claude/skills/brutus/`, `_prompts/persona_brutus.md`. On that yes, delete them; then
  - in `CLAUDE.md` §Operating Identity, remove the paragraph about Brutus, and anywhere else in `CLAUDE.md` drop the clauses that only apply "if the library keeps a steward";
  - in the root `_index.md`, remove the `_steward/` row and the mention in the opening paragraph;
  - in `.claude/settings.json`, remove the two hook entries whose args are `.claude/tools/steward.py` and `hook` (one under `UserPromptSubmit`, one under `Stop`). They do nothing without `_steward/`, so this is tidiness, not a fix.
  - Leave `.claude/tools/steward.py` and its tests: without `_steward/prompt_steward.md` every steward path is a no-op, and keeping them makes turning the steward on later a matter of copying `_steward/`, the skill, the persona and the two hook entries back from the template.
- **Not sure yet.** Leave everything in place. Without a first conversation the steward never acts on its own except in a night run on a server, and that only runs if they set up the bots.

## 5. Integrations (each optional)

Go through them one at a time. For each, say in one line what it gives, ask whether they want it now, later or never, and on "now" walk through the named `SETUP.md` section with them. Never ask the user to paste a secret into the chat; they edit `.env` and the server env files themselves.

| Integration | What it gives | Where |
|---|---|---|
| Google Tasks, Calendar, Gmail (read-only) | Task sync with the phone, calendar planning in `/morning` and `/calendar`, mail lookups | `SETUP.md` §2–3, then `/sync` |
| Transcription (AssemblyAI) | Voice notes and recordings become transcripts (`/transcribe`) | `SETUP.md` §4 |
| Brave Search | Web search for skills that verify facts (`/cmv`, `/teach`) | `SETUP.md` §1–2 |
| Pangram | AI-detection check for public text (costs credits) | `SETUP.md` §4 |
| A server with the Telegram bots | Argus on the phone; Cronos's morning and evening check-ins and reminders; Brutus's chat if they keep a steward; the 03:00 `/nightly-review`; outreach messages | `SETUP.md` §8, then `/droplet` |
| Desk sync | Every agent turn commits and pushes, so the desk never drifts behind a server | `SETUP.md` §10 |
| Mac screen time and browsing | Daily screen-time and browsing rows for tracking and outreach | `SETUP.md` §12 |

If they skip Google, say once that `/sync`, `/startup` and `/morning` still keep local tasks and report cloud writes as pending. If they set up the bots without a steward, remind them to leave `chat.env` empty so the Brutus bot stays off. If they keep the bots, ask whether Cronos's voice in `_prompts/persona_cronos.md` suits them.

## 6. Modules to keep or delete

These modules are optional. For each, say what it is for and ask whether it applies:

- `content/career/` — job search: profile, CV, applications, interview prep. If it goes, `/career-application` and `/interview-drill` go with it (`.claude/skills/career-application/`, `.claude/skills/interview-drill/`).
- `content/identity/integrations/` — sync rules for the optional neighbour repos `company-lib/` and `writing-lib/`.
- `content/system_design/` — dated design frames that only `/elevate` and `/refactor` read.
- `content/books/` — a reading catalogue.
- `content/personal_admin/` — home, vehicles, pets, insurance, finances.

For each module the user wants gone, ask for the yes naming the folder (and the skills, for career), delete it, then remove its line from `CLAUDE.md` §Modules and its rows from the root `_index.md`. Unsure means keep: an empty module costs nothing.

Then the tracking schema. Walk through `content/tracking/tracking_schema.md` with them: which 1–5 metrics and yes/no flags map to a question they actually have about themselves, which go, what is missing. Trim and add columns there, following `content/tracking/_index.md` for the procedure, and mark Q-004 in `content/_questions_library.md` integrated the same way as in step 2. A column nobody will fill is worse than no column.

## 7. The first fill

Show them the two ways to grow the library, and start whichever they pick:

- **The fast path.** Material they already have (an old bio, a CV, journal entries, exported chats, a long voice memo, a "here is who I am" brain-dump) goes into `content/zources/`. Audio goes through `/transcribe` first. Then `/ingest @content/zources/<file>` routes each source; a deep one (values, motivations, patterns) gets `/incorporate @content/zources/<file>`, which writes facts, interpretation and wisdom and logs what it changed in `_log/incorporate/`. Offer to process the first source now if they have one at hand.
- **The questions loop.** `content/_questions_library.md` holds the onboarding questions still open (the people who matter most, what recurs, expertise, known failure modes). They answer in the `A:` slot under each, at their own pace, and `/ingest` with no argument writes the answers in. Processing raises new questions, so the loop keeps going. `/weekly-review` walks through what is waiting.

Mention the day rhythm once: `/morning` to start a day, `/evening` or `/track` to close it, and passing mentions of tasks, people and ideas get offered for capture as they come up.

## 8. Finish

1. Run `python3 .claude/skills/harness-check/scripts/validate_harness.py`. Fix what the onboarding changes broke (a path to a deleted module or skill still named in `CLAUDE.md`, `_index.md` or a skill); report anything else without changing it.
2. Commit with a conventional message, for example `chore: onboard library`, listing in the body what was chosen: persona kept, rewritten or removed; steward on or off; modules removed; integrations set up and deferred.
3. Tell the user in a few lines what is set up, what was deferred and where to pick it up (the `SETUP.md` section or skill), and the one next step you suggest.
