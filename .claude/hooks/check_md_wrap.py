#!/usr/bin/env python3
"""Warn when a markdown file in this repo has been written with hard-wrapped prose.

Ravensnest markdown is one line per paragraph. Hard wraps at ~80-100 columns creep in
whenever a file is authored through a Bash heredoc or a python replace-block instead of
Write/Edit, because that composes the file as terminal text. The wraps then survive every
later edit, since each edit has to match the wrapped string verbatim. They break copy-paste
into forms and documents, and they make diffs reflow whole paragraphs.

Runs as a PostToolUse hook: the write already happened, so this only reports.
"""

import json
import os
import re
import sys
import time

# `- item`, `1. item`, and the loose bullets that turn up in pasted material.
LIST_MARKER = re.compile(r"^\s*([-*+]\s|\d+[.)]\s|[-–—•✓✗▪]\s?)")
# `due: ...`, `Tags: ...`, `**Posting:** ...` — a field on its own line, not a wrapped sentence.
FIELD_LINE = re.compile(r"^\s*[*_]{0,2}[A-Za-z][A-Za-z0-9 _/-]{0,30}[*_]{0,2}:[*_]{0,2}\s")
BLOCK_START = ("#", "|", ">", "```", "~~~", "---", "===")

# Neighboring systems and raw captures keep the formatting they arrived with. The repo's own
# skills are canonical and follow the one-line-per-paragraph rule like everything else.
SKIP_DIRS = ("company-lib/", "writing-lib/", "content/zources/", "_log/")

MIN_WRAPPED_PAIRS = 3
# Only judge files this call actually wrote. A path merely named in a read command
# (grep, sed -n, cat) keeps its old mtime and is left alone.
RECENT_WRITE_SECONDS = 120


def wrapped_pairs(text: str) -> int:
    """Count line pairs that look like one paragraph split across two source lines."""
    lines = text.split("\n")
    in_fence = False
    count = 0

    for i in range(len(lines) - 1):
        raw, nxt_raw = lines[i], lines[i + 1]
        cur, nxt = raw.strip(), nxt_raw.strip()

        if cur.startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence or not cur or not nxt:
            continue
        if cur.startswith(BLOCK_START) or nxt.startswith(BLOCK_START):
            continue
        if LIST_MARKER.match(raw) or LIST_MARKER.match(nxt_raw):
            continue  # a list item opens its own block; only judge running prose
        if FIELD_LINE.match(raw) or FIELD_LINE.match(nxt_raw):
            continue  # structured field lines legitimately stand alone
        if raw.endswith("  "):  # explicit markdown hard break
            continue
        if not (65 <= len(raw) <= 115):
            continue
        # a real wrap either breaks mid-sentence or resumes in lower case
        if cur[-1] in ".!?" and not nxt[0].islower():
            continue
        count += 1

    return count


def candidate_paths(payload: dict) -> list:
    """Markdown paths named anywhere in the tool call, including inside a heredoc."""
    tool_input = payload.get("tool_input") or {}
    texts = []
    found = []
    if payload.get("tool_name") == "Bash":
        texts.append(str(tool_input.get("command", "")))
    elif payload.get("tool_name") == "apply_patch":
        # Codex passes the patch in command, including paths with spaces. Inspect
        # file headers only: filenames mentioned in the prose are not edited files.
        patch = str(tool_input.get("command", ""))
        found.extend(re.findall(
            r"^\*\*\* (?:Add File|Update File|Move to): (.+\.md)\r?$",
            patch, re.MULTILINE,
        ))
    for key in ("file_path", "path", "notebook_path"):
        if key in tool_input:
            path = str(tool_input[key])
            if path.endswith(".md"):
                found.append(path)

    found.extend(re.findall(r"[\w./~-]+\.md\b", "\n".join(texts)))
    cwd = payload.get("cwd") or os.getcwd()
    out, seen = [], set()
    for hit in found:
        path = hit if os.path.isabs(hit) else os.path.join(cwd, hit)
        path = os.path.normpath(path)
        if path not in seen:
            seen.add(path)
            out.append(path)
    return out


def in_nested_repo(path: str, root: str) -> bool:
    """True when the file belongs to another git checkout inside this one (a project clone
    under repos/, any neighbouring repo): those keep their own conventions, and a fresh clone
    or pull gives every file a recent mtime, so they would otherwise be flagged wholesale."""
    root = os.path.normpath(root)
    current = os.path.dirname(path)
    while current.startswith(root) and current != root:
        if os.path.exists(os.path.join(current, ".git")):
            return True
        current = os.path.dirname(current)
    return False


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    offenders = []

    for path in candidate_paths(payload):
        try:
            rel = os.path.relpath(path, root)
        except ValueError:
            continue
        if rel.startswith("..") or rel.startswith(SKIP_DIRS) or in_nested_repo(path, root):
            continue
        try:
            stat = os.stat(path)
            if stat.st_size > 2_000_000:
                continue
            if time.time() - stat.st_mtime > RECENT_WRITE_SECONDS:
                continue
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
        except (OSError, UnicodeDecodeError):
            continue
        if wrapped_pairs(text) >= MIN_WRAPPED_PAIRS:
            offenders.append(rel)

    if offenders:
        print(
            "Hard-wrapped markdown: " + ", ".join(offenders) + ". "
            "Ravensnest markdown is one line per paragraph — no fixed-column wrapping. "
            "This usually means the file was authored through a heredoc or a python "
            "replace-block; write each paragraph as a single line and reflow the file.",
            file=sys.stderr,
        )
        return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())
