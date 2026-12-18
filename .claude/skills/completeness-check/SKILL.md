---
name: completeness-check
description: "Fresh-context check that every point of a long message was acted on and filed. Armed by a hook on long messages; also for \"did you get everything\"."
---

# Completeness check

A long message gets compressed into a plan early in the turn, and whatever the plan missed is gone: the aside in a subparagraph, the "oh, and also" at the end, the point that was acted on but never mentioned back. This check reads the original message again with fresh eyes and compares it, point by point, with what was done and said.

## How it runs

In Claude Code desk sessions `.claude/hooks/completeness_check.py` drives it. On a message with 500 or more words of the user's own the `UserPromptSubmit` hook saves the message to `.completeness_check/<session_id>/message.md` (gitignored) and tells the agent to list every content point in points.md before acting. Words inside a pasted dialogue transcript (recurring speaker labels) do not count, and a pasted block over 3,000 words counts only when it is plain prose with no headings, lists, tables, quotes or links: that is how a long dictation arrives, while a document has structure. So a short ask around a long transcript or document never arms it. About one desk message in twenty arms it. Subagent hand-backs and other automated turns are skipped, and a check that is still open is never replaced by a later message: a later long one is appended to message.md, a short one changes nothing. A check nothing has touched for three hours lapses when the next short message arrives; a long one then starts a fresh check.

The agent decides first whether the check applies. It is for a long message of their own with several separate points; their own dictation is their message however long it runs, and a monologue developing a project is the main case (§Project input). When the message is material around a short ask (an unlabelled transcript, a document, an email, a log, an earlier conversation), or one request explained at length, the agent runs `python3 .claude/hooks/completeness_check.py skip <session folder>` and carries on without mentioning it; nothing is held at the end.

Otherwise the agent runs the checker itself, once the work is done and before the final reply, so the user gets one complete reply and not a reply plus an addendum: draft the reply into reply.md, run `python3 .claude/hooks/completeness_check.py dump <session folder>` to get said.md and actions.md (what was already said and every tool call, from the transcript), start the checker, and keep working on anything independent while it runs. When the checker runs in the background and nothing is left to do, end the turn and wait for its notification; the `Stop` hook sees the checker was started and lets that through. Gaps are fixed and re-checked once (check2.md) before the reply goes out.

The `Stop` hook is the backstop. It passes a turn whose check1.md is clean or whose check2.md exists. A turn that stops with no report and no checker started is held: the hook writes said.md and actions.md from the transcript and demands the checker; a report with gaps and no re-check is held once more. It never holds a turn more than a few times, whatever the reports say.

When a report says items wait on the user, their next message is appended to message.md as a follow-up and the check reruns at the end of that turn, up to three times. A next message about something else that answers none of them gets `skip`.

The hook deletes nothing and overwrites nothing it did not write. Each file has one writer: the hook owns state.json, message.md (created once, then only appended to), said.md and actions.md; the agent owns points.md and reply.md; the checker owns its reports. When a new check starts in the same session, the previous folder is renamed to `<session_id>.<timestamp>`; when a check reruns, the earlier reports are renamed to `check1.<timestamp>.md`. The folder sits in the checkout the hook file belongs to, whatever directory the session has moved to. The hook prints absolute paths for that reason. In an app session that checkout is not the session's worktree, and the app's Write and Edit tools refuse paths outside the worktree: agent and checker write the folder's files with Bash, and when a checker hands its report back without having saved it, the agent saves that report unchanged to the report path. Nothing clears old folders: they are a few kilobytes each, and removing them is the user's call.

On a Telegram bot run the hook prints the up-front half only: list every point before acting, follow §Project input where it applies, log the raw message first. It keeps no state and holds nothing, since nobody should wait on a phone for a second pass; the second read of those messages is the nightly review's (`/nightly-review` §review, long inputs), which also re-reads the day's long desk messages. Codex has no equivalent hook. There, for a message under the threshold, and for a recording of their own that reached a project as a transcript file through `/transcribe` and `/ingest` (the transcript is then message.md), run it by hand: save the message verbatim to a new folder `.completeness_check/manual_<YYYY-MM-DD_HHMM>/` as message.md (never into a folder that already exists), put your reply so far in reply.md and a list of what you did in actions.md, and continue from §The checker.

## Up front

Write the point list before acting. One line per point, in the user's terms, with what it needs: act, answer, capture, or a mention in the reply. The test for a separate point is whether it would have been its own action or its own answer had the user sent it alone. Opinions the user asks for, corrections of something earlier, constraints on how to do the work, and things said in passing all count; contents of a third-party document the user pasted for analysis do not, only what the user asks about it. Work from the list and tick it off in the file.

## Project input

When the user develops a project by talking (a theory, a framework, a definition, an architecture, a plan), the message is not a list of instructions but the project's content, and the standard changes from "nothing dropped" to "everything locked, precisely". The central idea can sit in minute four of ten and never be repeated. This section applies to every such input, in every session and bot, armed or not, and below the threshold too.

1. **Raw text first.** The message goes verbatim into the daily log before anything is derived from it.
2. **Read the project before filing.** The overview, the plan, and every file the input bears on (the framework or theory file, the question sheet), so that new input is compared with what is already settled.
3. **Inventory at the level of content.** Every claim, definition, distinction, decision, example, constraint, open question and aside, each with its conditions and hedges ("in general", "at the highest stakes", "to be discussed"). In points.md when the check is armed.
4. **Give each item one of two fates.** Either it is filed, in their terms and with its conditions intact, in the project file it belongs to; or it is mirrored back as a question. Mirror back, never file on a guess, when an item is
   - **garbled beyond a confident reading**: the transcription produced a word or sentence that does not parse and the context does not say what it was;
   - **unclear**: it can be read two ways that would be filed differently;
   - **in conflict**: it contradicts something in the project's files or earlier in the same message (quote both sides and ask which holds, or whether the view moved);
   - **seemingly impossible or missing something essential**: the claim cannot hold as stated, or the structure the user describes needs a piece the user has not named.
   A garbled word or sentence whose meaning the context makes plain (a term that is evidently another term, a name the files know) is a **confident reading**: it is filed in the reading, and listed for them in the reply (step 6). A reading counts as confident only when the other readings would not be filed differently; otherwise the item is unclear and is asked.
   An item that is clear but unfinished is filed as an open question of the project, not asked.
   In a project with a ledger (`.claude/ledgers.json`), "filed" means an entry carrying their words, holding at once when the user plainly settled it and proposed otherwise, and a conflict with an entry that holds is marked on the new entry and asked, never resolved by the agent (`/ledger`).
5. **Keep the project record whole.** The content file states the current position (`CLAUDE.md` §Write the current truth); `progress_<slug>.md` gets a dated entry naming what came in and where it went; a real change of view is recorded there as a change. A new next step or a changed plan follows the project lifecycle in `content/projects/_index.md`.
6. **Reply with two lists.** They come before anything else the reply says, each numbered, each item with their words quoted. First, **needs your input**: the mirrored items, where something does not make sense, conflicts or is missing, and nothing was filed. Second, **readings to confirm**: the confident readings, each with what was written for it. The user corrects the readings that are wrong; a reading the user does not correct stands, and is not asked again. Either list is left out when it is empty. A question from the first list that outlives the turn goes to the project's question sheet with an `A:` slot. Do not pad either list: a question the user would answer with "obviously" costs attention the real ones need.

The checker verifies all of this (its brief, §Project input): each item of its own inventory is traced into the project files and compared for content, and an item that was filed although it should have been asked counts as a gap.

## The checker

The checker is one subagent with fresh context: general-purpose, `model: opus`, never a fork. Its whole brief is the path to [references/checker_brief_completeness_check.md](references/checker_brief_completeness_check.md), the session folder, the base commit, and the report path. Give it nothing about what you did, what you think is covered, or points.md: an agent handed your inventory confirms it.

## After the report

The report rates each point `done`, `gap` or `waiting`. Read it as a claim, not a verdict.

- A real **gap**: do the work now, with whatever further actions it needs (tasks, calendar, files, capture), then tell the user in a short addendum what was missing and what you did about it. A gap that is only a missing mention gets its mention.
- A gap you **decline** (the checker misread, the point was a rhetorical aside, acting would be wrong or needs their go): say so in one line in the addendum. Do not act on a point just because the checker listed it.
- **Waiting** items stay open until the user answers; make sure the question was actually put to them.

Then the one re-check, when the first report had gaps. Whatever the second report still lists, name each remaining item to the user in one line and stop. There is no third pass: a checker asked to find gaps keeps finding some.

The check covers omission and, for project input, fidelity: whether what the user said is in the files as the user said it. It does not judge whether a point was handled well otherwise.
