#!/usr/bin/env python3
"""PermissionRequest hook: let the droplet's headless runs edit the harness under `.claude/`.

Claude Code treats `.claude/` as a protected path: a write there prompts even when Edit is
allowed, no allow rule pre-approves it, and in a headless `claude -p` run nobody can answer the
prompt, so the write is denied (a bot that learns a skill rule cannot save it). The droplet's
bots and the nightly review all run `claude -p`, and they are meant to be able to edit the harness;
substantial edits are listed for review in the next morning check-in (`telegram_daily.py`
`edits_digest`), so nothing changes unseen.

Scope, deliberately narrow:
  - only inside a droplet run (RAVENSNEST_RUN_MODEL is set); at the desk this prints nothing and
    the normal prompt applies;
  - only Edit / Write / NotebookEdit / MultiEdit, only on a file inside this repo's `.claude/`;
  - never the settings files or `.claude/hooks/`: the guard hooks and permission rules stay a
    desk change, so a bot cannot loosen its own guards.
Anything else gets no decision from this hook.
"""
import json
import os
from pathlib import Path
import sys

EDIT_TOOLS = {"Edit", "Write", "NotebookEdit", "MultiEdit"}
KEPT_FOR_THE_DESK = ("hooks/", "settings.json", "settings.local.json")


def decision(event, root):
    if not os.environ.get("RAVENSNEST_RUN_MODEL"):
        return None
    if event.get("tool_name") not in EDIT_TOOLS:
        return None
    tool_input = event.get("tool_input") or {}
    raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not raw:
        return None
    path = Path(raw)
    if not path.is_absolute():
        path = Path(event.get("cwd") or root) / path
    try:
        rel = path.resolve().relative_to((root / ".claude").resolve()).as_posix()
    except ValueError:
        return None
    if rel.startswith(KEPT_FOR_THE_DESK) or rel in KEPT_FOR_THE_DESK:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": {"behavior": "allow"}}}


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
    out = decision(event, root)
    if out:
        print(json.dumps(out))


if __name__ == "__main__":
    main()
