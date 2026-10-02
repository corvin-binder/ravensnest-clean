#!/usr/bin/env python3
"""Block Claude Code tool calls that would manage nested neighbor repos."""

import json
import re
import sys


NEIGHBOR_GIT_PATTERNS = [
    r"(^|[/\s'\"`])company-lib/\.git(/|[\s'\"`]|$)",
    r"(^|[/\s'\"`])writing-lib/\.git(/|[\s'\"`]|$)",
    r"(^|[\s'\"`])git\s+-C\s+[^\n]*company-lib(\s|$)",
    r"(^|[\s'\"`])git\s+-C\s+[^\n]*writing-lib(\s|$)",
    r"(^|[\s'\"`])cd\s+company-lib\s*(&&|;).*\bgit\b",
    r"(^|[\s'\"`])cd\s+writing-lib\s*(&&|;).*\bgit\b",
]


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    tool_name = payload.get("tool_name", "")
    tool_input = payload.get("tool_input") or {}

    texts = []
    if tool_name == "Bash":
        texts.append(str(tool_input.get("command", "")))
    elif tool_name == "apply_patch":
        patch = str(tool_input.get("command", ""))
        texts.extend(
            line.split(":", 1)[1].strip()
            for line in patch.splitlines()
            if re.match(r"^\*\*\* (?:Add|Update|Delete) File:", line)
        )
    for key in ("file_path", "path"):
        if key in tool_input:
            texts.append(str(tool_input[key]))

    haystack = "\n".join(texts)
    if any(re.search(pattern, haystack, re.DOTALL) for pattern in NEIGHBOR_GIT_PATTERNS):
        print(
            "Blocked: manage ravensnest git from the repo root only. "
            "Do not touch company-lib/.git or writing-lib/.git from this workspace.",
            file=sys.stderr,
        )
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
