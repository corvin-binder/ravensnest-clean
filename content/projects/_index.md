---
title: Projects Index
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
---

# Projects

Sustained personal efforts with more scope than a single task. Each project is a directory containing structured files that track intent, plan, and progress.

## Structure

Each project lives in `content/projects/<slug>/` with three files:

| File | Purpose |
|------|---------|
| `overview_<slug>.md` | What the project is, why it matters, background references |
| `plan_<slug>.md` | Phased step-by-step plan — the roadmap to completion |
| `progress_<slug>.md` | Timestamped log of what happened, outcomes, adjustments |

**A project with its own git repository keeps the repo outside `content/`**, so `content/` stays lean for whatever else syncs it. The repo lives in `repos/<repo-name>/` at the root, with its `.git/` ignored by `/repos/*/.git/` and its files tracked here as plain files. `content/projects/<slug>/` keeps only what the repo does not need, the overview, plan, progress and any private notes, plus a short `CLAUDE.md` that names the repo's path and what lives where. Reference clones of someone else's code, which the library should not track at all, go in a gitignored folder inside a group folder instead: `repos/<group>/repositories/`, with the project's library folder synced two ways to the group folder's top level so sessions started there have the context without the rest of the library (see §Repo context mirrors). That synced copy is tracked on purpose: the duplicate files are intended, and only *repositories/* is ignored. Never clone or create a repo inside `content/`; bookkeeping that would have gone into a gitignored *_meta/* goes in the project folder instead.

To start tracking a freshly cloned repo as plain files: add `/<dir>/.git/` to `.gitignore`, run `git rm --cached <dir>` if it already landed as a gitlink, then `git -C <dir> ls-files | awk -v p=<dir>/ '{print p $0}' | tr '\n' '\0' | xargs -0 git update-index --add --`; until then the sync hooks leave it out and print `git sync: left <dir> out of the commit`. When moving one, save the old `git ls-files` list first and commit straight after the `mv`, because the periodic desk sync will otherwise commit the deletion mid-move.

A ready-to-copy skeleton lives in `content/projects/_template/` — duplicate it to a new `content/projects/<slug>/` to start a project.

## Optional: a ledger

A project where things get decided and then built on (a framework, a spec, an architecture, anything with code) can keep a ledger next to the three files: `<slug>/ledger/` with one entry per decision, constraint, fact, assumption or open question, the relations between them, and two generated files you read, `ledger_<slug>.md` (what holds) and `review_<slug>.md` (what agents proposed and waits on your word). Agents propose; only your word makes an entry binding. The overview, plan and progress files stay as they are: the ledger holds what is decided, the plan the order of work, the progress file what happened. Set one up or convert a project with `/ledger`; projects that have one are listed in `.claude/ledgers.json`. A project still thinking out loud does not need one.

## How projects link to tasks

Projects surface their **current next action** as a task in the task list (`content/tasks/todo*.md`). The task carries a `project: <slug>` field that links it back.

Task format with project field:
```
- **Task title**
  due: YYYY-MM-DD | category: personal | source: project | urgency: medium | project: <slug>
  Next: Concrete next action
```

- `source: project` marks it as project-originated
- `project: <slug>` identifies which project owns it

**One next task per project.** A project puts its next bigger step on the to-do list, plus any genuinely small items; every later step waits in `plan_<slug>.md` and becomes a task when its turn comes. That keeps the to-do list readable, which is what projects and plans are for. It holds for Learning too: a project's model checks or reviews are not queued there as a batch.

## Lifecycle: when a project task is completed

1. **Archive the task** in `content/tasks/archive/YYYY.md` with outcome notes
2. **Log the outcome** in `content/projects/<slug>/progress_<slug>.md` — what happened, what was learned, any notes from Google Tasks
3. **Check `plan_<slug>.md`** for the next step in the sequence
4. **Create the next task** in the task list (`content/tasks/todo*.md`) with the project field
5. **Push to Google Tasks** so the next action appears there
6. **If progress notes raise questions** (unexpected difficulty, plan needs adjustment), add a question to `content/_questions_library.md` targeting `content/projects/<slug>/plan_<slug>.md`

## Progress feedback loop

Google Tasks notes on completed items are a primary feedback channel. When a task is checked off with notes attached, those notes feed into `progress_<slug>.md` and may trigger plan adjustments.

Questions in `content/_questions_library.md` targeting `content/projects/<slug>/` serve as prompts for reflection — "How did this phase go?", "Is the pace right?", "What needs adjusting?"

## Folder layout

Three states, and the folder a project sits in *is* its state — there is no separate status field to keep in sync.

| Location | Meaning |
|---|---|
| `content/projects/<slug>/` or `content/projects/<group>/<slug>/` | **Live.** Sustained work is happening or is about to. |
| `content/projects/zz_planned/<slug>/` | **Planned or aspirational.** Real, but not being executed — still in a planning phase, or wanted rather than started. |
| `content/projects/zz_finished/<slug>/` | **Done, closed, or superseded.** Kept for the material in it. |

The `zz_` prefix sorts both holding folders to the bottom, so the top of the directory listing is what is actually live. Once there are many live projects, sort them into topic groups (for example *work/*, *private/*, *misc/*). A group is only a folder; the slug, the file names and the tasks' `project:` field stay the same when a project moves between groups. Give each holding folder its own `_index.md` recording why each project is there and how to move it back.

**Planned is not parked.** Projects in *zz_planned/* still surface their next action in the task list (`content/tasks/todo*.md`).

## Every project has a next task

The invariant: **no live or planned project is without at least one open task in the task list (`content/tasks/todo*.md`) carrying its `project:` slug.** For a project that is genuinely resting, the minimum acceptable task is a Backlog item with a `trigger:` — "think further about this" is a real answer, silence is not.

Checked during `/weekly-review`. A project folder with no matching task is the failure mode this rule exists to catch: it goes stale invisibly, because nothing ever surfaces it.

<!-- BEGIN PRIVATE DATA -->
## Live projects

| Slug | Title | Phase | Started |
|------|-------|-------|---------|
| | | | |

*No live projects yet. Copy `content/projects/_template/` to `content/projects/<your-slug>/` to start one.*

## Planned and aspirational

Detail in the `_index.md` of *zz_planned/* once the folder exists.

| Slug | Title | Phase |
|------|-------|-------|
| | | |

## Finished

Detail in the `_index.md` of *zz_finished/* once the folder exists.

| Slug | Title | Outcome |
|------|-------|---------|
| | | |
<!-- END PRIVATE DATA -->

## Repo context mirrors

A project whose code is cloned under `repos/<group>/repositories/` has its library folder synced both ways with the top level of `repos/<group>/` (`.claude/repo_context_mirrors.json`; hooks run `mirror_repo_context.py`, which also generates that folder's `CLAUDE.md`), so sessions started there know the current role, tasks and progress and their notes flow back. Folders the config marks `local_only` live only in the code folder. Only *repositories/* is gitignored: the synced copies are tracked on purpose, so repo-wide searches hit each file twice. When session start reports files edited in the code folder, route what changed and commit. Every clone carries a git `pre-push` hook (`.claude/tools/precheck_push.py`, installed at session start) that runs the repo's CI checks on a clean checkout of the pushed commit and stops a push CI would fail; a Markdown link to a file that only exists on another branch or an unmerged PR fails those checks, so link once it is on `main` or name the PR in plain text. `.claude/hooks/repo_push_policy.py` prompts for pushes to client-owned orgs as a backstop to the written rule in the project's guide.
