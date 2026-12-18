#!/usr/bin/env python3
"""PreToolUse hook (Bash): backstop for pushes and pull requests on shared repos you do not own.

`git push` is allowed in settings, so pushes normally run without a prompt; which shared repos an
agent may push to at all is an instruction rule (the project's guide, inlined into the code
folder's generated CLAUDE.md). This hook only adds a hard prompt where a wrong push would be
expensive. The policy lives in .claude/repo_context_mirrors.json, one `push_policy` per mirror:

    "push_policy": {"allow": ["owner/name", ...], "ask": [...], "deny": [...],
                    "ask_owners": ["Owner", ...], "default": "allow"}

For example, a mirror for client work might allow pushes to your own fork, ask before any push to a
repo the client owns (`"ask_owners": ["client-org"]`), and deny one repo outright. A mirror with no
`push_policy` (and a template with no mirrors at all) leaves every push to settings.

A `git push` or a writing `gh pr` command is matched to the GitHub repo it targets (an explicit
URL or `-R owner/name`, else the remote of the directory the command runs in):

  allow  the hook stays silent and the normal permission flow applies (settings allow git push);
         a force push, `gh pr merge` and `gh pr review` are raised to ask
  ask    Claude Code shows a permission prompt for this one command
  deny   blocked

Every repo of an `ask_owners` owner is ask. Any other repo not named in a list gets `default` when
its clone sits in that mirror's `<target>/repositories/` folder or it shares a GitHub owner with a listed
repo. Every other repo (ravensnest itself included) is none of this hook's business.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / ".claude" / "repo_context_mirrors.json"
RANK = {"allow": 1, "ask": 2, "deny": 3}
SLUG = re.compile(r"github\.com[:/]+([\w.-]+/[\w.-]+?)(?:\.git)?/?$", re.I)
PR_WRITES = {"create", "merge", "review", "comment", "edit", "close", "reopen", "ready"}
PR_ALWAYS_ASK = {"merge", "review"}


def load_policies() -> list[dict]:
    try:
        mirrors = json.loads(CONFIG.read_text()).get("mirrors", [])
    except (OSError, ValueError):
        return []
    out = []
    for m in mirrors:
        p = m.get("push_policy")
        if not p:
            continue
        table = {slug.lower(): level for level in RANK for slug in p.get(level, [])}
        out.append({"table": table, "default": p.get("default", "ask"),
                    "ask_owners": {o.lower() for o in p.get("ask_owners", [])},
                    "owners": {slug.split("/")[0] for slug in table},
                    "marker": "/" + m["target"].strip("/") + "/repositories/"})
    return out


def slug_of(text: str) -> str | None:
    m = SLUG.search(text.strip())
    return m.group(1).lower() if m else None


def git_out(directory: str, *args: str) -> str:
    try:
        r = subprocess.run(["git", "-C", directory, *args], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def remote_slugs(directory: str, remote: str | None) -> set[str]:
    remotes = git_out(directory, "remote").split()
    if remote not in remotes:
        remote = "origin" if "origin" in remotes or not remotes else remotes[0]
    urls = [git_out(directory, "remote", "get-url", remote),
            git_out(directory, "config", "--get", f"remote.{remote}.url")]
    return {s for s in map(slug_of, urls) if s}


def level_for(policies: list[dict], slugs: set[str], directory: str) -> str | None:
    """Most restrictive level any policy gives these repos; None when no policy covers them."""
    found = []
    top = git_out(directory, "rev-parse", "--show-toplevel") if directory else ""
    for p in policies:
        for s in slugs:
            if s.split("/")[0] in p["ask_owners"]:
                found.append(max(p["table"].get(s, "ask"), "ask", key=RANK.get))
            elif s in p["table"]:
                found.append(p["table"][s])
            elif (top and p["marker"] in top + "/") or s.split("/")[0] in p["owners"]:
                found.append(p["default"])
    return max(found, key=RANK.get) if found else None


QUOTED = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", re.S)


HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?^\s*\2\s*$", re.S | re.M)


def neutralise_quotes(command: str) -> str:
    """Drop heredoc bodies (stray apostrophes in them would unbalance the quotes) and blank
    shell operators inside quoted strings (a multi-line commit message with `<noreply@...>`
    is one argument, not a newline, a redirect and a second command)."""
    command = HEREDOC.sub(lambda m: m.group(0).split("\n", 1)[0] + " HEREDOC", command)
    return QUOTED.sub(lambda m: re.sub(r"[;&|<>\n]", " ", m.group(0)), command)


def split_segments(command: str) -> list[list[str]]:
    segments = []
    for part in re.split(r"&&|\|\||[;\n|]", command):
        try:
            tokens = shlex.split(part)
        except ValueError:
            tokens = part.split()
        while tokens and re.match(r"^\w+=", tokens[0]):
            tokens = tokens[1:]
        if tokens:
            segments.append(tokens)
    return segments


def resolve(base: str, path: str) -> str:
    return os.path.normpath(os.path.join(base, os.path.expanduser(path)))


def inspect(tokens: list[str], cwd: str, policies: list[dict]) -> tuple[str, str] | None:
    """(level, description) when this segment is a push or PR write on a policy repo."""
    if tokens[0] == "git":
        directory, i = cwd, 1
        while i < len(tokens) and tokens[i].startswith("-"):
            if tokens[i] == "-C" and i + 1 < len(tokens):
                directory = resolve(directory, tokens[i + 1])
            i += 2 if tokens[i] in ("-C", "-c", "--git-dir", "--work-tree") else 1
        if i >= len(tokens) or tokens[i] != "push":
            return None
        args = tokens[i + 1:]
        slugs = {s for s in map(slug_of, args) if s}
        if not slugs:
            positional = [a for a in args if not a.startswith("-")]
            slugs = remote_slugs(directory, positional[0] if positional else None)
        level = level_for(policies, slugs, directory)
        if level == "allow" and any(a in ("-f", "--force", "--mirror", "--delete", "-d") or
                                    a.startswith(("--force", "+", ":")) for a in args):
            level = "ask"
        return (level, "push to " + ", ".join(sorted(slugs))) if level else None
    if tokens[0] == "gh" and len(tokens) > 2 and tokens[1] == "pr" and tokens[2] in PR_WRITES:
        slugs = set()
        for j, a in enumerate(tokens):
            if a in ("-R", "--repo") and j + 1 < len(tokens):
                value = tokens[j + 1]
            elif a.startswith("--repo="):
                value = a.split("=", 1)[1]
            else:
                continue
            slugs.add(slug_of(value) or "/".join(value.split("/")[-2:]).lower())
        if not slugs:
            slugs = remote_slugs(cwd, None)
        level = level_for(policies, slugs, cwd)
        if level == "allow" and tokens[2] in PR_ALWAYS_ASK:
            level = "ask"
        return (level, f"gh pr {tokens[2]} on " + ", ".join(sorted(slugs))) if level else None
    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    if payload.get("tool_name") != "Bash":
        return 0
    command = str((payload.get("tool_input") or {}).get("command", ""))
    if not re.search(r"\b(push|gh\s+pr)\b", command):
        return 0
    policies = load_policies()
    if not policies:
        return 0
    cwd = payload.get("cwd") or os.getcwd()
    hits = []
    for tokens in split_segments(neutralise_quotes(command)):
        if tokens[0] == "cd" and len(tokens) > 1:
            cwd = resolve(cwd, tokens[1])
            continue
        if tokens[0] not in ("git", "gh"):
            continue
        hit = inspect(tokens, cwd, policies)
        if hit:
            hits.append(hit)
    if not hits:
        return 0
    level = max((h[0] for h in hits), key=RANK.get)
    if level == "allow":
        return 0
    what = "; ".join(h[1] for h in hits if h[0] == level)
    reason = {"ask": f"Push policy: {what} needs your go (shared repo, force push, or PR merge/review)."
                     " Allow this one now?",
              "deny": f"Push policy: {what} is blocked (.claude/repo_context_mirrors.json)."}[level]
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": level,
                                             "permissionDecisionReason": reason}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
