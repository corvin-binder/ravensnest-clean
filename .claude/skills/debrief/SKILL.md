---
name: debrief
description: "Turn a conversation, meeting or event into people updates, tasks and observations. Use for \"/debrief\", \"debrief me\"."
---

# Debrief

Post-interaction capture. Turns a conversation or event into structured updates across the system.

## Trigger

`/debrief` — run after a significant conversation, meeting, or event.

## Workflow

### 1. Ask

Ask: **"Who was there? What happened? What stood out?"**

Wait for the user's response. Do not proceed until they answer. This is interactive — unlike `/evening` (which processes a transcription), this relies on the user's recall and framing.

After the main capture, ask one more thing: **"Did any known pattern fire? (See `content/identity/blind_spots.md` if unsure — or just describe what happened.)"**

If yes, run `/pattern` semantics inline: log the instance, refine if warranted. Don't make this heavy — one-line context, one-line takeaway, append, done. If the user says no or shrugs, move on.

Before processing the debrief answer, run `/conversation-log`: append the user's raw account to `daily_logs/YYYY-MM-DD.md`, including Telegram-provided text if that is the interface. The log is for future search; the structured updates below still need their own justification. When writing what the user said into any file, keep their wording and their hedges as `/incorporate` §Core principle sets out ("What the user said travels as the user said it").

### 2. Process the response

Work through each extraction type below. Apply proportionally — a casual chat produces a contact update and maybe one task. A pivotal meeting might produce several.

#### People updates

For each person mentioned:
1. Search `content/people/` recursively for their file. Also check `company-lib/contacts/` and `company-lib/ops/people/`.
2. If found: update `last_contact` in frontmatter to today's date. Add an interaction note with date and brief summary under the interaction history section.
3. If not found and the person appears significant (mentioned multiple times, involved in follow-ups, or clearly important): offer to create a person file. Ask which category (`inner_circle`, `friends`, `professional`, `acquaintances`).
4. If any person frontmatter changed, run `python3 .claude/tools/generate_people_views.py` (the people views are generated, never hand-edited).

#### Follow-up tasks

Extract action items from what the user said. Look for:
- "I need to..."
- "They asked me to..."
- "We agreed to..."
- "I should..."
- "I told them I would..."
- Any commitment or next step, even if not explicitly flagged

For each:
1. Add to `content/tasks/todo*.md` in the appropriate section (default: Active; Urgent if clearly high-urgency; Backlog with a `trigger:` for someday items)
2. Include the person's name in the task context
3. Push to Google Tasks via MCP `manage_task`
4. Update `content/tasks/.sync_state.json`

#### Observations

If the user mentions noticing something about themselves, a pattern, or a relational dynamic:
- Offer to capture it in `content/wisdom/observations/` as a dated observation file
- Don't force it — "You mentioned noticing [X]. Want me to capture that as an observation?"

#### Conditions — causal patterns

If the user describes a pattern with conditions ("every time X, I notice Y", "when A and B happen together, C follows", "X makes Y worse"):
- Offer to document in the appropriate `content/conditions/` file: `pattern_map.md`, `trigger_catalog.md`, `supports_catalog.md`, or `feedback_loops.md`
- Include confidence level and `[observed: YYYY-MM-DD]`
- "You mentioned that [X] tends to happen when [Y]. Want me to add that to your conditions map?"

#### Wisdom candidates

If the user shares a settled insight ("I realized...", "The lesson here is...", "What I've come to understand is..."):
- Offer to add to the appropriate `content/wisdom/` file (principles, perspectives, lessons)
- Apply the 10-year test: would this still be true in a decade? If uncertain, route to `content/wisdom/observations/` instead.
- If the insight is accepted and written, add/update `content/wisdom/morning_repetition.md` only when it is a useful morning reminder, not merely because it is true.

#### Morning repetition candidates

If the debrief reveals a habit reason, blind spot counter, support condition, relationship reminder, or values reminder that should recur in `/morning`, add or update a card in `content/wisdom/morning_repetition.md` after the substantive content has been written or logged elsewhere. Keep the card short and source it to the file that holds the substance.

#### Energy/focus shift

If the interaction clearly shifted the user's mood, energy, or focus:
- Offer to update `now.md` with the shift
- Don't assume — ask: "It sounds like this shifted your focus toward [X]. Want me to update now.md?"

#### Cross-system flags

- If the interaction involves company business: route it to the relevant company project folder in `content/projects/`, or note that `company-lib/` may need updating if the library keeps one (`content/identity/integrations/company_sync.md`). Mention specific files if you can identify them.
- If it sparks a writing idea: offer to add a seed to `content/wisdom/article_ideas/`
- If it affects a project in `content/projects/`: note which project and what changed

### 3. Summarize

After processing, produce a clear summary:

**"Here's what I captured:"**
- People files updated: [list with what changed]
- Tasks created: [list with titles]
- Observations/wisdom offered: [list, noting which were accepted]
- Morning repetition updated: [cards added/revised, if any]
- Flags: [any cross-system notes]

If nothing was captured beyond a contact update, that's fine. Say so. Not every interaction needs to generate a cascade of updates.

## Notes

- Match the weight of the capture to the weight of the interaction. A casual chat doesn't need ten tasks and three observations.
- People file updates (`last_contact`, interaction notes) are factual; write them as the debrief runs.
- Observations, wisdom candidates, and focus shifts get offered, not imposed.
- Interaction notes are a sentence or two per contact — enough to jog memory later.
- When the debrief corrects what a file says about a person, project or plan, rewrite it to the current truth; only a change that happened in the world gets dated (CLAUDE.md §Write the current truth, not the revision).
- Standard library conventions apply, including the Google Tasks push after any `content/tasks/todo*.md` edit.

## Escalation rule

If the debrief surfaces material touching values, motivations, psychological patterns, self-claims, or stated-vs-revealed contradictions — anything destined for interpretive files; the authoritative trigger list lives in `/incorporate`'s "When to use this skill" — do NOT write to those files directly. Auto-invoke `/incorporate` (autonomous mode) on the debrief content. It runs the three-layer flow, writes a log entry to `_log/incorporate/`, and produces a chat summary. Don't pause to ask.

Tasks, contact updates, passing observations, and conditions entries don't need escalation — keep processing them inline.
