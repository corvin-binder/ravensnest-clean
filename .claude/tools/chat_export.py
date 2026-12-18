#!/usr/bin/env python3
"""Read a Claude Code session from its transcript file and write it out as Markdown.

A long session is compacted: the agent then holds a summary, not the conversation. The
transcript file on disk still has every turn, so closing out a chat (/close-chat) works
from this tool and not from memory.

    chat_export.py list                         # every turn: index, local time, who, size, first words
    chat_export.py transcript --out FILE        # the user's turns verbatim, the agent's replies quoted
        [--from N] [--to N] [--min-agent 400]   # turn range; agent notes shorter than this are left out
    chat_export.py reports --outdir DIR         # one file per subagent report (reader, checker), verbatim
        [--from N] [--to N] [--min 3000]

The session is the newest *.jsonl for the current working directory under ~/.claude/projects/;
name another with --file PATH or --session ID. Nothing is written without --out / --outdir.
Speakers: user, agent, report (a subagent's hand-back), peer (another session), and
hook / skill / notice / summary, which the transcript leaves out.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import sys

REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>\s*", re.S)
PASTE_TAG = re.compile(r"</?pasted_content[^>]*>\n?")
REPORT = re.compile(r'<agent-message from="([^"]+)">\n(.*?)\n?</agent-message>', re.S)
PEER = re.compile(r'<cross-session-message from="([^"]+)"(?: from-name="([^"]*)")?>\n(.*?)\n?</cross-session-message>', re.S)
FRAME_END = "The report follows:\n"


def session_file(args) -> pathlib.Path:
    if args.file:
        return pathlib.Path(args.file)
    base = pathlib.Path.home() / ".claude" / "projects"
    if args.session:
        hits = list(base.glob(f"*/{args.session}.jsonl"))
    else:
        slug = re.sub(r"[^A-Za-z0-9]", "-", str(pathlib.Path.cwd()))
        hits = sorted((base / slug).glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    if not hits:
        sys.exit("no session transcript found; pass --file or --session")
    return hits[-1]


def classify(role: str, text: str, summary: bool):
    """Return (speaker, name, clean text) for one text part, or None to drop it."""
    if role == "assistant":
        return ("agent", "", text.strip()) if text.strip() else None
    if summary or text.startswith("This session is being continued from a previous conversation"):
        return ("summary", "", text)
    text = REMINDER.sub("", text).strip()
    if not text:
        return None
    m = REPORT.search(text)
    if m:
        body = m.group(2)
        body = body.split(FRAME_END, 1)[1] if FRAME_END in body else body
        body = "\n".join(line[2:] if line.startswith("  ") else line for line in body.split("\n"))
        return ("report", m.group(1), body.strip())
    m = PEER.search(text)
    if m:
        return ("peer", m.group(2) or m.group(1), m.group(3).strip())
    if text.startswith(("<task-notification", "[SYSTEM NOTIFICATION")) or "<task-notification>" in text[:400]:
        return ("notice", "", text)
    if text.startswith("Stop hook feedback") or "hook additional context" in text[:80]:
        return ("hook", "", text)
    if text.startswith("Base directory for this skill:"):
        return ("skill", "", text)
    if text.startswith(("<command-name>", "<local-command", "Caveat:")):
        return ("notice", "", text)
    return ("user", "", PASTE_TAG.sub("", text).strip())


def turns(path: pathlib.Path) -> list[dict]:
    out = []
    for line in path.open(encoding="utf-8"):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if d.get("type") not in ("user", "assistant") or d.get("isSidechain"):
            continue
        content = (d.get("message") or {}).get("content")
        parts = [content] if isinstance(content, str) else [
            b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text"]
        when = None
        if d.get("timestamp"):
            when = dt.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).astimezone()
        for text in parts:
            got = classify(d["type"], text, bool(d.get("isCompactSummary")))
            if got:
                out.append({"n": len(out) + 1, "when": when, "who": got[0], "name": got[1], "text": got[2]})
    return out


def in_range(ts: list[dict], args) -> list[dict]:
    return [t for t in ts if t["n"] >= (args.start or 1) and t["n"] <= (args.to or 10**9)]


def stamp(t: dict, last_day: list) -> str:
    if not t["when"]:
        return "time unknown"
    day = t["when"].strftime("%Y-%m-%d")
    out = t["when"].strftime("%H:%M") if last_day and last_day[0] == day else t["when"].strftime("%Y-%m-%d %H:%M")
    last_day[:] = [day]
    return out


def cmd_list(ts, args) -> int:
    for t in in_range(ts, args):
        when = t["when"].strftime("%m-%d %H:%M") if t["when"] else "           "
        who = t["who"] + (f":{t['name'][:12]}" if t["name"] else "")
        print(f"{t['n']:4d}  {when}  {who:22s} {len(t['text']):6d}  {' '.join(t['text'].split())[:90]}")
    return 0


def cmd_transcript(ts, args) -> int:
    day: list = []
    blocks = []
    for t in in_range(ts, args):
        if t["who"] == "user":
            blocks.append(f"## the user, {stamp(t, day)}\n\n{t['text']}")
        elif t["who"] == "agent" and len(t["text"]) >= args.min_agent:
            quoted = "\n".join(("> " + l).rstrip() for l in t["text"].split("\n"))
            blocks.append(f"## Agent, {stamp(t, day)} (unratified)\n\n{quoted}")
        elif t["who"] == "peer":
            quoted = "\n".join(("> " + l).rstrip() for l in t["text"].split("\n"))
            blocks.append(f"## Other session ({t['name']}), {stamp(t, day)}\n\n{quoted}")
    pathlib.Path(args.out).write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
    print(f"{len(blocks)} turns -> {args.out}")
    return 0


def cmd_reports(ts, args) -> int:
    outdir = pathlib.Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    k = 0
    for t in in_range(ts, args):
        if t["who"] != "report" or len(t["text"]) < args.min:
            continue
        k += 1
        when = t["when"].strftime("%Y-%m-%d %H:%M") if t["when"] else "time unknown"
        p = outdir / f"report_{k:02d}_turn{t['n']}.md"
        p.write_text(f"<!-- subagent {t['name']}, {when}, turn {t['n']} -->\n\n{t['text']}\n", encoding="utf-8")
        print(f"{p}  {len(t['text'])}  {' '.join(t['text'].split())[:80]}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=("list", "transcript", "reports"))
    ap.add_argument("--file")
    ap.add_argument("--session")
    ap.add_argument("--from", dest="start", type=int)
    ap.add_argument("--to", type=int)
    ap.add_argument("--out")
    ap.add_argument("--outdir")
    ap.add_argument("--min-agent", type=int, default=400)
    ap.add_argument("--min", type=int, default=3000)
    args = ap.parse_args(argv)
    if args.command == "transcript" and not args.out:
        ap.error("transcript needs --out")
    if args.command == "reports" and not args.outdir:
        ap.error("reports needs --outdir")
    ts = turns(session_file(args))
    return {"list": cmd_list, "transcript": cmd_transcript, "reports": cmd_reports}[args.command](ts, args)


if __name__ == "__main__":
    sys.exit(main())
