#!/usr/bin/env python3
"""PreToolUse hook (Bash): a kill whose target is not exactly named becomes a permission prompt.

A command like `pkill -f "<name>" -n` is dangerous: BSD pkill stops reading options at the first
pattern, so `-n` becomes a second pattern and every process with "-n" in its command line gets
SIGTERM: browser renderers, editor helpers, terminals, dictation. This hook makes that class
of command a question to the user instead of something a session can run by itself.

Runs silently (normal permission flow):
  kill <pid> ...           numeric PIDs of ordinary processes
  kill $! / kill %1        the shell's own background jobs
  kill $VAR                when the same command sets VAR=$! or VAR=$(lsof -ti :PORT)
  kill $(lsof -ti :PORT)   whatever listens on one named port
  lsof -ti :PORT | xargs kill
  kill -0 / kill -l        probes, nothing dies

Asks:
  pkill, killall           always: they kill by pattern or name
  kill with pgrep/ps/grep output, an unexplained variable, PID 0, 1 or a negative PID
  kill of a PID that belongs to an application or the system
  xargs kill fed by anything other than a single-port lsof
  launchctl kill|bootout|stop|remove, osascript telling an app to quit
"""

from __future__ import annotations

import json
import re
import shlex
import subprocess
import sys

QUOTED = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", re.S)
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?^\s*\2\s*$", re.S | re.M)
SUBST = re.compile(r"\$\(([^()]*)\)|`([^`]*)`")
PORT_LSOF = re.compile(r"^\s*lsof\b(?=[^|;&]*\s-\w*t)(?=[^|;&]*\s-\w*i)[^|;&]*:\d+[^|;&]*$", re.I)
WRAPPERS = {"command", "exec", "nohup", "builtin", "time", "env", "sudo"}
SYSTEM_PREFIXES = ("/Applications/", "/System/", "/usr/libexec/", "/sbin/", "/usr/sbin/", "/Library/")
TRIGGER = re.compile(r"\b(pkill|killall|kill|launchctl|osascript)\b")


def prepare(command: str) -> tuple[str, list[str]]:
    """Drop heredoc bodies, lift $(...) and backtick substitutions out into placeholders, and
    blank shell operators inside what remains quoted."""
    command = HEREDOC.sub(lambda m: m.group(0).split("\n", 1)[0] + " HEREDOC", command)
    subs: list[str] = []

    def lift(m: re.Match) -> str:
        subs.append(m.group(1) if m.group(1) is not None else m.group(2))
        return f"__SUBST{len(subs) - 1}__"

    for _ in range(6):
        command, n = SUBST.subn(lift, command)
        if not n:
            break
    command = QUOTED.sub(lambda m: re.sub(r"[;&|<>\n(){}]", " ", m.group(0)), command)
    return command, subs


def tokens_of(part: str) -> list[str]:
    part = part.strip().lstrip("({! ").rstrip(")} ")
    try:
        tokens = shlex.split(part)
    except ValueError:
        tokens = part.split()
    while tokens and (re.match(r"^\w+=", tokens[0]) or tokens[0] in WRAPPERS):
        tokens = tokens[1:]
    if tokens and tokens[0] == "timeout":
        tokens = [t for t in tokens[1:] if not t.startswith("-")][1:]
    return tokens


def pid_problem(pid: int) -> str | None:
    if pid <= 1:
        return f"PID {pid} is a process group, every process, or launchd"
    try:
        comm = subprocess.run(["ps", "-o", "comm=", "-p", str(pid)], capture_output=True,
                              text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    if comm.startswith(SYSTEM_PREFIXES):
        return f"PID {pid} is {comm}"
    return None


def kill_problem(args: list[str], command: str, subs: list[str]) -> str | None:
    targets = []
    signal_seen = False
    for i, a in enumerate(args):
        if a in ("-0", "-l", "-L"):
            return None
        if a == "--":
            targets += args[i + 1:]
            break
        if a.startswith("-") and not targets and not signal_seen:
            signal_seen = True  # the one signal option: -9, -TERM, -s (its value is skipped below)
            continue
        if i and args[i - 1] in ("-s", "-n"):
            continue
        targets.append(a)
    if not targets:
        return None
    for t in targets:
        if re.fullmatch(r"-?\d+", t):
            problem = pid_problem(int(t))
            if problem:
                return problem
        elif t == "$!" or re.fullmatch(r"%[\w+-]*", t):
            continue
        elif m := re.fullmatch(r"__SUBST(\d+)__", t):
            inner = subs[int(m.group(1))]
            if not PORT_LSOF.match(inner):
                return f"its targets come from `{inner.strip()[:80]}`, not from one named port"
        elif m := re.fullmatch(r"\$\{?(\w+)\}?", t):
            var = m.group(1)
            own = re.search(rf"\b{var}=\"?\$!", command)
            port = re.search(rf"\b{var}=\"?__SUBST(\d+)__", command)
            if not own and not (port and PORT_LSOF.match(subs[int(port.group(1))])):
                return f"${var} is not set from $! or a single-port lsof in this command"
        else:
            return f"target `{t[:60]}` is not a PID"
    return None


def segment_problem(tokens: list[str], before_pipe: str, command: str, subs: list[str]) -> str | None:
    head = tokens[0].rsplit("/", 1)[-1]
    if head in ("pkill", "killall"):
        note = ""
        rest = tokens[1:]
        seen_pattern = False
        for a in rest:
            if not a.startswith("-"):
                seen_pattern = True
            elif seen_pattern:
                note = f" Here `{a}` comes after the pattern, so macOS reads it as a second pattern, not an option."
                break
        return f"`{head}` kills by name or pattern, not by PID.{note}"
    if head == "kill":
        return kill_problem(tokens[1:], command, subs)
    if head == "xargs":
        rest = [t.rsplit("/", 1)[-1] for t in tokens[1:]]
        if "kill" in rest or "pkill" in rest or "killall" in rest:
            if not PORT_LSOF.match(before_pipe):
                return "`xargs kill` is fed by something other than a single-port lsof"
        return None
    if head == "launchctl" and len(tokens) > 1 and tokens[1] in ("kill", "bootout", "stop", "remove", "unload"):
        return f"`launchctl {tokens[1]}` stops a system or user service"
    if head == "osascript" and re.search(r"\bquit\b", " ".join(tokens), re.I):
        return "`osascript ... quit` closes an application"
    return None


def problems(command: str) -> list[str]:
    prepared, subs = prepare(command)
    found = []
    texts = [prepared] + subs
    for text in texts:
        for statement in re.split(r"&&|\|\||[;\n]|&(?!>)", text):
            parts = statement.split("|")
            for i, part in enumerate(parts):
                tokens = tokens_of(part)
                if not tokens:
                    continue
                problem = segment_problem(tokens, "|".join(parts[:i]), prepared, subs)
                if problem:
                    found.append(problem)
    return found


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    if payload.get("tool_name") != "Bash":
        return 0
    command = str((payload.get("tool_input") or {}).get("command", ""))
    if not TRIGGER.search(command):
        return 0
    found = problems(command)
    if not found:
        return 0
    reason = ("Kill guard: " + " ".join(dict.fromkeys(found)) + " Only a kill of exactly named,"
              " harmless targets runs unasked (a PID this session started, or the listener on one"
              " port: `kill $(lsof -ti :PORT)`). Allow this one?")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": "ask",
                                             "permissionDecisionReason": reason}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
