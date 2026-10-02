#!/usr/bin/env python3
"""Keep main and the Telegram bot branch converged, and let Claude settle conflicts.

session-start   SessionStart hook on the desk. Fetches, folds origin/main and
                the remote branch into local main, and pushes main. Clean
                merges are computed in memory with `git merge-tree`, so the
                common path costs one fetch. A conflicting merge is handed to a
                detached background job and the session starts without waiting.
                No-op on any branch other than main (which covers the remote host)
                and when origin has no bot branch (no remote agent to converge with).
desk-sync       Stop hook on the workstation, i.e. the end of every agent turn.
                Opt-in: it returns at once unless RAVENSNEST_DESK_SYNC=1 is set.
                Commits whatever the turn left in the worktree, then converges and
                pushes exactly as session-start does, so a workstation turn reaches
                origin/main before the remote agent's next pull and no conflict is
                waiting the next time you commit by hand. Silent unless something
                needs saying.
resolve         Used by the remote pull/sync scripts: settle an in-progress rebase or
                merge in --repo with a headless Claude run, then finish it.
drop-gitlinks   Used by the remote sync script after `git add -A`: unstage any
                nested repo staged as a gitlink. desk-sync and session-start do the
                same inside their own commit step.

Headless runs set RAVENSNEST_GIT_RESOLVER=1 so the repo's own sync hooks stay out
of the way, never see ANTHROPIC_API_KEY (subscription auth only), and get no MCP.
Outcomes go to .git/ravensnest-converge.log; a failed background merge leaves
.git/ravensnest-converge.failed, which the next session start reports.
"""

from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REMOTE = "origin"
MAIN = "main"
BOT_BRANCH = os.environ.get("RAVENSNEST_REMOTE_BRANCH", "remote-ravensnest")
TARGETS = (f"{REMOTE}/{MAIN}", f"{REMOTE}/{BOT_BRANCH}")
GUARD_ENV = "RAVENSNEST_GIT_RESOLVER"
# Opt-in: commit and push at the end of every agent turn (see desk-sync above).
DESK_SYNC = os.environ.get("RAVENSNEST_DESK_SYNC") == "1"
CLAUDE_TIMEOUT = 1200
MAX_REBASE_STEPS = 50

RESOLVER_TOOLS = ",".join([
    "Read", "Edit", "Write", "Grep", "Glob",
    "Bash(git status:*)", "Bash(git diff:*)", "Bash(git log:*)", "Bash(git show:*)",
    "Bash(git add:*)", "Bash(git rm:*)",
])


def git(repo: Path, *args: str, timeout: int = 120, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, timeout=timeout, env=env,
    )


def out(repo: Path, *args: str) -> str:
    return git(repo, *args).stdout.strip()


def ok(repo: Path, *args: str) -> bool:
    return git(repo, *args).returncode == 0


def git_path(repo: Path, name: str) -> Path:
    path = Path(out(repo, "rev-parse", "--git-path", name))
    return path if path.is_absolute() else repo / path


def common_dir(repo: Path) -> Path:
    path = Path(out(repo, "rev-parse", "--git-common-dir"))
    return path if path.is_absolute() else repo / path


def log(repo: Path, message: str) -> None:
    stamp = dt.datetime.now().isoformat(timespec="seconds")
    with open(common_dir(repo) / "ravensnest-converge.log", "a", encoding="utf-8") as fh:
        fh.write(f"{stamp} {message}\n")


def operation(repo: Path) -> str | None:
    if git_path(repo, "rebase-merge").exists() or git_path(repo, "rebase-apply").exists():
        return "rebase"
    if git_path(repo, "MERGE_HEAD").exists():
        return "merge"
    return None


def conflicted(repo: Path) -> list[str]:
    return [p for p in out(repo, "diff", "--name-only", "--diff-filter=U").splitlines() if p]


def has_markers(path: Path) -> bool:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False
    return any(line.startswith(("<<<<<<< ", ">>>>>>> ")) for line in text.splitlines())


def claude_binary() -> str | None:
    found = shutil.which("claude")
    if found:
        return found
    for candidate in (Path.home() / ".local/bin/claude", Path("/usr/bin/claude"), Path("/usr/local/bin/claude")):
        if candidate.exists():
            return str(candidate)
    return None


def resolver_prompt(repo: Path, op: str, files: list[str]) -> str:
    if op == "rebase":
        sides = ("A rebase is replaying the Telegram bot's commits onto main. In the conflict "
                 "markers, the first side (HEAD / 'ours') is main plus already-replayed commits; "
                 "the second side ('theirs') is the bot commit being replayed.")
    else:
        sides = ("A merge is folding a remote branch into main. In the conflict markers, the first "
                 "side (HEAD / 'ours') is local main; the second side is the incoming branch.")
    listing = "\n".join(f"- {f}" for f in files)
    return f"""You are settling a git conflict in the user's ravensnest repository (a personal
markdown library). Nobody is watching this run; finish it without asking questions.

{sides}

Conflicted paths:
{listing}

For each path:
1. Read it. Use `git log`, `git show`, and `git diff` if you need to see what each side intended.
2. Produce the version that keeps every piece of information from both sides. These are
   mostly append-style notes, logs, task lists, and person files: when both sides added
   entries, keep both, in sensible (usually chronological) order, without duplicating an
   entry that appears on both sides. When both sides edited the same line differently,
   prefer the more recent or more complete wording and keep anything only one side has.
   Generated tables and JSON state files must stay valid.
3. Remove every conflict marker line (<<<<<<<, =======, >>>>>>>).
4. Stage the result with `git add <path>`. For a modify/delete conflict, keep the file
   (with the modified content) unless the deletion is clearly a deliberate rename, in which
   case `git rm <path>` and make sure the content survives at the new path.

Touch only the conflicted paths (plus a rename target, if any). Do not commit, continue the
{op}, push, or run any other git command that changes history. End with one line per path
saying what you kept."""


def run_resolver(repo: Path, op: str, files: list[str]) -> bool:
    binary = claude_binary()
    if not binary:
        log(repo, "resolver: claude binary not found")
        return False
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    env[GUARD_ENV] = "1"
    cmd = [
        binary, "-p", resolver_prompt(repo, op, files),
        "--allowedTools", RESOLVER_TOOLS,
        "--strict-mcp-config", "--no-session-persistence",
    ]
    log(repo, f"resolver: {op} conflict in {len(files)} path(s): {', '.join(files)}")
    try:
        result = subprocess.run(cmd, cwd=repo, env=env, capture_output=True, text=True,
                                timeout=CLAUDE_TIMEOUT, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        log(repo, "resolver: claude run timed out")
        return False
    summary = (result.stdout or result.stderr).strip().replace("\n", " | ")
    log(repo, f"resolver: claude exit {result.returncode}: {summary[:1500]}")
    for rel in files:
        path = repo / rel
        if path.exists():
            if has_markers(path):
                log(repo, f"resolver: markers remain in {rel}")
                return False
            git(repo, "add", "--", rel)
        else:
            git(repo, "rm", "-q", "--cached", "--ignore-unmatch", "--", rel)
    remaining = conflicted(repo)
    if remaining:
        log(repo, f"resolver: still unmerged: {', '.join(remaining)}")
        return False
    return True


def resolve(repo: Path) -> bool:
    """Drive the in-progress rebase or merge in repo to completion."""
    editor_env = {**os.environ, "GIT_EDITOR": "true"}
    for _ in range(MAX_REBASE_STEPS):
        op = operation(repo)
        if op is None:
            return True
        files = conflicted(repo)
        if files and not run_resolver(repo, op, files):
            return False
        if op == "merge":
            result = git(repo, "commit", "--no-edit", "-q", env=editor_env)
            if result.returncode != 0:
                log(repo, f"resolve: merge commit failed: {result.stderr.strip()}")
                return False
            return True
        result = git(repo, "rebase", "--continue", env=editor_env, timeout=300)
        if result.returncode != 0 and operation(repo) == "rebase" and not conflicted(repo):
            # A replayed commit became empty once its conflict was settled.
            result = git(repo, "rebase", "--skip", env=editor_env, timeout=300)
            if result.returncode != 0 and not conflicted(repo):
                log(repo, f"resolve: rebase stuck: {result.stderr.strip()}")
                return False
    log(repo, "resolve: gave up after too many rebase steps")
    return False


def merge_in_memory(repo: Path, head: str, targets: list[str]) -> tuple[str | None, list[str]]:
    """Fold targets into head without touching the worktree. Returns (commit, folded) or (None, _) on conflict."""
    current, folded = head, []
    for target in targets:
        if ok(repo, "merge-base", "--is-ancestor", target, current):
            continue
        folded.append(target)
        if ok(repo, "merge-base", "--is-ancestor", current, target):
            current = out(repo, "rev-parse", target)
            continue
        result = git(repo, "merge-tree", "--write-tree", current, target)
        if result.returncode != 0:
            return None, folded
        tree = result.stdout.splitlines()[0].strip()
        current = out(repo, "commit-tree", tree, "-p", current, "-p", target,
                      "-m", f"merge: fold {target} into {MAIN}")
        if not current:
            return None, folded
    return current, folded


def fetch(repo: Path) -> bool:
    try:
        if git(repo, "fetch", "-q", REMOTE, MAIN, BOT_BRANCH, timeout=20).returncode == 0:
            return True
        return git(repo, "fetch", "-q", REMOTE, timeout=20).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def publish(repo: Path, commit: str, head: str) -> list[str]:
    """Push commit to origin/main and fast-forward the local checkout if it still sits on head."""
    notes = []
    if commit != out(repo, "rev-parse", "--verify", "-q", f"{REMOTE}/{MAIN}"):
        push = git(repo, "push", "-q", REMOTE, f"{commit}:refs/heads/{MAIN}", timeout=60)
        if push.returncode == 0:
            notes.append("pushed main")
        else:
            notes.append("push of main was rejected; the next session start retries")
            log(repo, f"publish: push failed: {push.stderr.strip()}")
    if commit != head:
        if out(repo, "rev-parse", "HEAD") != head or out(repo, "rev-parse", "--abbrev-ref", "HEAD") != MAIN:
            notes.append("local checkout moved meanwhile; it catches up next session start")
        elif ok(repo, "merge", "--ff-only", "-q", commit):
            notes.append(f"local main now at {commit[:7]}")
        else:
            notes.append("uncommitted local edits overlap the incoming changes, so the checkout "
                         "was not updated; commit or stash them and the next start fast-forwards")
    return notes


def drop_gitlinks(repo: Path, label: str) -> list[str]:
    """Unstage any nested repo that `git add -A` just staged as a gitlink.

    A clone inside the worktree gets committed as a bare pointer (mode 160000, no
    .gitmodules), which every other clone sees as an empty folder. Updates to a
    gitlink that is already committed pass through untouched.
    """
    raw = git(repo, "diff", "--cached", "--raw", "--no-renames", "-z").stdout.split("\0")
    dropped = []
    for meta, path in zip(raw[0::2], raw[1::2]):
        modes = meta.lstrip(":").split()
        if len(modes) >= 2 and modes[1] == "160000" and modes[0] != "160000":
            git(repo, "reset", "-q", "--", path)
            dropped.append(path)
    for path in dropped:
        log(repo, f"{label}: left nested repo {path} out of the commit (would be a gitlink)")
        print(f"git sync: left {path} out of the commit. It is a nested git repo and would be "
              "committed as an empty gitlink; track its files as plain files instead, or add "
              "it as a submodule by hand.")
    return dropped


def commit_worktree(repo: Path, label: str) -> bool:
    """Commit everything the turn left behind. Returns True if a commit was made."""
    if not out(repo, "status", "--porcelain"):
        return False
    if git(repo, "add", "-A").returncode != 0:
        log(repo, f"{label}: git add -A failed")
        return False
    drop_gitlinks(repo, label)
    if not out(repo, "diff", "--cached", "--name-only"):
        return False  # everything dirty was ignored
    stamp = dt.datetime.now().isoformat(timespec="seconds")
    env = {**os.environ, "GIT_EDITOR": "true"}
    result = git(repo, "commit", "-q", "-m", f"{label}: {stamp}", env=env)
    if result.returncode != 0:
        log(repo, f"{label}: commit failed: {(result.stderr or result.stdout).strip()}")
        return False
    return True


def spawn_background_merge(repo: Path, head: str) -> None:
    subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), "background-merge", "--repo", str(repo), "--head", head],
        cwd=repo, start_new_session=True, stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def converge(repo: Path, label: str) -> list[str]:
    """Fold the remote branches into local main and push. The caller holds the lock."""
    if not fetch(repo):
        return ["fetch failed (offline?); skipped"]
    head = out(repo, "rev-parse", "HEAD")
    targets = [t for t in TARGETS if ok(repo, "rev-parse", "--verify", "-q", t)]
    commit, folded = merge_in_memory(repo, head, targets)
    if commit is None:
        log(repo, f"{label}: conflict folding {', '.join(folded)}; starting background merge")
        spawn_background_merge(repo, head)
        return [f"{', '.join(folded)} conflicts with local main; a background "
                "Claude run is merging it and will push main when done"]
    if commit == head and commit == out(repo, "rev-parse", "--verify", "-q", f"{REMOTE}/{MAIN}"):
        return []
    notes = publish(repo, commit, head)
    what = f"folded {', '.join(folded)}" if folded else "local commits were unpushed"
    log(repo, f"{label}: {what}; {'; '.join(notes)}")
    return [f"{what}; {'; '.join(notes)}"]


class Lock:
    def __init__(self, repo: Path):
        self.fh = open(common_dir(repo) / "ravensnest-converge.lock", "w")

    def acquire(self, wait: float) -> bool:
        deadline = time.monotonic() + wait
        while True:
            try:
                fcntl.flock(self.fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return True
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    return False
                time.sleep(0.5)


def session_start(repo: Path) -> int:
    if os.environ.get(GUARD_ENV):
        return 0
    if out(repo, "rev-parse", "--abbrev-ref", "HEAD") != MAIN or operation(repo):
        return 0
    lock = Lock(repo)
    if not lock.acquire(wait=0):
        return 0  # a background merge is running
    failed = common_dir(repo) / "ravensnest-converge.failed"
    report = []
    if failed.exists():
        report.append("git converge: the last background merge did not finish: "
                      + failed.read_text(encoding="utf-8").strip()
                      + " (tell the user; details in .git/ravensnest-converge.log)")
        failed.unlink()
    if not ok(repo, "rev-parse", "--verify", "-q", f"{REMOTE}/{BOT_BRANCH}"):
        return 0
    if DESK_SYNC:
        # Whatever an editor or another agent left lying around is committed first,
        # so it merges as history instead of blocking the fast-forward further down.
        commit_worktree(repo, "desk sync")
    report += [f"git converge: {line}" for line in converge(repo, "session-start")]
    if report:
        print("\n".join(report))
    return 0


def desk_sync(repo: Path) -> int:
    """Stop hook: commit this turn's work, converge, push. Quiet on the happy path."""
    if not DESK_SYNC or os.environ.get(GUARD_ENV):
        return 0
    if out(repo, "rev-parse", "--abbrev-ref", "HEAD") != MAIN or operation(repo):
        return 0  # off main (this is how the remote clone opts out) or mid-merge
    lock = Lock(repo)
    if not lock.acquire(wait=0):
        return 0  # a background merge is running; it pushes what it finds
    commit_worktree(repo, "desk sync")
    for line in converge(repo, "desk-sync"):
        # Successful pushes are the common case and say nothing; only trouble surfaces.
        if any(word in line for word in ("rejected", "conflicts", "not updated", "failed")):
            print(f"git sync: {line}")
    return 0


def background_merge(repo: Path, head: str) -> int:
    lock = Lock(repo)
    if not lock.acquire(wait=120):
        log(repo, "background-merge: lock busy; giving up")
        return 1
    failed = common_dir(repo) / "ravensnest-converge.failed"
    worktree = Path(tempfile.mkdtemp(prefix="ravensnest-merge-"))
    start = head
    try:
        for attempt in range(3):
            fetch(repo)
            add = git(repo, "worktree", "add", "-q", "--detach", str(worktree), start, timeout=600)
            if add.returncode != 0:
                raise RuntimeError(f"worktree add failed: {add.stderr.strip()}")
            for target in TARGETS:
                if not ok(worktree, "rev-parse", "--verify", "-q", target):
                    continue
                if ok(worktree, "merge-base", "--is-ancestor", target, "HEAD"):
                    continue
                merge = git(worktree, "merge", "--no-edit", "-q", "-m",
                            f"merge: fold {target} into {MAIN}", target, timeout=600)
                if merge.returncode != 0 and operation(worktree) != "merge":
                    raise RuntimeError(f"merge of {target} failed: {merge.stderr.strip()}")
                if merge.returncode != 0 and not resolve(worktree):
                    raise RuntimeError(f"could not settle conflicts folding {target}")
            commit = out(worktree, "rev-parse", "HEAD")
            git(repo, "worktree", "remove", "--force", str(worktree))
            push = git(repo, "push", "-q", REMOTE, f"{commit}:refs/heads/{MAIN}", timeout=60)
            if push.returncode == 0:
                notes = publish(repo, commit, head)
                log(repo, f"background-merge: done at {commit[:7]}; {'; '.join(notes)}")
                return 0
            log(repo, f"background-merge: push rejected (attempt {attempt + 1}); retrying on fresh origin")
            start = commit
            worktree = Path(tempfile.mkdtemp(prefix="ravensnest-merge-"))
        raise RuntimeError("push to main kept being rejected")
    except Exception as exc:  # noqa: BLE001 - every failure must land in the log
        log(repo, f"background-merge: failed: {exc}")
        failed.write_text(f"{dt.date.today().isoformat()} {exc}\n", encoding="utf-8")
        return 1
    finally:
        if worktree.exists():
            git(repo, "worktree", "remove", "--force", str(worktree))
            shutil.rmtree(worktree, ignore_errors=True)
        git(repo, "worktree", "prune")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("session-start")
    s.add_argument("--repo", default=os.environ.get("CLAUDE_PROJECT_DIR", "."))
    d = sub.add_parser("desk-sync")
    d.add_argument("--repo", default=os.environ.get("CLAUDE_PROJECT_DIR", "."))
    r = sub.add_parser("resolve")
    r.add_argument("--repo", required=True)
    b = sub.add_parser("background-merge")
    b.add_argument("--repo", required=True)
    b.add_argument("--head", required=True)
    g = sub.add_parser("drop-gitlinks")
    g.add_argument("--repo", required=True)
    args = parser.parse_args()
    repo = Path(args.repo).resolve()

    if args.cmd == "drop-gitlinks":
        drop_gitlinks(repo, "remote sync")
        return 0

    if args.cmd in ("session-start", "desk-sync"):
        try:
            if not sys.stdin.isatty():
                sys.stdin.read()  # hook payload; not needed
            return session_start(repo) if args.cmd == "session-start" else desk_sync(repo)
        except Exception as exc:  # noqa: BLE001 - never block a session over sync
            print(f"git {args.cmd}: skipped ({exc})")
            return 0
    if args.cmd == "resolve":
        if resolve(repo):
            log(repo, "resolve: done")
            return 0
        return 1
    return background_merge(repo, args.head)


if __name__ == "__main__":
    raise SystemExit(main())
