#!/usr/bin/env python3
"""Hand a session the ledger of the project it has started working in (see /ledger).

PostToolUse on Read, Edit and Write. Nothing happens unless the file touched lies under a root
that `.claude/ledgers.json` names, so the hook is conditioned on the folder and not on where the
session was started: a session opened at the repo root gets a project's ledger the first time it
reads one of that project's files.

    first file of a ledger project in this session   the working rules in short, the kernel entries,
                                                     how many entries hold and how many wait on them
    any file an active entry applies to              that entry, once per session, with what it rests on
    an entry file edited by hand                     a reminder that entries go through ledger.py

The hook never blocks and never fails a tool call; any error is swallowed. What a session has
already been shown is kept per session id in the system temp folder.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ledger as lg  # noqa: E402


def repo_of(path: Path) -> Path | None:
    for folder in [path, *path.parents]:
        if (folder / lg.REGISTRY).is_file():
            return folder
    return None


def context(payload: dict, state_dir: Path) -> str:
    tool_input = payload.get("tool_input") or {}
    raw = tool_input.get("file_path") or tool_input.get("path") or ""
    if not raw:
        return ""
    path = Path(raw)
    if not path.is_absolute():
        path = Path(payload.get("cwd") or ".") / path
    repo = repo_of(path.parent)
    if not repo:
        return ""
    found = lg.applies(repo, [str(path)])
    if not found:
        return ""
    session = "".join(c for c in str(payload.get("session_id") or "unknown") if c.isalnum() or c in "-_")[:64]
    state_file = state_dir / f"{session or 'unknown'}.json"
    try:
        shown = json.loads(state_file.read_text())
    except (OSError, ValueError):
        shown = {}
    out = []
    tool = f"python3 {repo / '.claude/tools/ledger.py'}"
    for slug, hit in found.items():
        ledger = hit["ledger"]
        seen = set(shown.get(slug, []))
        entries = list(ledger.entries.values())
        if "_intro" not in seen:
            seen.add("_intro")
            active = [e for e in entries if e["status"] == "active"]
            proposed = [e for e in entries if e["status"] == "proposed"]
            out.append(
                f"This file belongs to a project with a ledger ({slug}): {len(active)} entries hold, {len(proposed)} are "
                f"proposed and wait on the user's word. The readable view is {ledger.meta['dir']}/ledger_{slug}.md; the skill "
                f"is /ledger (.claude/skills/ledger/SKILL.md), read it before filing or changing anything here. In short: what "
                f"holds is what the active entries say; a decision, constraint, fact, assumption or open question that comes "
                f"up in this session is filed with `{tool} new {slug} ...` (search first with `{tool} find {slug} <words>`): "
                f"with `--holds` when the user plainly settled it in their own words, as proposed when it is ambiguous, a summary "
                f"across their remarks, possibly outdated or in conflict; an entry that holds is never rewritten, only "
                f"superseded by a new one; and only their word declines or retires.")
            kernel = [e for e in active if e.get("kernel")]
            if kernel:
                out.append("Kernel entries of this project:\n" + "\n".join(
                    f"- {e['id']} ({e['type']}) {e['title']}: {e['statement']}" for e in kernel))
        fresh = [e for eid, e in hit["hits"].items() if eid not in seen]
        if fresh:
            lines = []
            for entry in fresh:
                seen.add(entry["id"])
                lines.append(f"- {entry['id']} ({entry['type']}) {entry['title']}: {entry['statement']} Why: {entry['reason']}")
                for ref in entry["depends_on"]:
                    if ref in ledger.entries:
                        lines.append(f"    rests on {ref}: {ledger.entries[ref]['statement']}")
            out.append(f"Entries of {slug} that apply to {path.name}:\n" + "\n".join(lines))
        if hit["inside"] and payload.get("tool_name") in ("Edit", "Write"):
            out.append(f"{path.name} is a ledger entry. Entries are written with ledger.py (new, rework, relink), not by hand: "
                       f"run `{tool} validate {slug}` and `{tool} render {slug}` now, and if this entry already held, "
                       f"restore it and propose a superseding entry instead.")
        shown[slug] = sorted(seen)
    if out:
        try:
            state_dir.mkdir(parents=True, exist_ok=True)
            state_file.write_text(json.dumps(shown))
        except OSError:
            pass
    text = "\n\n".join(out)
    # Claude Code cuts additionalContext at 10,000 characters; say so instead of ending mid-entry.
    return text if len(text) <= 9000 else text[:8800] + f"\n[cut: run `{tool} for-files {path}` for the rest]"


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        text = context(payload, Path(tempfile.gettempdir()) / "ravensnest_ledger_sessions")
    except Exception:  # a broken hook must never break a tool call
        return 0
    if text:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
