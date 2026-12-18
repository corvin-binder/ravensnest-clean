#!/usr/bin/env python3
"""Run a code repo's fast CI checks on the commit being pushed, before the push leaves the machine.

Installed as a git pre-push hook in every clone under a mirror's <target>/repositories/ folder
(.claude/repo_context_mirrors.json), so a push from Claude, Codex or a terminal runs the same
checks a pull request's CI would, and a failing one stops the push. The usual failure it catches:
specs or docs that link to files existing only on another, unmerged branch, so CI's link check
fails push after push.

CI on a pull request checks out the branch merged into the default branch, not the branch itself.
So a branch behind the default branch can pass every check alone and still fail on GitHub (an
instruction file grown past a size limit there, a dependency that left a uv.lock stale). So a
branch must carry the remote default branch's current tip before it is pushed: a push that is
behind it is stopped until the default branch is merged in.

A branch with an open pull request, draft included, is what reviewers read and build on, so
working pushes to it are stopped too: further work goes on a new branch cut from it, and is merged
into the PR branch in one push on the user's word, by setting `PRECHECK_ALLOW_PR_PUSH=1` for that
push. Pushes to the default branch itself skip both rules.

Both branch rules are on by default; a mirror turns either off in its config entry:

    "precheck": {"require_default_merged": false, "block_open_pr_pushes": false}

Each pushed commit is checked out detached into a temporary worktree, as CI's checkout is, so files
that exist only in the working copy (untracked, gitignored, from another branch) cannot make a
check pass locally that fails on GitHub. Checks found per repo:

  * every `python .github/scripts/<name>.py` line in the repo's .github/workflows/*.yml files
    (stdlib checks such as link and layout checks; one that needs the repo's own environment is
    reported as skipped);
  * `uv lock --check` in every folder holding both a uv.lock and a pyproject file, since CI
    syncs with `--locked` and a stale lock fails before any test runs;
  * `pre-commit run` over the files the push changes, when the repo has a pre-commit config
    (through `uvx pre-commit` when pre-commit itself is not installed).


Usage:
    precheck_push.py install [--quiet]   install or refresh the hook in every mirror clone
    precheck_push.py check [DIR] [REF] [BRANCH]   run the checks by hand (default: current repo,
                                         HEAD); BRANCH, the remote branch, adds the open-PR rule
    precheck_push.py run REMOTE URL      what the git hook calls (reads pre-push stdin)

Skip once: `git push --no-verify`, only on the user's word.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MARKER = "# ravensnest precheck_push"
ZERO = "0" * 40
SCRIPT_RUN = re.compile(r"^\s*(?:-\s*)?(?:run:\s*)?python3?\s+(\.github/scripts/[\w./-]+\.py)((?:\s+[\w./=-]+)*)\s*$")
MISSING_DEP = re.compile(r"ModuleNotFoundError|No module named")


def git(directory: str | Path, *args: str, check: bool = False) -> str:
    r = subprocess.run(["git", "-C", str(directory), *args], capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(r.stderr.strip())
    return r.stdout.strip() if r.returncode == 0 else ""


def primary_root() -> Path:
    """The primary ravensnest checkout, so the hook never points into a disposable app worktree."""
    here = Path(__file__).resolve().parent
    common = git(here, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(common).parent if common else here.parents[1]


def mirrors() -> list[dict]:
    try:
        return json.loads((primary_root() / ".claude" / "repo_context_mirrors.json").read_text()).get("mirrors", [])
    except (OSError, ValueError):
        return []


def rules_for(repo: Path) -> dict:
    """The branch rules of the mirror whose repositories/ folder holds `repo` (both on by default)."""
    rules = {"require_default_merged": True, "block_open_pr_pushes": True}
    root = primary_root()
    for m in mirrors():
        folder = (root / m["target"].strip("/") / "repositories").resolve()
        if folder == repo.resolve().parent or folder in repo.resolve().parents:
            rules.update(m.get("precheck") or {})
    return rules


def clones() -> list[Path]:
    root = primary_root()
    found = []
    for m in mirrors():
        folder = root / m["target"].strip("/") / "repositories"
        if folder.is_dir():
            found += [d for d in sorted(folder.iterdir()) if (d / ".git").exists()]
    return found


def install(quiet: bool) -> int:
    tool = primary_root() / ".claude" / "tools" / "precheck_push.py"
    body = (f"#!/bin/sh\n{MARKER} (installed by {tool.name} install; edit the tool, not this file)\n"
            f'T="{tool}"\n[ -f "$T" ] || exit 0\nexec python3 "$T" run "$@"\n')
    done, kept = [], []
    seen = set()
    for repo in clones():
        common = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")
        if not common or common in seen:
            continue
        seen.add(common)
        hooks = Path(git(repo, "rev-parse", "--path-format=absolute", "--git-path", "hooks") or Path(common) / "hooks")
        hook = hooks / "pre-push"
        if hook.exists() and MARKER not in hook.read_text(errors="replace"):
            kept.append(repo.name)
            continue
        if not hook.exists() or hook.read_text() != body:
            hooks.mkdir(parents=True, exist_ok=True)
            hook.write_text(body)
            hook.chmod(0o755)
            done.append(repo.name)
    if not quiet or kept:
        if done:
            print(f"precheck_push: hook installed in {', '.join(done)}")
        if kept:
            print(f"precheck_push: own pre-push hook kept, no precheck in {', '.join(kept)}")
        if not done and not kept and not quiet:
            print("precheck_push: all clones up to date")
    return 0


def workflow_checks(tree: Path) -> list[list[str]]:
    commands, seen = [], set()
    for wf in sorted((tree / ".github" / "workflows").glob("*.y*ml")):
        for line in wf.read_text(errors="replace").splitlines():
            m = SCRIPT_RUN.match(line)
            if m and (tree / m.group(1)).is_file() and m.group(1) not in seen:
                seen.add(m.group(1))
                commands.append(["python3", m.group(1), *m.group(2).split()])
    return commands


def base_of(repo: Path, sha: str) -> str:
    """Where the pull request starts: the merge-base with the remote's default branch."""
    return git(repo, "merge-base", sha, default_ref(repo))


def default_ref(repo: Path) -> str:
    return git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD") or "origin/main"


def tree_checks(tree: Path, failed: list, skipped: list, ran: list) -> None:
    """The stdlib workflow scripts and the lock check on one checked-out tree."""
    for cmd in workflow_checks(tree):
        r = subprocess.run(cmd, cwd=tree, capture_output=True, text=True, timeout=300)
        name = " ".join(cmd[1:])
        if r.returncode and MISSING_DEP.search(r.stderr + r.stdout):
            skipped.append(f"{name} (needs the repo's own environment)")
        elif r.returncode:
            failed.append((name, (r.stdout + r.stderr).strip()))
        else:
            ran.append(name)
    locks = [p.parent for p in sorted(tree.rglob("uv.lock"))
             if (p.parent / "pyproject.toml").is_file() and "node_modules" not in p.parts and ".venv" not in p.parts]
    for folder in locks:
        name = f"uv lock --check in {folder.relative_to(tree) or '.'}"
        if not shutil.which("uv"):
            skipped.append(f"{name} (uv not installed)")
            continue
        r = subprocess.run(["uv", "lock", "--check"], cwd=folder, capture_output=True, text=True, timeout=300)
        (failed.append((name, (r.stdout + r.stderr).strip() + "\nRun `uv lock` there and commit the lock."))
         if r.returncode else ran.append(name))


def open_pr(repo: Path, branch: str) -> str | None:
    """The open pull request whose head is `branch`, as '#N url'; '' when none; None when unknown."""
    if not shutil.which("gh"):
        return None
    r = subprocess.run(["gh", "pr", "list", "--head", branch, "--state", "open", "--json", "number,url",
                        "--jq", '.[] | "#\\(.number) \\(.url)"'], cwd=repo, capture_output=True, text=True, timeout=60)
    return r.stdout.strip().splitlines()[0] if r.returncode == 0 and r.stdout.strip() else ("" if r.returncode == 0 else None)


def check(repo: Path, sha: str, branch: str | None = None) -> bool:
    """Run every check on `sha` in a clean detached worktree, and the branch rules when `branch`
    (the remote branch pushed to) is known; True when nothing failed."""
    tmp = Path(tempfile.mkdtemp(prefix="precheck_"))
    tree = tmp / "tree"
    failed, skipped, ran = [], [], []
    default = default_ref(repo)
    to_default = branch == default.split("/", 1)[-1]
    rules = rules_for(repo)
    try:
        git(repo, "worktree", "add", "--quiet", "--detach", str(tree), sha, check=True)
        tree_checks(tree, failed, skipped, ran)
        if (tree / ".pre-commit-config.yaml").is_file():
            runner = ["pre-commit"] if shutil.which("pre-commit") else ["uvx", "pre-commit"] if shutil.which("uvx") else None
            base = base_of(repo, sha)
            if runner is None:
                skipped.append("pre-commit (neither pre-commit nor uvx installed)")
            elif base:
                cmd = [*runner, "run", "--from-ref", base, "--to-ref", sha, "--show-diff-on-failure", "--color", "never"]
                r = subprocess.run(cmd, cwd=tree, capture_output=True, text=True, timeout=900)
                (failed.append(("pre-commit", (r.stdout + r.stderr).strip())) if r.returncode else ran.append("pre-commit"))
            else:
                skipped.append("pre-commit (no base commit to diff against)")
        if not to_default and rules["require_default_merged"]:
            subprocess.run(["git", "-C", str(repo), "fetch", "--quiet", "origin", default.split("/", 1)[-1]],
                           capture_output=True, timeout=120)
            tip = git(repo, "rev-parse", default)
            base = git(repo, "merge-base", sha, tip) if tip else ""
            if base and base != tip:
                behind = git(repo, "rev-list", "--count", f"{sha}..{tip}")
                failed.append((f"{default} merged in", f"The commit is {behind} commit(s) behind {default}, and CI tests "
                               f"the branch merged into it. Run `git fetch origin && git merge {default}`, read what "
                               "it brought in against this branch's work, and if it conflicts or breaks an assumption "
                               "of it, tell the user and settle it with them before pushing; then rerun the checks."))
            elif base:
                ran.append(f"{default} merged in")
        if branch and not to_default and rules["block_open_pr_pushes"]:
            pr = open_pr(repo, branch)
            if pr is None:
                skipped.append(f"open-PR check on {branch} (gh missing or failed)")
            elif pr and os.environ.get("PRECHECK_ALLOW_PR_PUSH") != "1":
                failed.append((f"no open PR on {branch}", f"{branch} has the open pull request {pr}. People review and "
                               "build on it, so working pushes stop here: push this work to a new branch cut from it "
                               "(`git push origin HEAD:<new-branch>`) and merge that into the PR branch in one push on "
                               "the user's word, with PRECHECK_ALLOW_PR_PUSH=1 set for that push."))
            elif pr:
                ran.append(f"PR push allowed on {branch} (PRECHECK_ALLOW_PR_PUSH=1)")
            else:
                ran.append(f"no open PR on {branch}")
    finally:
        subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force", str(tree)], capture_output=True)
        shutil.rmtree(tmp, ignore_errors=True)
        subprocess.run(["git", "-C", str(repo), "worktree", "prune"], capture_output=True)

    short = sha[:8]
    for name, out in failed:
        lines = out.splitlines()
        print(f"\n✗ {name} failed on {short}:", file=sys.stderr)
        print("\n".join(lines[-60:]), file=sys.stderr)
    for s in skipped:
        print(f"· skipped {s}", file=sys.stderr)
    if ran:
        print(f"✓ {', '.join(ran)} passed on {short}", file=sys.stderr)
    if failed:
        print(f"\nPush stopped: {len(failed)} check(s) failed. Fix the commit or the push target and push again "
              "(git push --no-verify skips this, only on the user's word).", file=sys.stderr)
    return not failed


def run_hook() -> int:
    repo = Path(git(".", "rev-parse", "--show-toplevel") or ".")
    ok = True
    for line in sys.stdin.read().splitlines():
        parts = line.split()
        if len(parts) != 4 or parts[1] == ZERO:
            continue  # malformed or a branch deletion
        ref = parts[2]
        ok &= check(repo, parts[1], ref.removeprefix("refs/heads/") if ref.startswith("refs/heads/") else None)
    return 0 if ok else 1


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else "check"
    if cmd == "install":
        return install("--quiet" in argv)
    if cmd == "run":
        return run_hook()
    if cmd == "check":
        repo = Path(git(argv[2] if len(argv) > 2 else ".", "rev-parse", "--show-toplevel") or ".")
        sha = git(repo, "rev-parse", argv[3] if len(argv) > 3 else "HEAD")
        return 0 if check(repo, sha, argv[4] if len(argv) > 4 else None) else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
