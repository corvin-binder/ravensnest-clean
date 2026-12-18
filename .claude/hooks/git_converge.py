#!/usr/bin/env python3
"""Keep main and the remote agent's branch converged, and let Claude settle conflicts.

session-start   SessionStart hook on the workstation. Fetches, folds origin/main and
                the remote branch into local main, and pushes main. Clean
                merges are computed in memory with `git merge-tree`, so the
                common path costs one fetch. A conflicting merge is handed to a
                detached background job and the session starts without waiting.
                In a Claude app worktree (claude/* branch) it does the same in the
                primary checkout (when there is a remote branch or desk sync is on),
                then fast-forwards the session branch to main, so a new app session
                starts as current as a CLI one.
                It then links the primary checkout's gitignored code clones
                (<target>/repositories/) into the worktree, so the app's worktree
                guard lets sessions edit them (link_code_clones).
                No-op on any branch other than main (which covers the remote host)
                and when origin has no remote branch (no remote agent to converge with).
desk-sync       Stop hook on the workstation, i.e. the end of every agent turn.
                Opt-in: it returns at once unless RAVENSNEST_DESK_SYNC=1 is set.
                Commits whatever the turn left in the worktree, then converges and
                pushes exactly as session-start does, so a workstation turn reaches
                origin/main before the remote agent's next pull and no conflict is
                waiting the next time you commit by hand. Silent unless something
                needs saying.
                In a Claude app session (a linked worktree on a claude/* branch)
                it commits the turn on that branch, folds the branch into main
                in the primary checkout, pushes, and fast-forwards the session
                branch to the result, so every app turn lands on main too.
resolve         Used by the remote pull/sync scripts: settle an in-progress rebase or
                merge in --repo with a headless Claude run, then finish it.
drop-gitlinks   Used by the remote sync script after `git add -A`: unstage any
                nested repo staged as a gitlink. desk-sync and session-start do the
                same inside their own commit step.

Headless runs set RAVENSNEST_GIT_RESOLVER=1 so the repo's own sync hooks stay out
of the way, never see ANTHROPIC_API_KEY (subscription auth only), and get no MCP.
Outcomes go to .git/ravensnest-converge.log; a failed background merge leaves
.git/ravensnest-converge.failed, which the next session start reports.

Two guards keep main pushable. The turn-end sweep leaves any file over
RAVENSNEST_MAX_BLOB_MB (default 50) out of the commit and says so, because GitHub
rejects files over 100 MB and one such commit blocks every later push until history
is rewritten (a forgotten voice recording is the usual case). And a push that
fails for any reason other than origin having moved never discards the merge: the
result stays on local main, the reason is printed at the end of the turn, and the
next sync retries the push.
"""

from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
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
MB = 1024 * 1024
MAX_BLOB_MB = int(os.environ.get("RAVENSNEST_MAX_BLOB_MB", "50"))
GITHUB_LIMIT_MB = 100
PUSH_TIMEOUT = 60              # the Stop hook waits on this one
BACKGROUND_PUSH_TIMEOUT = 300  # detached, so a slow uplink gets room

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
            # --continue also refuses over unstaged edits (a hook run by the resolver),
            # and --skip would then drop the settled commit with them. Skip only a pick
            # that really is empty: index and tree both match HEAD.
            if not (ok(repo, "diff", "--cached", "--quiet", "HEAD") and ok(repo, "diff", "--quiet")):
                said = (result.stderr or result.stdout).strip().replace("\n", " | ")
                log(repo, f"resolve: rebase --continue refused and the pick is not empty: {said}")
                return False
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


def oversized_unpushed(repo: Path, commit: str) -> list[tuple[int, str]]:
    """Files over GitHub's hard limit in the commits origin/main lacks, as (MB, path), largest first."""
    base = f"{REMOTE}/{MAIN}"
    if not ok(repo, "rev-parse", "--verify", "-q", base):
        return []
    objects = git(repo, "rev-list", "--objects", f"{base}..{commit}").stdout
    if not objects.strip():
        return []
    check = subprocess.run(
        ["git", "cat-file", "--batch-check=%(objecttype) %(objectsize) %(rest)"],
        cwd=repo, input=objects, capture_output=True, text=True, timeout=120,
    )
    found = []
    for line in check.stdout.splitlines():
        kind, _, rest = line.partition(" ")
        size, _, path = rest.partition(" ")
        if kind == "blob" and size.isdigit() and int(size) > GITHUB_LIMIT_MB * MB:
            found.append((int(size) // MB, path))
    return sorted(found, reverse=True)


def push_main(repo: Path, commit: str, timeout: int = PUSH_TIMEOUT) -> tuple[bool, str]:
    """Push commit to origin/main. Returns (pushed, reason); a timeout is a reason, not an exception."""
    try:
        big = oversized_unpushed(repo, commit)
    except (subprocess.TimeoutExpired, OSError):
        big = []
    if big:
        size, path = big[0]
        return False, (f"{path} is {size} MB somewhere in the unpushed commits and GitHub rejects files "
                       f"over {GITHUB_LIMIT_MB} MB, so main cannot be pushed until that commit is rewritten")
    try:
        push = git(repo, "push", "-q", REMOTE, f"{commit}:refs/heads/{MAIN}", timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, f"git push timed out after {timeout}s"
    if push.returncode == 0:
        return True, ""
    return False, push.stderr.strip() or "git push failed without a message"


def fast_forward(repo: Path, commit: str, head: str) -> list[str]:
    """Move the local main checkout to commit if it still sits on head."""
    if commit == head:
        return []
    if out(repo, "rev-parse", "HEAD") != head or out(repo, "rev-parse", "--abbrev-ref", "HEAD") != MAIN:
        return ["local checkout moved meanwhile; it catches up next session start"]
    if ok(repo, "merge", "--ff-only", "-q", commit):
        return [f"local main now at {commit[:7]}"]
    return ["uncommitted local edits overlap the incoming changes, so the checkout "
            "was not updated; commit or stash them and the next start fast-forwards"]


def publish(repo: Path, commit: str, head: str) -> list[str]:
    """Push commit to origin/main and fast-forward the local checkout if it still sits on head."""
    notes = []
    if commit != out(repo, "rev-parse", "--verify", "-q", f"{REMOTE}/{MAIN}"):
        pushed, reason = push_main(repo, commit)
        if pushed:
            notes.append("pushed main")
        else:
            notes.append(f"push of main failed ({reason.splitlines()[-1]}); local main keeps the work "
                         "and the next sync retries")
            log(repo, f"publish: push failed: {reason}")
    return notes + fast_forward(repo, commit, head)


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
              "committed as an empty gitlink; track its files as plain files instead "
              "or add it as a submodule by hand.")
    return dropped


def drop_oversized(repo: Path, label: str) -> list[str]:
    """Unstage any file over MAX_BLOB_MB that `git add -A` just staged.

    GitHub rejects files over 100 MB, and a commit carrying one makes main unpushable
    until history is rewritten. Recordings waiting in a landing folder are the usual
    case. The file stays on disk, untracked, and the notice repeats every turn until
    it is deleted or ignored.
    """
    staged = git(repo, "diff", "--cached", "--name-only", "--diff-filter=AM", "-z").stdout.split("\0")
    dropped = []
    for path in filter(None, staged):
        try:
            size = (repo / path).stat().st_size
        except OSError:
            continue
        if size <= MAX_BLOB_MB * MB:
            continue
        git(repo, "reset", "-q", "--", path)
        dropped.append(path)
        log(repo, f"{label}: left {path} ({size // MB} MB) out of the commit (over {MAX_BLOB_MB} MB)")
        print(f"git sync: left {path} ({size // MB} MB) out of the commit. GitHub rejects files over "
              f"{GITHUB_LIMIT_MB} MB and one such commit blocks every later push of main. Transcribe "
              "and delete it, or add it to .gitignore.")
    return dropped


def commit_worktree(repo: Path, label: str) -> bool:
    """Commit everything the turn left behind. Returns True if a commit was made."""
    if not out(repo, "status", "--porcelain"):
        return False
    if git(repo, "add", "-A").returncode != 0:
        log(repo, f"{label}: git add -A failed")
        return False
    drop_gitlinks(repo, label)
    drop_oversized(repo, label)
    if not out(repo, "diff", "--cached", "--name-only"):
        return False  # everything dirty was ignored
    stamp = dt.datetime.now().isoformat(timespec="seconds")
    env = {**os.environ, "GIT_EDITOR": "true"}
    result = git(repo, "commit", "-q", "-m", f"{label}: {stamp}", env=env)
    if result.returncode != 0:
        log(repo, f"{label}: commit failed: {(result.stderr or result.stdout).strip()}")
        return False
    return True


def spawn_background_merge(repo: Path, head: str, extra: list[str] | None = None) -> None:
    cmd = [sys.executable, str(Path(__file__).resolve()), "background-merge", "--repo", str(repo), "--head", head]
    for target in extra or []:
        cmd += ["--extra", target]
    subprocess.Popen(
        cmd,
        cwd=repo, start_new_session=True, stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def converge(repo: Path, label: str, extra: list[str] | None = None) -> list[str]:
    """Fold extra local branches and the remote branches into local main and push. The caller holds the lock."""
    extra = extra or []
    if not fetch(repo):
        if not extra:
            return ["fetch failed (offline?); skipped"]
        # Offline: still fold the session branch locally; the next sync pushes it.
        head = out(repo, "rev-parse", "HEAD")
        commit, folded = merge_in_memory(repo, head, extra)
        if commit is None:
            return [f"{', '.join(folded)} conflicts with local main and the fetch failed; skipped"]
        if commit != head:
            ok(repo, "merge", "--ff-only", "-q", commit)
        return ["fetch failed (offline?); folded locally, push pending"]
    head = out(repo, "rev-parse", "HEAD")
    targets = extra + [t for t in TARGETS if ok(repo, "rev-parse", "--verify", "-q", t)]
    commit, folded = merge_in_memory(repo, head, targets)
    if commit is None:
        log(repo, f"{label}: conflict folding {', '.join(folded)}; starting background merge")
        spawn_background_merge(repo, head, extra)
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


def catch_up_branch(repo: Path, branch: str) -> None:
    """Fast-forward a clean session branch to local main."""
    if not out(repo, "status", "--porcelain") and ok(repo, "merge-base", "--is-ancestor", branch, MAIN):
        ok(repo, "merge", "--ff-only", "-q", MAIN)


def link_code_clones(repo: Path, main_repo: Path) -> None:
    """Give an app worktree the gitignored code clones of the primary checkout, as symlinks.

    The clones in <target>/repositories/ (.claude/repo_context_mirrors.json) are untracked,
    so a worktree has none, and the app's worktree guard refuses writes to the primary
    checkout's copy. A link inside the worktree passes the guard and lands the edit in
    the real clone. A session opened on a code folder gets its worktree at
    <target>/.claude/worktrees/<name> but starts at the repo root, and the guard maps
    the folder onto that root, so such a worktree also gets <worktree>/repositories.
    """
    try:
        mirrors = json.loads((main_repo / ".claude" / "repo_context_mirrors.json")
                             .read_text(encoding="utf-8"))["mirrors"]
    except (OSError, ValueError, KeyError):
        return
    here = repo.resolve()
    for mirror in mirrors:
        target = mirror.get("target")
        clones = main_repo / target / "repositories" if target else None
        if clones is None or not clones.is_dir():
            continue
        links = [repo / target / "repositories"]
        if (main_repo / target / ".claude" / "worktrees") in here.parents:
            links.append(repo / "repositories")
        for link in links:
            if link.is_symlink() or link.exists() or not link.parent.is_dir():
                continue
            # A branch older than the ignore rule would see the link as untracked: that
            # blocks catch_up_branch and the turn-end sweep would commit it.
            if not ok(repo, "check-ignore", "-q", str(link.relative_to(repo))):
                continue
            try:
                link.symlink_to(clones, target_is_directory=True)
            except OSError:
                pass


def worktree_start(repo: Path, branch: str) -> int:
    """SessionStart in a Claude app worktree: converge main, then start the session from it."""
    main_repo = primary_checkout(repo)
    if main_repo is None or operation(repo):
        return 0
    report = []
    failed = common_dir(main_repo) / "ravensnest-converge.failed"
    if failed.exists():
        report.append("git converge: the last background merge did not finish: "
                      + failed.read_text(encoding="utf-8").strip()
                      + " (tell the user; details in .git/ravensnest-converge.log)")
        failed.unlink()
    remote = ok(main_repo, "rev-parse", "--verify", "-q", f"{REMOTE}/{BOT_BRANCH}")
    if (remote or DESK_SYNC) and out(main_repo, "rev-parse", "--abbrev-ref", "HEAD") == MAIN \
            and not operation(main_repo):
        lock = Lock(main_repo)
        if lock.acquire(wait=0):
            if DESK_SYNC:
                commit_worktree(main_repo, "desk sync")
            report += [f"git converge: {line}" for line in converge(main_repo, "session-start")]
    catch_up_branch(repo, branch)
    link_code_clones(repo, main_repo)
    if report:
        print("\n".join(report))
    return 0


def session_start(repo: Path) -> int:
    if os.environ.get(GUARD_ENV):
        return 0
    branch = out(repo, "rev-parse", "--abbrev-ref", "HEAD")
    if branch.startswith("claude/"):
        return worktree_start(repo, branch)
    if branch != MAIN or operation(repo):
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
        if report:
            print("\n".join(report))
        return 0
    if DESK_SYNC:
        # Whatever an editor or another agent left lying around is committed first,
        # so it merges as history instead of blocking the fast-forward further down.
        commit_worktree(repo, "desk sync")
    report += [f"git converge: {line}" for line in converge(repo, "session-start")]
    if report:
        print("\n".join(report))
    return 0


def primary_checkout(repo: Path) -> Path | None:
    """The main checkout when repo is a linked worktree of it, else None."""
    common = common_dir(repo).resolve()
    own = Path(out(repo, "rev-parse", "--absolute-git-dir")).resolve()
    if common == own or common.name != ".git":
        return None
    return common.parent


def worktree_sync(repo: Path, branch: str) -> int:
    """Stop hook in a Claude app worktree: land the turn on main, then catch the branch up."""
    main_repo = primary_checkout(repo)
    if main_repo is None or operation(repo):
        return 0
    if out(main_repo, "rev-parse", "--abbrev-ref", "HEAD") != MAIN or operation(main_repo):
        print(f"git sync: the main checkout is not on {MAIN}; {branch} was not folded in")
        return 0
    lock = Lock(main_repo)
    if not lock.acquire(wait=10):
        return 0  # a background merge is running; the next turn folds this one
    commit_worktree(repo, "desk sync")
    commit_worktree(main_repo, "desk sync")
    for line in converge(main_repo, "desk-sync", extra=[branch]):
        if any(word in line for word in ("rejected", "conflicts", "not updated", "failed")):
            print(f"git sync: {line}")
    # Bring the session up to date with main (its own work plus everyone else's).
    catch_up_branch(repo, branch)
    return 0


def desk_sync(repo: Path) -> int:
    """Stop hook: commit this turn's work, converge, push. Quiet on the happy path."""
    if not DESK_SYNC or os.environ.get(GUARD_ENV):
        return 0
    branch = out(repo, "rev-parse", "--abbrev-ref", "HEAD")
    if branch.startswith("claude/"):
        return worktree_sync(repo, branch)
    if branch != MAIN or operation(repo):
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


def background_merge(repo: Path, head: str, extra: list[str] | None = None) -> int:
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
            for target in [*(extra or []), *TARGETS]:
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
            pushed, reason = push_main(repo, commit, timeout=BACKGROUND_PUSH_TIMEOUT)
            if pushed:
                notes = publish(repo, commit, head)
                log(repo, f"background-merge: done at {commit[:7]}; {'; '.join(notes)}")
                failed.unlink(missing_ok=True)  # an earlier failure is settled; no stale alarm at the next start
                return 0
            fetch(repo)
            if ok(repo, "merge-base", "--is-ancestor", f"{REMOTE}/{MAIN}", commit):
                # Origin did not move, so the push itself failed (offline, a timeout, a
                # file over GitHub's limit). Keep the merge on local main: the turn's
                # work lands, and the resolver's work is not redone and paid for again
                # on every later turn. The next sync retries the push.
                notes = fast_forward(repo, commit, head)
                log(repo, f"background-merge: merged at {commit[:7]} but the push failed: {reason}; "
                          f"{'; '.join(notes) or 'local main unchanged'}")
                failed.write_text(f"{dt.date.today().isoformat()} merged locally at {commit[:7]}, "
                                  f"push failed: {reason.splitlines()[-1]}\n", encoding="utf-8")
                return 1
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


def payload_repo(raw: str) -> Path | None:
    """The checkout the session actually works in, from the hook payload's cwd.

    CLAUDE_PROJECT_DIR names the repo root even in a Claude app worktree session,
    so the worktree is found from cwd instead.
    """
    try:
        cwd = json.loads(raw).get("cwd")
    except (ValueError, AttributeError):
        return None
    if not cwd or not Path(cwd).is_dir():
        return None
    top = out(Path(cwd), "rev-parse", "--show-toplevel")
    return Path(top).resolve() if top else None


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
    b.add_argument("--extra", action="append", default=[])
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
                repo = payload_repo(sys.stdin.read()) or repo
            return session_start(repo) if args.cmd == "session-start" else desk_sync(repo)
        except Exception as exc:  # noqa: BLE001 - never block a session over sync
            print(f"git {args.cmd}: skipped ({exc})")
            return 0
    if args.cmd == "resolve":
        if resolve(repo):
            log(repo, "resolve: done")
            return 0
        return 1
    return background_merge(repo, args.head, args.extra)


if __name__ == "__main__":
    raise SystemExit(main())
