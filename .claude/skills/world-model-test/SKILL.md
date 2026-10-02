---
name: world-model-test
description: "Model checks by topic: test unaided factual recall and understanding, or clarify and challenge a position. File the resulting understanding, accepted corrections and unresolved questions. Use for /world-model-test, model check, test my model, check my understanding, or poke holes in my view. Runs in a local conversation window or inline. To learn from scratch use /teach; to argue a side use /cmv."
---

# World model test

Success depends on the topic. For factual topics (blood circulation, how interest rates move), test recall and understanding through an unaided explanation, then help them correct gaps and explain the result themselves. For positions (remote work, honesty), clarify what the user means and challenge the premises, consistency, implications and alternatives through informed dialogue. A position that survives the challenge unchanged is a valid outcome; clearer articulation is not necessarily a change of belief. For mixed topics, apply the relevant standard to each claim. Unlike `/teach`, don't instruct up front; unlike `/cmv`, don't argue a side.

## Topic

Take the topic from the argument. The topic can also be a question from the library (`Q-###`): then the session is their answer to that question, the tester checks the answer for internal consistency, against their recorded positions and values, and for whether it understood them, and filing resolves the question (mark it `INTEGRATED <date>` with a pointer line; the `A:` slot stays theirs) and completes its Learning task. Without one, list the open "… model check" tasks in `content/tasks/todo.md` and ask which, or what else is on their mind. Those tasks are the queue. When the user mentions in passing that the user should check their model of something, capture it as `<Topic> model check` in the Learning section of `todo.md` with `Next: /world-model-test <topic>`. The same goes for side topics the session itself throws up: each becomes a Learning task at filing time.

Settle three things from the task note or the conversation. Ask only what you can't infer, and ask it in one short question:

- **Kind**: factual, position, or mixed. Most positions rest on factual premises.
- **Scope and depth**: what's in and out, and the level the user wants. "Hold my own at dinner" and "explain it to a physician" call for different corrections. Default to the domain's row in `content/identity/expertise.md`.
- **Why now**: the trigger, such as a conversation where the user noticed being vague, a decision the position feeds, or a project phase. It tells the tester what matters.

## Context for the tester

Read the `CLAUDE.md`/`_index.md` chain for any module you pull from. Keep the context small, because the explanation is the material.

- **Always**: the expertise row for the domain. If the user has tested this topic before (`content/zources/processed/*world_model_test*`), include that session's closing card so a retest can show what stuck and what drifted.
- **Positions**: what the user has already said on the topic, from the matching `content/positions/position_<topic>.md` and any related ones it names, `content/identity/stated_values.md`, `values_and_goals.md`, the relevant `content/wisdom/` entries, and the project the position feeds (`content/projects/<slug>/`). Quote their words with path and date, and mark any agent reading as agent-authored. Put all of it under a heading that says not to raise it before the user has explained, or the tester prompts them with their own answer.
- **Facts**: include no answer key. Don't research the topic into the packet. The tester's own knowledge is the reference, and a prepared summary leaks into the conversation.

## Launch

Follow `/local-conversation` for the operation reference, `doctor`, the pre-flight, the background launch and polling, and stay attached until the user ends the conversation. Build the packet like this:

- `title`: `World model test — <topic>`. The transcript lands as `…_conversation_world_model_test_<topic>_….md`, which is how a retest finds it.
- `instructions`: the full text of [references/brief_world_model_tester.md](references/brief_world_model_tester.md), followed by a `## This session` block with topic, kind, scope and depth, and why now.
- `context`: the material above.
- `opening`: `Start the session.` The brief makes the tester open by inviting the explanation.
- `ingest_hint`: the kind, the task this closes, and where a position lands.

Accuracy is the product, because a confident wrong correction ends up filed as fact. Use Fable at high effort (`claude-fable-5-1`/`high` on the claude provider) unless the user names another. It passed the brief's pre-flight on 2026-09-26. If it declines the pre-flight anyway, relaunch on `opus`/`high` and say so.

In the chat bot, `/world_model_test <topic>` loads the brief directly (Fable, high effort) and `/ingest` files the result under the rules below. On the main Telegram bot, or when they'd rather stay in the current chat, run it inline: read the brief and act as the tester yourself. Log their explanation through `/conversation-log` as it comes in (the window does this itself) and route the result the same way.

## After the conversation

Read the transcript and route it through `/ingest` with the rules below. A position that meaningfully shifts their self-model goes through `/incorporate` instead.

- **Verify before filing.** The tester's corrections are agent claims. File as fact only what the user accepted. Check any correction that is load-bearing, surprising, or marked uncertain with a web search first, and tell them about any that didn't hold.
- **Factual**: update the domain's row in `content/identity/expertise.md` with the level, the date, what was solid and what was wrong. The processed transcript and its closing card are the record of the model itself, so don't copy them elsewhere.
- **Position**: their position in their own words is a fact. It goes to `content/positions/position_<topic>.md` (create it, or extend the file for the topic: claims, cruxes, a dated Evolution line, Challenges on record), with the transcript as provenance; a value-level conclusion also gets a line in `content/identity/stated_values.md`, and a project it feeds gets the consequence. Then check the position against the related position files; a real conflict goes to `content/positions/tensions_positions.md` as a question with a Learning task. `content/wisdom/` takes only what the user reflexively endorses. Tensions and alternatives the user left unresolved stay agent-authored. They become open questions in `content/_questions_library.md` or `> **Reading** (agent, …; unratified)` blocks, never their position.
- **Tasks**: complete the model-check task. For a project task, log the outcome in `progress_<slug>.md` and create the next step. Push to Google Tasks.
- **Retest**: explaining it again from memory weeks later shows whether the corrections stuck. When the test turned up substantial corrections, offer a `<Topic> model retest` task about a month out.
- Run `mark-ingested` as `/local-conversation` describes.

When filing a position, distinguish clarification from a change of belief; record movement only where their statements support it. Close in chat with a few lines on what was tested, corrected or clarified, what's still open, and where things were filed. Do not invent a correction to fill the summary.
