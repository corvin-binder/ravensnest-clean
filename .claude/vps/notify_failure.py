#!/usr/bin/env python3
"""Tell the user on Telegram that a scheduled run on the droplet failed. No model in the path.

    notify_failure.py "The night run" "review: exit 1: <last line>" ["outreach: ..."]
    notify_failure.py --unit ravensnest-sync.service      reasons from the unit's journal (OnFailure=)
    ... --key NAME --every HOURS                          at most one message per key in that time
    ... --dry-run                                         print the message, send and record nothing

The message goes out through the main bot (TELEGRAM_BOT_TOKEN and the first of ALLOWED_USERS in the
Argus's .env), without a sound between 21:00 and 08:00. Standard library only and nothing
imported from the repo's tools, so a broken tool cannot take the alarm down with it.
/droplet §When a scheduled run fails.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib import error, request

BRIDGE = Path(os.environ.get("RAVENSNEST_BRIDGE", "/root/claude-code-telegram"))
STAMPS = Path(os.environ.get("RAVENSNEST_ALERT_STAMPS", "/var/tmp/ravensnest-alerts"))
API = os.environ.get("RAVENSNEST_TELEGRAM_API", "https://api.telegram.org")
# What the reason means for them. First match wins; no match sends the reason alone.
ADVICE = (
    (r"OAuth|authenticat|/login", "The Claude login on the box has expired: ssh to the box, start `claude` and run /login. "
                                  "Until then the bots cannot answer either."),
    (r"hit your .*limit|usage limit|out of usage", "The usage window was empty. Nothing to repair; the next night picks up "
                                                   "what was missed."),
    (r"exit 124", "It ran into its time limit. What it had committed by then is kept."),
    (r"rebase|conflict|push rejected|could not push|pull failed", "The box and GitHub could not be brought together. The "
                                                                  "commits are safe on the box; a desk session has to settle it."),
)


def env_file(path):
    values = {}
    try:
        for line in path.read_text().splitlines():
            match = re.match(r"^\s*(?:export\s+)?([A-Z_][A-Z0-9_]*)\s*=\s*(.*?)\s*$", line)
            if match:
                values[match[1]] = match[2].strip("\"'")
    except OSError:
        pass
    return values


def journal_reason(unit):
    """The last lines the unit wrote itself, without systemd's own."""
    try:
        out = subprocess.run(["journalctl", "-u", unit, "-n", "40", "-o", "json", "--no-pager"],
                             capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        out = ""
    lines = []
    for raw in out.splitlines():
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        message = entry.get("MESSAGE")
        if isinstance(message, str) and message.strip() and entry.get("SYSLOG_IDENTIFIER") != "systemd":
            lines.append(message.strip())
    return lines[-2:] or ["no output of its own in the journal"]


def compose(title, reasons):
    text = [f"⚠️ {title} failed."] + [f"- {reason[:400]}" for reason in reasons]
    joined = "\n".join(reasons)
    advice = next((line for pattern, line in ADVICE if re.search(pattern, joined, re.I)), "")
    return "\n".join(text + (["", advice] if advice else []))


def recent(key, hours):
    try:
        return time.time() - (STAMPS / key).stat().st_mtime < hours * 3600
    except OSError:
        return False


def send(text, moment, pause=5):
    """Send through the main bot; returns the problem, or an empty string when it went out."""
    env = env_file(BRIDGE / ".env")
    token = env.get("TELEGRAM_BOT_TOKEN", "")
    chat = next(iter(re.findall(r"\d+", env.get("ALLOWED_USERS", ""))), "")
    if not token or not chat:
        return "no bot token or chat id in Argus's .env"
    quiet = moment.hour >= 21 or moment.hour < 8
    body = json.dumps({"chat_id": int(chat), "text": text, "disable_notification": quiet}).encode()
    problem = ""
    for attempt in range(3):
        if attempt:
            time.sleep(pause * attempt)
        # The token is in the URL: report the status or the error class, never the exception text.
        try:
            req = request.Request(f"{API}/bot{token}/sendMessage", data=body, headers={"Content-Type": "application/json"})
            with request.urlopen(req, timeout=30) as response:
                if json.load(response).get("ok"):
                    return ""
                problem = "Telegram refused the message"
        except error.HTTPError as exc:
            problem = f"Telegram answered HTTP {exc.code}"
        except (error.URLError, OSError, ValueError) as exc:
            problem = f"network: {type(exc).__name__}"
    return problem


def main(argv=None):
    parser = argparse.ArgumentParser(description="Send a failure message for a scheduled run")
    parser.add_argument("title", nargs="?")
    parser.add_argument("reasons", nargs="*")
    parser.add_argument("--unit")
    parser.add_argument("--key")
    parser.add_argument("--every", type=float, default=0)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if not args.title and not args.unit:
        parser.error("a title or --unit is needed")
    key = re.sub(r"[^\w.@-]", "_", args.key or args.unit or args.title)
    if args.every and recent(key, args.every):
        print(f"notify: {key} was reported less than {args.every:g} h ago, not sending")
        return 0
    title = args.title or f"The scheduled job {args.unit}"
    text = compose(title, args.reasons or (journal_reason(args.unit) if args.unit else ["no reason given"]))
    if args.dry_run:
        print(text)
        return 0
    problem = send(text, dt.datetime.now())
    if problem:
        print(f"notify: not sent ({problem})", file=sys.stderr)
        return 1
    STAMPS.mkdir(parents=True, exist_ok=True)
    (STAMPS / key).touch()
    print(f"notify: sent ({key})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
