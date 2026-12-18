---
name: ledger
description: "Keep a project's decisions, facts and open questions as a validated ledger of entries. Use for \"/ledger\" or filing into a ledger project."
---

# Ledger

A project file says what someone once wrote. A ledger says what holds: one entry per claim, each with its reason and the user's words, tied to the entries it rests on and the ones it replaces. What the user plainly settles in their own words holds as soon as it is filed; the approval gate is kept for what the user should actually look at. Everything lives in files, so nothing leaves the repo; the long-input check (`/completeness-check` §Project input) is the front door that makes sure everything the user said reaches the ledger at all.

It is an option per project, not the default. It pays off where things get decided and later built on: a framework, a spec, an architecture, anything with code. A project that is still thinking out loud stays in prose.

## Where things are

- `.claude/ledgers.json` lists the projects that have a ledger: slug, the ledger folder, and the roots its entries apply to (the project folder, plus a code repo under `repos/<name>/` when there is one). The template ships it with an empty list; `ledger.py init` adds to it.
- `<project>/ledger/entries/<id>_<slug>.md`: one entry per file, so parallel sessions and bots never write the same file. Written only by the tool.
- `<project>/ledger/ledger_<slug>.md`: generated. What holds, by area, with open questions and the kernel on top. This is what the user reads.
- `<project>/ledger/review_<slug>.md`: generated. Every proposed entry (the ones that need the user's look) with a slot for their decision; what they type there survives re-rendering.
- `python3 .claude/tools/ledger.py` does everything; `--help` lists the commands. Tests: `.claude/tools/tests/test_ledger.py`.

In Claude Code the hook `.claude/hooks/ledger_context.py` hands a session the kernel and the working rules the first time it reads or edits a file under a ledger's roots, and each entry whose `affected_paths` match a file it touches. It depends on the file, not on where the session started, so a session opened at the repo root gets it too. Codex and Bash-only edits have no such hook: run `ledger.py for-files <path>` before editing there.

## Entries

| Type | Use it for |
|---|---|
| decision | A choice made where another was possible. |
| constraint | Something that must or must not happen. No deviation. With files and a check, give it `--paths` and `--verify`. |
| convention | How a recurring thing is done by default. Deviation needs a stated reason. |
| fact | Something believed true: observed, measured, or read in a source. |
| assumption | Taken as given for now; a fact in the making. |
| question | An open problem. Answered by the entry that supersedes it. |

Every entry has a title, a statement (the claim, in one or two sentences, in the user's terms), a reason, areas, and a source. `origin` says whose claim it is:

- `stated`: the user said it. The entry carries their words (`--quote`, verbatim, with `--source daily_logs/YYYY-MM-DD.md#HH:MM` or the file that holds them), and the validator fails if the quote is not in that file. Keep the user's hedges in the statement: "leaning towards" is an assumption or a question, never a decision.
- `agent`: an agent's proposal, inference or summary. It can become active on the user's word like any other; until then it is the ledger's form of an unratified reading.

Relations: `depends_on` (what it rests on), `supersedes` (what it replaces, once ratified), `contradicts` (cannot hold together with). `affected_paths` are globs, relative to a root, naming the files an entry governs.

## Rules

1. **Search before you file.** `ledger.py find <slug> <words>` and the generated view. A point that an entry already makes needs no second entry; a point that sharpens or changes one is a superseding entry.
2. **File in the same turn, holding when the user settled it.** `ledger.py new <slug> <type> --title … --statement … --reason … --origin stated --quote "…" --source … --area … [--depends-on …] [--holds]`. One claim per entry. What the user explicitly or by clear implication states as "this is how we are going to do it" needs no approval round; only the ambiguous, or a summary of things said at different points, waits. So:
   - `--holds` when the user's own words, in one place, plainly state it as how it is or how it will be done, explicitly or by clear implication. Their quote is recorded as the word. The tool still files it as proposed, and says why, when it rests on a proposed entry, replaces one that still has dependents, or contradicts one that holds.
   - Proposed (no `--holds`) when it is ambiguous or hedged ("maybe", "leaning towards", "I think" about a choice not yet made), a summary of things the user said at different points, possibly outdated by something said later, in conflict with another entry or the user's words elsewhere, or an agent's proposal (`--origin agent`).
3. **What holds changes only on the user's word or their plain statement.** `ratify` needs `--their-word`: the user's answer in conversation or in the review file, or, for an entry that already waits and falls under rule 2's first case, their quote. `decline` and `retire` always need the user's actual word; an agent never declines or retires on its own reading. "Accept all" from the user ratifies all; silence ratifies nothing that is in doubt.
4. **An entry that holds is never rewritten.** Its statement and reason are fixed once active; `rework` works only while it is proposed. A proposal filed under the wrong type is fixed with `retype`, and one that should not have been filed at all (a duplicate, a misfiling) is taken back with `withdraw --why`; a claim the user should see and reject stays in the review file. If it is wrong or the user has moved on, propose an entry with `--supersedes <id>`; the old one stays visible under "No longer holds". Relations, areas and paths may change with `relink`.
5. **A newer remark does not settle a conflict.** When the user says something that cannot hold together with an active entry, file the new entry with `--contradicts <id>` and ask which holds. The tool refuses to ratify while both would be active. Never file it as `--supersedes` on your own reading that the user changed their mind.
6. **Settle what rests on a replaced entry.** `new … --supersedes` prints the dependents. Read each: it either holds on the replacement (`rewire <slug> <old> --to <new>`), holds without it (`--drop`), or has to be superseded too. Ratification is refused until none is left.
7. **Garbled or two-way input is a question, not an entry.** Put it to the user (`/completeness-check` §Project input); a real open problem of the project is a `question` entry.
8. **Do not hand-edit entry files or the two generated files.** After any tool call that writes, the tool re-renders and validates; fix what it reports before going on.
9. **When an entry shaped your work, say what it says** and give its ID after that. An ID alone tells the user nothing.

## Free-flow conversation

Nothing changes for the user: they talk, in any session or bot. The agent does the filing. At the end of a turn in which the user developed the project, the inventory from the long-input check becomes entries: what they settled filed as holding, the rest proposed with their words, each conflict marked, each unclear passage asked. The reply then says in two or three lines what now holds and what needs the user's decision, with the path of the review file. It does not paste the entries.

Keep the ledger for what is being decided. Thinking that is still in motion stays in the project's prose files and the daily log until the user lands somewhere, or is filed as an `assumption` or `question` when the project needs to carry it.

## Review

When the user wants to go through what waits (or the weekly review reaches the project): read `review_<slug>.md` and `ledger.py answers <slug>` for what they typed. For each answer, act on their words: accept is `ratify <id> --their-word "<their answer>"`; decline is `decline`; a change is `rework` and then asking again, unless their wording leaves nothing open, in which case rework and ratify with their answer as the word. In conversation, walk the entries with a replacement or contradiction first, a screen at a time, and batch the plain ones ("these twelve are your statements from Sunday, accept all?").

## Setting up or converting a project

New project: `ledger.py init <slug> --dir content/projects/<group>/<slug> --title "…" --tags a,b` (add `--root repos/<name>` once there is code). Then add the ledger to the project overview's list of files and say in `plan_<slug>.md` that decisions live there.

Converting an existing project:

1. Read every project file and the daily-log entries they cite. Take the inventory the way `/completeness-check` §Project input does: claims, definitions, decisions, constraints, open questions, each with the user's words and where they said them.
2. File each as an entry, `stated` wherever the user's words exist and holding where rule 2 allows it, in an order that lets `--depends-on` point at entries already filed (definitions first). Agent-written passages (commentary, comparisons, readings) become `agent` entries only when the project builds on them; otherwise they stay where they are.
3. Mark as kernel (`--kernel`) the handful of entries every session needs before touching the project: its purpose, its scope, its hard constraints.
4. Run a fresh-context checker over the result (the checker brief of `/completeness-check`, with the project's prose files as the message) so that nothing in the prose is missing from the entries.
5. Leave the prose files in place. Once the user has ratified, the ledger is what holds and the prose is the readable account; say so at the top of the prose file. Do not delete or shrink the prose without the user's word.
6. Hand the user the review file.

## Code

For a project with code, entries name the files they govern (`--paths "src/**"`), and the hook hands them to whoever reads or edits those files. A constraint can carry `--verify "<command>"`, run from the code root by `ledger.py verify <slug>`; a non-zero exit means the constraint is broken. Run `verify` and `validate` before committing work on such a project and fix or report what fails. Do not file entries for what a test already measures.
