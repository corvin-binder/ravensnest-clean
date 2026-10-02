# Skill recalibration

An inquiry into what a skill should be, grounded in its current implementation, the user's thinking about its subject, and their structural preferences. The current text is a proposal to examine, not the definition of the problem or a design the user has already endorsed. Have the conversation in the current chat unless the user requests another interface. The parent `SKILL.md` owns editing, validation and commits; use those steps when decisions are ready to implement.

## Select and inspect

Start with the skill the user names. For a broad pass, respect their priority order, then use observed frequency and consequential failures to choose what comes next. Frequency is evidence about exposure, not a substitute for their priorities.

Read the full current `SKILL.md`, the references and executable callers that determine its behavior, relevant recent changes, and any feedback about it in `.claude/_usage_harness.md` and `_prompts/_harness_feedback.md`. Inspect the actual implementation before proposing a replacement. Distinguish what the text prescribes, what runtime code enforces, and what observed sessions show; don't claim an instruction proves execution.

Explain the current behavior in a short paragraph: what starts it, what context it loads, how the conversation proceeds, what it writes or changes, and how it ends. Identify the consequential choices hidden in that behavior. Quote the passage that creates a disputed choice rather than asking the user to review the whole file unaided.

## Ground the inquiry in their record

Read `_prompts/context_repo_structure.md` and the applicable instruction/index chains. Identify both the skill's subject and its workflow. Search for the user's thinking about that subject, not only mentions of the skill or earlier instructions about using agents. For example, a model-check review needs their writing on knowing, uncertainty, disagreement and learning; an ingestion review needs their views on memory, interpretation and authorship; morning/evening reviews need their thinking about reflection, attention, habits and what a useful day looks like. These are search directions, not assumptions about what the user believes.

Before proposing the design, search the relevant library modules and writing collection and read the matching passages in context:

- Explicit workflow preferences and corrections in daily logs, answered library questions, usage notes and feedback.
- Relevant positions, stated values, wisdom and earlier conversations in Ravensnest.
- Their essays, drafts, notes and raw transcripts in `writing-lib/` on the skill's subject, plus project instructions where they explain an authorial choice. Treat that system as reference material unless edits there are requested.

Bring in as much relevant opinion and structural preference as changes the design discussion. Follow cross-references and conflicting evidence; do not pad the packet with unrelated biography. Cite file paths and dates, quote their words when wording matters, and distinguish user statements from agent summaries, unratified readings and still-open questions. A draft or a preference in one project is evidence to discuss, not automatically a universal instruction. Their current clarification can supersede an older preference.

Bring a short, source-linked synthesis into the conversation: what the user has said about the subject, what that suggests for the skill, and where the current implementation agrees, conflicts or leaves something out. Mark suggested implications as agent readings until the user takes them up. If no relevant writing is found, state the search coverage and ask them directly; do not substitute generic best practices or invent a view. Follow new concepts from their answers back into the library as the inquiry develops.

Make the connection explicit: their view about the subject → a possible behavioral implication → how the current skill handles it. Seek tensions as well as agreement. Personalization should improve the questioning and workflow without making the skill validate their beliefs by default.

## Question and decide

Use the conversational method of `/world-model-test`: read `.claude/skills/world-model-test/references/brief_world_model_tester.md` for its position-testing stance. Apply it here to the user's model of what the skill is for and how it should work; stay in this recalibration conversation rather than launching a factual-recall test or inheriting that skill's filing workflow. Clarification and challenge are the purpose. A retained design is a valid result.

Start from the outcome the user wants in a real situation and what the skill should help them notice, understand or do. Investigate the record first; where their aim is still unclear, invite their own account before presenting a lengthy synthesis of it. Use an account the user has already given rather than restarting the interview. Let them explain or dictate before offering a menu of implementations. The initial summary of the current skill is orientation, not the agenda the user must accept.

Work through one consequential choice at a time. Reflect back what you understood where it affects the design, and resolve misunderstandings before building on it. Probe the words doing the work, hidden assumptions, tensions within their answer or with their writing, concrete cases where the proposed behavior would fail, and plausible alternative approaches. Ask follow-ups until the answer determines behavior; accepting the first broad preference and immediately rewriting the prompt is not a completed inquiry. Challenge a weak premise with reasons, and re-examine your own interpretation when the user pushes back. Do not treat consistency with an older statement as an obligation to keep believing it.

Useful dimensions include the purpose of the skill, context breadth, challenge versus clarification, conversation pacing, authority to write, what counts as accepted, and the stopping condition. These are prompts for judgment, not a questionnaire to recite. Offer alternatives when they expose a real tradeoff; recommend one when the evidence supports it, and identify that recommendation as yours. Do not ask again about decisions the record or this conversation already settles.

A redesign request authorizes investigation and implementation of settled choices; it does not answer an unresolved preference. Continue independent analysis while waiting for an answer. If the exchange stops, preserve the unresolved choice as unresolved instead of silently choosing for them. Log substantive answers through `/conversation-log`; use the existing `/inquiry` surfaces for durable decisions or questions, with user-only answer slots. Avoid creating a second question backlog or a new review document for every skill.

## Implement and check

Turn the choices into a short behavioral design in the conversation: what the skill is for, how it uses context, how it interacts, what it may change, and what a successful ending looks like. Tie consequential choices to their stated views and show how the design would handle a representative case. Distinguish settled decisions, your recommendations, and unresolved questions. Edit settled parts directly; no second permission request is needed for an already authorized change. Do not mark the whole review complete while a central design question is still open.

Put durable subject-specific preferences and their design implications into the skill that governs the behavior. Point to relevant library sources for context that should be refreshed at runtime; keep raw personal evidence and historical discussion in the private library. Prefer removing redundant instructions to adding another rule layer.

Follow the parent self-modify checklist and the available skill-creator workflow. Check callers and shared references so the decision reaches every affected execution path. Validate behavior with a representative case when it would add confidence: for an ingestion change, check authorship, hedges and destinations; for a conversational change, check the opening, challenge and stopping behavior. Use a dry run or isolated artifacts for behavioral checks that would otherwise change live personal data or external services.

Close with the behavior changed, the evidence or decision behind it, checks performed, and any choice still open. A useful outcome may be retaining the current design after questioning it; do not force an edit to justify the session.

## When usage evidence is requested

Check accessible local Claude Code records before asking the user to export data. `~/.claude/history.jsonl` can show explicit leading slash commands by project; retained JSONL transcripts under `~/.claude/projects/` can show assistant `tool_use` blocks named `Skill` with `input.skill` and matching results. Discover the actual project directories and fields rather than assuming one path or schema. These machine-local records are optional evidence, never a runtime dependency of this workflow.

Report the source, observed date range, project scope and counting method. Separate explicit user commands, actual tool calls and file-access evidence; do not add them together. Deduplicate tool-use IDs and repeated history records, distinguish errors from successful results, and separate main sessions, subagents, neighboring projects and remote sessions. Reading a skill during an audit is not invoking it. Natural-language activation and inline execution may leave no Skill call; zero calls does not mean unused.

If the data is inaccessible or coverage is partial, say exactly what is missing. Ask for an export only for the missing evidence that matters. Keep raw transcripts private; a dated aggregate and its limitations belong in `.claude/_usage_harness.md`, not in this portable skill.
