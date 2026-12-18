#!/usr/bin/env python3
"""Run receipt: what an agent turn read, wrote and changed outside the repo, a few lines per answer.

    run_receipt.py prompt   UserPromptSubmit: start a fresh ledger for this session's turn
    run_receipt.py pre      PreToolUse (Bash): snapshot the working tree before the command
    run_receipt.py post     PostToolUse (all tools): record what the call read, wrote or changed
    run_receipt.py stop     Stop: show the receipt at the desk (Telegram runs: silent, the bot sends it)

Most bot work goes through Bash (`cat >>`, Python heredocs, `google_workspace.py`), so counting only
Read/Edit/Write calls misses nearly all of it. Writes are therefore measured, not guessed: each Bash
call is bracketed by a `git status` snapshot, and a file whose status, size or mtime moved during the
call, or that a commit made during the call touched, counts as written. Reads are parsed from the
command (cat, sed, head, grep with file arguments …), which is a lower bound: a Python script reading
files is invisible.

Written files are sorted into tiers by path (TIERS): log (raw memory, expected on every message),
working (tasks, projects, people, open questions), self-model (identity, conditions, synthesis,
wisdom, positions, history) and harness (.claude/, _prompts/, the CLAUDE.md files). A message that
writes nothing at all is flagged, since every substantive message should at least reach the daily log.

The ledger is `.local_conversations/receipts/<session>.json` (gitignored); telegram_daily.py reads it
after each run (`ledger`, `line`). The hook never blocks a turn; any failure is swallowed.
"""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
LEDGERS = ROOT / ".local_conversations" / "receipts"

READ_TOOLS = {"Read"}
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
SEARCH_TOOLS = {"Grep", "Glob"}
WEB_TOOLS = {"WebSearch", "WebFetch"}
AGENT_TOOLS = {"Agent", "Task"}
# Shell commands whose file arguments are reads.
READ_CMDS = {"cat", "head", "tail", "sed", "awk", "grep", "rg", "less", "more", "wc", "diff", "jq", "cut", "sort",
             "uniq", "nl"}
# Google writes: workspace-mcp tools that change something, and the CLI fallback's write verbs.
GOOGLE_MCP = re.compile(r"mcp__workspace-mcp__manage_")
GOOGLE_CLI = re.compile(r"google_workspace\.py\s+(?:tasks\s+(?:add|update|done|delete|close-ticked)"
                        r"|calendar\s+(?:add|update|delete))\b")

# First matching prefix wins; anything else in the repo is "working".
TIERS = (
    ("log", ("daily_logs/", "_log/", "content/zources/", "content/tracking/")),
    ("self-model", ("content/identity/", "content/conditions/", "content/synthesis/", "content/wisdom/",
                    "content/positions/", "content/history/")),
    ("harness", (".claude/", "_prompts/", "ravensnest-clean/", "CLAUDE.md", "AGENTS.md", "SETUP.md")),
)
TIER_ORDER = ("log", "working", "self-model", "harness")


def tier(path: str) -> str:
    for name, prefixes in TIERS:
        if any(path.startswith(p) or (not p.endswith("/") and path.endswith("/" + p)) for p in prefixes):
            return name
    return "working"


# --- ledger -----------------------------------------------------------------------------------

def ledger_path(session: str, folder: Path = LEDGERS) -> Path:
    clean = re.sub(r"[^A-Za-z0-9_-]", "", str(session or "unknown"))[:64] or "unknown"
    return folder / f"{clean}.json"


def empty() -> dict:
    return {"started": time.time(), "read": [], "wrote": [], "google": 0, "search": 0, "web": 0, "agents": 0,
            "skills": [], "commits": 0}


def ledger(session: str, folder: Path = LEDGERS) -> dict:
    try:
        return {**empty(), **json.loads(ledger_path(session, folder).read_text())}
    except (OSError, ValueError):
        return empty()


def save(session: str, data: dict, folder: Path = LEDGERS) -> None:
    path = ledger_path(session, folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(path)


def add(data: dict, key: str, items) -> None:
    seen = set(data[key])
    data[key] += [i for i in items if i not in seen and not seen.add(i)]


# --- paths and snapshots ----------------------------------------------------------------------

def rel(path: str, cwd: str | None = None, root: Path = ROOT) -> str | None:
    """A path relative to the repo root, or None for anything outside it (/tmp scratch files)."""
    if not path:
        return None
    p = Path(path)
    if not p.is_absolute():
        p = Path(cwd or root) / p
    try:
        return os.path.normpath(p.resolve().relative_to(root.resolve())).replace(os.sep, "/")
    except (ValueError, OSError):
        return None


def git(root: Path, *args: str) -> str:
    out = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=8)
    return out.stdout if out.returncode == 0 else ""


def snapshot(root: Path = ROOT) -> dict:
    """HEAD plus every dirty or untracked path with its status, size and mtime."""
    files = {}
    entries = git(root, "status", "--porcelain=v1", "-z", "-uall").split("\0")
    skip = False
    for entry in entries:
        if skip or len(entry) < 4:
            skip = False
            continue
        code, path = entry[:2], entry[3:]
        skip = code[0] in "RC"   # a rename carries its old path as the next entry
        try:
            st = (root / path).stat()
            files[path] = [code, st.st_size, st.st_mtime_ns]
        except OSError:
            files[path] = [code, -1, 0]
    return {"head": git(root, "rev-parse", "HEAD").strip(), "files": files}


def changed(before: dict, after: dict, root: Path = ROOT) -> tuple[list[str], int]:
    """Paths written between two snapshots, and how many commits were made in between."""
    paths = {p for p, v in after["files"].items() if before["files"].get(p) != v}
    paths |= {p for p in before["files"] if p not in after["files"]}   # committed or reverted
    commits = 0
    if before["head"] and after["head"] and before["head"] != after["head"]:
        paths |= set(filter(None, git(root, "diff", "--name-only", before["head"], after["head"]).splitlines()))
        commits = len(git(root, "rev-list", f"{before['head']}..{after['head']}").split())
    return sorted(paths), commits


def bash_reads(command: str, cwd: str | None, root: Path = ROOT) -> list[str]:
    """Files a shell command reads with cat, sed, grep and the like (directories and globs aside)."""
    found = []
    body = re.sub(r"<<-?\s*'?(\w+)'?.*?^\1$", "", command, flags=re.S | re.M)   # heredoc bodies are data
    for segment in re.split(r"&&|\|\||[;|\n]", body):
        try:
            words = shlex.split(segment, comments=True)
        except ValueError:
            words = segment.split()
        words = [w for w in words if not re.match(r"^\w+=", w)] or [""]
        if os.path.basename(words[0]) not in READ_CMDS:
            continue
        for word in words[1:]:
            if word.startswith("-") or word.startswith(">"):
                continue
            path = rel(word, cwd, root)
            if path and (root / path).is_file():
                found.append(path)
    return found


# --- hook events ------------------------------------------------------------------------------

def on_prompt(data: dict, folder: Path = LEDGERS) -> None:
    save(data.get("session_id"), empty(), folder)


def pending_path(data: dict, folder: Path) -> Path:
    key = data.get("tool_use_id") or data.get("session_id") or "unknown"
    return folder / "pending" / (re.sub(r"[^A-Za-z0-9_-]", "", str(key))[:80] + ".json")


def on_pre(data: dict, folder: Path = LEDGERS, root: Path = ROOT) -> None:
    if data.get("tool_name") != "Bash":
        return
    path = pending_path(data, folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(snapshot(root)))


def on_post(data: dict, folder: Path = LEDGERS, root: Path = ROOT) -> None:
    session, name = data.get("session_id"), data.get("tool_name") or ""
    args, cwd = data.get("tool_input") or {}, data.get("cwd")
    led = ledger(session, folder)
    if name in READ_TOOLS:
        add(led, "read", filter(None, [rel(args.get("file_path"), cwd, root)]))
    elif name in EDIT_TOOLS:
        add(led, "wrote", filter(None, [rel(args.get("file_path") or args.get("notebook_path"), cwd, root)]))
    elif name in SEARCH_TOOLS:
        led["search"] += 1
    elif name in WEB_TOOLS or name.startswith("mcp__brave-search__"):
        led["web"] += 1
    elif name in AGENT_TOOLS:
        led["agents"] += 1
    elif name == "Skill":
        add(led, "skills", filter(None, [args.get("skill")]))
    elif GOOGLE_MCP.match(name):
        led["google"] += 1
    elif name == "Bash":
        command = args.get("command") or ""
        add(led, "read", bash_reads(command, cwd, root))
        led["google"] += len(GOOGLE_CLI.findall(command))
        pending = pending_path(data, folder)
        try:
            before = json.loads(pending.read_text())
            pending.unlink()
        except (OSError, ValueError):
            before = None
        if before:
            paths, commits = changed(before, snapshot(root), root)
            add(led, "wrote", paths)
            led["commits"] += commits
    save(session, led, folder)


# --- the line ---------------------------------------------------------------------------------

def plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def line(led: dict, head: list[str] | None = None, seconds: float | None = None, failed: bool = False) -> str:
    """One count per line (the user, 2026-12-13), write lines only when not zero:

        Opus · medium effort · 72s
        read 9 files
        wrote 2 log files
        wrote 1 working file
        1 Google edit · /track
    """
    top = list(head or [])
    if seconds is not None:
        top.append(f"{seconds:.0f}s" if seconds < 90 else f"{int(seconds // 60)}m{int(seconds % 60):02d}s")
    if failed:
        top.append("failed")
    lines = [" · ".join(top)] if top else []
    lines.append(f"read {plural(len(set(led.get('read', ()))), 'file')}")
    tiers = {}
    for path in led.get("wrote", ()):
        tiers[tier(path)] = tiers.get(tier(path), 0) + 1
    lines += [f"wrote {plural(tiers[t], t + ' file')}" for t in TIER_ORDER if t in tiers]
    if not tiers and not failed:
        lines.append("nothing written")
    extras = [plural(led[key], word) for key, word in
              (("google", "Google edit"), ("web", "web lookup"), ("agents", "subagent")) if led.get(key)]
    if led.get("skills"):
        extras.append(" ".join("/" + s for s in led["skills"]))
    if extras:
        lines.append(" · ".join(extras))
    return "\n".join(lines)


def merge(total: dict, led: dict) -> dict:
    """Fold one run's ledger into the running total of a reply (folded and retried runs)."""
    for key in ("read", "wrote", "skills"):
        total.setdefault(key, [])
        add(total, key, led.get(key, ()))
    for key in ("google", "search", "web", "agents", "commits"):
        total[key] = total.get(key, 0) + led.get(key, 0)
    return total


def desk_model(transcript: str | None) -> str | None:
    """The model of the turn's last answer, read from the transcript's tail."""
    try:
        with open(transcript, "rb") as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - 200_000))
            tail = fh.read().decode("utf-8", "ignore").splitlines()
    except (OSError, TypeError):
        return None
    for raw in reversed(tail):
        try:
            model = (json.loads(raw).get("message") or {}).get("model")
        except ValueError:
            continue
        if model and not model.startswith("<"):
            match = re.match(r"claude-(\w+)", model)
            return match.group(1).capitalize() if match else model
    return None


def on_stop(data: dict, folder: Path = LEDGERS) -> str | None:
    if os.environ.get("RAVENSNEST_DAILY"):
        return None   # a Telegram run: the bot sends the receipt itself
    led = ledger(data.get("session_id"), folder)
    effort = data.get("effort")
    effort = effort.get("level") if isinstance(effort, dict) else effort
    model = desk_model(data.get("transcript_path"))
    head = [m for m in [model, effort and model != "Haiku" and f"{effort} effort"] if m]
    return line(led, head, time.time() - led["started"])


def main(argv: list[str]) -> int:
    event = argv[1] if len(argv) > 1 else ""
    try:
        data = json.loads(sys.stdin.read() or "{}")
        if event == "prompt":
            on_prompt(data)
        elif event == "pre":
            on_pre(data)
        elif event == "post":
            on_post(data)
        elif event == "stop":
            text = on_stop(data)
            if text:
                print(json.dumps({"systemMessage": text}))
    except Exception:  # noqa: BLE001 - a receipt must never get in the way of a turn
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
