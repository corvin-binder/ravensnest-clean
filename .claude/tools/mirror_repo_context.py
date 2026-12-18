#!/usr/bin/env python3
"""Keep a project's library folder and the folder holding its code repos in two-way sync.

A project whose code is cloned outside `content/` (`repos/<group>/`) has its library folder
(`content/projects/<slug>/`) mirrored at the top level of that code folder, with the repos
themselves in `<target>/repositories/`. Agent sessions started there see the overview, plan,
progress and notes as plain files next to the code, and may edit them. For each mirror in
.claude/repo_context_mirrors.json this tool:

1. syncs every file both ways, three-way against the last synced state
   (`<target>/.mirror_state.json`): a side that changed since the last run wins; when both
   changed, the library wins and the code-folder version is kept beside it on both sides as
   `<name>.conflict-<timestamp><ext>`. CLAUDE.md and AGENTS.md, dotfiles, the repos folder and
   the top-level folders the config lists under `local_only` (material that lives only in the
   code folder, as a single copy) are never synced;
2. regenerates `<target>/CLAUDE.md` (with AGENTS.md linked to it): how the folder works, the
   inlined sections named in the config, every open task carrying `project: <slug>`, and the
   latest progress entries;
3. keeps `<target>/.claude/settings.json` giving sessions started in the code folder this tool on
   SessionStart and Stop, and the push-policy hook (`.claude/hooks/repo_push_policy.py`), which
   applies the mirror's `push_policy` to every push or PR.

Files pulled from the code folder into the library are also queued in
`<target>/.mirror_pulled.json`; `--report-pulls` (the library's SessionStart hook) prints and
clears that queue so the next library session routes what changed. The tool does nothing for a
target folder that doesn't exist and never touches git. Ravensnest may track the synced copies
(only `<target>/repositories/` and the `.mirror*` files ignored), in which case every machine with
the repo, the droplet included, keeps them in sync too.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CONFIG = REPO_ROOT / ".claude" / "repo_context_mirrors.json"
TODO_FILES = [REPO_ROOT / "content" / "tasks" / name for name in ("todo.md", "todo_active.md", "todo_backlog.md")]
REPOS_DIR = "repositories"
STATE = ".mirror_state.json"
PULLED = ".mirror_pulled.json"
LOCK = ".mirror.lock"
# Instruction files are per side: the library's CLAUDE.md routes library work, the generated one
# in the code folder routes code sessions.
NEVER_SYNC = {"CLAUDE.md", "AGENTS.md", "__pycache__", ".DS_Store", "Icon\r"}
PROGRESS_ITEMS = 8
# A code folder missing more library files than this in one go is more likely wiped than edited;
# those files are restored from the library instead of deleted there.
MAX_PULLED_DELETES = 3


def section(text: str, heading: str) -> str | None:
    """Body of the `## heading` section, without the heading line."""
    m = re.search(rf"^## {re.escape(heading)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else None


def project_tasks(project: str) -> list[tuple[str, str]]:
    """(section, block) for every task in the three task files tagged with this project."""
    out: list[tuple[str, str]] = []
    current = ""
    block: list[str] = []

    def flush() -> None:
        if block and re.search(rf"\bproject: {re.escape(project)}\b", "\n".join(block[:3])):
            out.append((current, "\n".join(block).rstrip()))
        block.clear()

    lines = [l for path in TODO_FILES if path.exists() for l in path.read_text(encoding="utf-8").splitlines() + ["## -"]]
    for line in lines:
        if line.startswith("## "):
            flush()
            current = line[3:].strip()
            if current.lower().startswith("format reference"):
                continue  # the format example is not a task; the other task files follow
        elif line.startswith("- **"):
            flush()
            block.append(line)
        elif block:
            block.append(line)
    flush()
    return out


def latest_progress(text: str, n: int) -> str:
    """The last n top-level bullets (with their sub-bullets) of the progress log."""
    items: list[list[str]] = []
    current: list[str] | None = None
    for line in text.splitlines():
        if line.startswith("- "):
            current = [line]
            items.append(current)
        elif current is not None and (line.startswith(" ") or not line.strip()):
            current.append(line)
        else:
            current = None
    return "\n".join("\n".join(i).rstrip() for i in items[-n:])


def build_claude_md(m: dict, source: Path) -> str:
    slug = m["project"]
    local_only = m.get("local_only", [])
    src_rel = m["source"]
    repo_map = m.get("map")
    notes = m.get("notes")
    parts = [
        f"# {m['target']} — code and context for the `{slug}` project",
        "",
        "<!-- Generated by ravensnest `.claude/tools/mirror_repo_context.py` at every session start and"
        " turn end; edits to this file are overwritten. Change the library files it draws on instead. -->",
        "",
        f"This folder pairs the project's code with its library context from ravensnest, the owner's personal library.",
        "",
        f"- **`{REPOS_DIR}/`** holds the git repos, grouped in subfolders. Each has its own remote, branches and"
        " instructions (read its CLAUDE.md or AGENTS.md before editing there). Nothing in it enters ravensnest;"
        " never commit project code into ravensnest.",
        *[f"- **`{d}/` lives only here**, as a single copy: it is not mirrored into the library, and ravensnest"
          " tracks it as plain files. Edit it here." for d in local_only],
        f"- **Every other file and folder here is the library's project folder** (`{src_rel}/` in ravensnest),"
        " synced both ways at session start and turn end. Read and edit them here like any file: the change lands in"
        " the library, and library edits land here. Anything created at this level syncs into the library too, so"
        f" scratch work goes inside `{REPOS_DIR}/`. If both sides changed a file, the library wins and the version"
        " from here is kept beside it as `<name>.conflict-<timestamp>`.",
        "- **The copies are real files, tracked in ravensnest's git on purpose:** each one exists twice there"
        f" (here and in `{src_rel}/`). That is intended, so never delete, untrack or \"deduplicate\" either side."
        f" Only `{REPOS_DIR}/` and the sync's own `.mirror*` files are gitignored.",
    ]
    if repo_map:
        parts.append(
            f"- **Read `{repo_map}` first:** the rules for these repos and the map of what each one is. Update it"
            " in the same turn when a repo is cloned, moved or regrouped, or when you learn something structural"
            " about one."
        )
    if notes:
        parts.append(
            f"- **Strategic or explanatory notes from a session here** (what a repo does, how the pieces fit, a"
            f" decision, a plan, an open question) go into `{notes}` as a dated entry, so the library picks them up."
            " Facts that belong in an existing file (operations, questions, progress) can go straight there."
        )
    parts += [
        "- **Ravensnest's root `CLAUDE.md` loads here too**, as an ancestor directory. Its library rules (the"
        " persona, daily logs, Google Tasks, commit-as-you-go, `content/` routing) are for library work in"
        " ravensnest; here, follow this file and each repo's own instructions. The task list is the exception"
        " (see Open tasks below).",
    ]

    target = REPO_ROOT / m["target"]
    for item in m.get("inline", []):
        # `root: target` reads the file from the code folder (e.g. a work repo in repositories/).
        path = (target if item.get("root") == "target" else source) / item["file"]
        body = section(path.read_text(encoding="utf-8"), item["section"]) if path.exists() else None
        parts += ["", f"## {item['section']} (from `{item['file']}`)", ""]
        parts.append(body or f"*No `## {item['section']}` section in `{item['file']}` yet.*")

    parts += ["", "## Open tasks (from the library's task list, `content/tasks/todo*.md`)", ""]
    tasks = project_tasks(slug)
    if not tasks:
        parts.append("*None open.*")
    # A code session needs to know what is open and what comes next, not the
    # notes: the full blocks made this file 73 KB and buried the rules above.
    # Checklist items (packing lists and the like) are not work tasks.
    tasks = [(sec, block) for sec, block in tasks if sec.lower() != "checklist"]
    for sec, block in tasks:
        lines = block.split("\n")
        due = re.search(r"\bdue: (\d{4}-\d{2}-\d{2})", lines[1]) if len(lines) > 1 else None
        nxt = next((l.strip() for l in lines[1:] if l.strip().startswith("Next:")), "")
        head = f"{lines[0]} — *{sec}*" + (f", due {due.group(1)}" if due else "")
        parts.append(head + (f"\n  {nxt}" if nxt else ""))
    parts += ["", "Full notes for each task: `content/tasks/todo.md`, `todo_active.md` and `todo_backlog.md` in the library.",
              "", "**Keep this list true from here.** The task list is the one library file a session in this folder"
              " keeps current. When a turn finishes what one of these tasks names, or changes what its next step is,"
              " update the task in the same turn, following ravensnest's `content/tasks/_index.md` §Closing tasks."
              " Only the owner closes a task: when they say one is done, archive it, push the completion to Google"
              f" Tasks and add a line to `progress_{slug}.md`. When the session's own work makes a task look done,"
              " leave it open, add a `Check: looks done — <evidence> (YYYY-MM-DD)` line after its `Next:`, and say so"
              " in the reply."]
    parts.append("")

    progress = source / f"progress_{slug}.md"
    if progress.exists():
        parts += [f"## Latest progress (from `progress_{slug}.md`)", ""]
        parts.append(latest_progress(progress.read_text(encoding="utf-8"), PROGRESS_ITEMS))
    text = "\n".join(parts).rstrip() + "\n"
    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")
    return text


def files_under(root: Path, skip_top: set[str]) -> dict[str, Path]:
    """Relative POSIX path -> file, skipping dotfiles, NEVER_SYNC names and top-level `skip_top`."""
    out: dict[str, Path] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        top = Path(dirpath) == root
        dirnames[:] = [
            d for d in dirnames
            if not d.startswith(".") and d not in NEVER_SYNC and not (top and d in skip_top)
        ]
        for name in filenames:
            if name.startswith(".") or name in NEVER_SYNC or name.endswith(".pyc"):
                continue
            p = Path(dirpath) / name
            out[p.relative_to(root).as_posix()] = p
    return out


def digest(path: Path | None) -> str | None:
    if path is None or not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def prune_empty_dirs(root: Path, skip_top: set[str]) -> None:
    for dirpath, dirnames, _ in os.walk(root, topdown=False):
        d = Path(dirpath)
        if d == root or d.name.startswith(".") or d.relative_to(root).parts[0] in skip_top:
            continue
        if not any(d.iterdir()):
            d.rmdir()


def sync_tree(source: Path, target: Path, local_only: set[str] = frozenset()) -> tuple[list[str], list[str], list[str], list[str]]:
    """Three-way sync. Returns (pushed to code folder, pulled into library, conflicts, restored)."""
    skip_target = {REPOS_DIR} | set(local_only)
    state_file = target / STATE
    state: dict[str, str] = json.loads(state_file.read_text()) if state_file.exists() else {}
    src = files_under(source, set(local_only))
    dst = files_under(target, skip_target)
    pushed: list[str] = []
    pulled: list[str] = []
    conflicts: list[str] = []
    restored: list[str] = []
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    pulled_deletes = [r for r in state if r in src and r not in dst and digest(src[r]) == state[r]]
    hold_deletes = len(pulled_deletes) > MAX_PULLED_DELETES

    for rel in sorted(set(src) | set(dst) | set(state)):
        s, t, base = digest(src.get(rel)), digest(dst.get(rel)), state.get(rel)
        if s == t:
            if s is None:
                state.pop(rel, None)
            else:
                state[rel] = s
            continue
        if t == base:
            # Only the library changed (or the file is new there): library -> code folder.
            if s is None:
                (target / rel).unlink()
                state.pop(rel, None)
            else:
                copy(source / rel, target / rel)
                state[rel] = s
            pushed.append(rel)
        elif s == base or s is None:
            # Only the code folder changed, or it edited a file the library deleted: code folder -> library.
            if t is None:
                if hold_deletes:
                    copy(source / rel, target / rel)
                    restored.append(rel)
                    continue
                (source / rel).unlink()
                state.pop(rel, None)
            else:
                copy(target / rel, source / rel)
                state[rel] = t
            pulled.append(rel)
        elif t is None:
            # The code folder deleted a file the library edited: keep the edit.
            copy(source / rel, target / rel)
            state[rel] = s
            pushed.append(rel)
        else:
            # Both edited: the library wins, the code-folder version is kept beside it.
            p = Path(rel)
            conflict = (p.parent / f"{p.stem}.conflict-{stamp}{p.suffix}").as_posix()
            copy(target / rel, target / conflict)
            copy(target / rel, source / conflict)
            copy(source / rel, target / rel)
            state[rel], state[conflict] = s, t
            conflicts.append(rel)

    prune_empty_dirs(target, skip_target)
    prune_empty_dirs(source, set())
    state_file.write_text(json.dumps(dict(sorted(state.items())), indent=1) + "\n")
    return pushed, pulled, conflicts, restored


# Blanket `ask` rules an earlier version wrote; the per-repo policy hook decides instead, and an
# `ask` rule would override the hook's `allow`.
OLD_PUSH_GUARD = ["Bash(git push:*)", "Bash(git -C * push*)", "Bash(git -C * push:*)",
                  "Bash(gh pr create:*)", "Bash(gh pr merge:*)", "Bash(gh pr review:*)"]


def ensure_hooks(target: Path) -> bool:
    """Give code-folder sessions the library's SessionStart/Stop sync, the work log and the push-policy hook."""
    settings = target / ".claude" / "settings.json"
    data = json.loads(settings.read_text()) if settings.exists() else {}
    before = json.dumps(data, sort_keys=True)
    claude_dir = Path(os.path.relpath(Path(__file__).resolve().parents[1], target)).as_posix()
    hooks = data.setdefault("hooks", {})
    if "SessionStart" not in hooks and "Stop" not in hooks:
        hook = [{"hooks": [{"type": "command", "command": "python3", "timeout": 30,
                            "args": ["${CLAUDE_PROJECT_DIR}/" + claude_dir + "/tools/mirror_repo_context.py", "--quiet"]}]}]
        hooks["SessionStart"], hooks["Stop"] = hook, json.loads(json.dumps(hook))
    # the work log for the automatic timesheet (.claude/hooks/work_log.py): one line per turn
    work_log = "${CLAUDE_PROJECT_DIR}/" + claude_dir + "/hooks/work_log.py"
    for event, mode in (("UserPromptSubmit", "prompt"), ("Stop", "stop")):
        groups = hooks.setdefault(event, [])
        if not any(work_log in h.get("args", []) for group in groups for h in group.get("hooks", [])):
            groups.append({"hooks": [{"type": "command", "command": "python3",
                                      "args": [work_log, mode], "timeout": 10}]})
    policy = "${CLAUDE_PROJECT_DIR}/" + claude_dir + "/hooks/repo_push_policy.py"
    pre = hooks.setdefault("PreToolUse", [])
    if not any(policy in h.get("args", []) for group in pre for h in group.get("hooks", [])):
        pre.append({"matcher": "Bash", "hooks": [{"type": "command", "command": "python3",
                                                  "args": [policy], "timeout": 15}]})
    perms = data.get("permissions", {})
    if "ask" in perms:
        perms["ask"] = [rule for rule in perms["ask"] if rule not in OLD_PUSH_GUARD]
        if not perms["ask"]:
            del perms["ask"]
        if not perms:
            del data["permissions"]
    if json.dumps(data, sort_keys=True) == before:
        return False
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(json.dumps(data, indent=2) + "\n")
    return True


def write_if_changed(path: Path, text: str) -> bool:
    if path.is_file() and not path.is_symlink() and path.read_text(encoding="utf-8") == text:
        return False
    if path.is_symlink():
        path.unlink()
    path.write_text(text, encoding="utf-8")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--quiet", action="store_true", help="print nothing unless something changed")
    ap.add_argument("--report-pulls", action="store_true",
                    help="print and clear the queue of files pulled into the library since the last report")
    args = ap.parse_args()
    if not CONFIG.exists():
        return 0
    for m in json.loads(CONFIG.read_text(encoding="utf-8")).get("mirrors", []):
        target = REPO_ROOT / m["target"]
        source = REPO_ROOT / m["source"]
        if not target.is_dir() or not source.is_dir():
            continue
        with open(target / LOCK, "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            pushed, pulled, conflicts, restored = sync_tree(source, target, set(m.get("local_only", [])))
            claude = write_if_changed(target / "CLAUDE.md", build_claude_md(m, source))
            agents = target / "AGENTS.md"
            if not agents.is_symlink():
                agents.unlink(missing_ok=True)
                agents.symlink_to("CLAUDE.md")
            hooks = ensure_hooks(target)

            queue_file = target / PULLED
            queue: list[dict] = json.loads(queue_file.read_text()) if queue_file.exists() else []
            when = datetime.now().isoformat(timespec="minutes")
            queue += [{"file": f, "at": when} for f in pulled]
            queue += [{"file": f, "at": when, "conflict": True} for f in conflicts]
            report, queue = (queue, []) if args.report_pulls else ([], queue)
            if queue:
                queue_file.write_text(json.dumps(queue, indent=1) + "\n")
            else:
                queue_file.unlink(missing_ok=True)

        name = m["project"]
        if pushed or pulled or conflicts or restored or claude or hooks or not args.quiet:
            print(f"context mirror {name}: {len(pushed)} file(s) to {m['target']}, {len(pulled)} back into the library,"
                  f" CLAUDE.md {'updated' if claude else 'unchanged'}" + (", hooks written" if hooks else ""))
        for f in conflicts:
            print(f"  CONFLICT {f}: both sides changed; library kept, code-folder version saved beside it")
        if restored:
            print(f"  RESTORED {len(restored)} file(s) missing from {m['target']} (more than {MAX_PULLED_DELETES} at once"
                  f" looks like a wiped folder); delete them in {m['source']} if intended: {', '.join(restored)}")
        if report:
            files = sorted({e["file"] for e in report})
            print(f"  Edited in {m['target']} since the last library session ({m['source']}/): {', '.join(files)}."
                  " Read the changes and route anything actionable (tasks, plan, progress); commit them.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
