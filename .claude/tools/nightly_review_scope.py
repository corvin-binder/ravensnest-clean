#!/usr/bin/env python3
"""What the night review has to look at: bot commits made below the deep tier, and Brutus's at any tier.

ravensnest-sync.sh tags every bot commit with `Run-Model:` / `Run-Tier:` trailers
(.claude/hooks/run_tier.py). In scope is every commit authored by the box since the
last review whose tier is not `deep`; an untagged box commit counts as in scope. Commits from the
steward's runs (`Run-Bot: brutus`) are in scope whatever their tier.
Desk commits are out of scope. Author dates are used because the box rebases, which
rewrites committer dates and hashes.

    nightly_review_scope.py            # commits, files, daily logs to read
    nightly_review_scope.py --diff     # plus the diffs (content files; mechanical ones named only)
    nightly_review_scope.py --mark     # record now as the last review
    nightly_review_scope.py --long-inputs   # the long messages the user sent since the last review,
                                       # desk and bots alike, for the second read (/nightly-review);
                                       # entries an earlier night did not reach come first
    nightly_review_scope.py --defer "<ref>"   # a long input not reached tonight: listed first until read
    nightly_review_scope.py --read "<ref>"    # it has been read: take it off again
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
STATE = REPO / "_log" / "nightly_review" / "state_nightly_review.json"
BOX_EMAIL = "vps-bot@ravensnest.local"
ALWAYS = {"brutus"}   # bots whose runs are reviewed at any tier
DEFAULT_WINDOW = dt.timedelta(hours=36)
DIFF_CAP = 250_000
# Deterministic bookkeeping: named in the scope, never diffed.
# daily_logs/chats/ holds chat-bot transcripts the user logged without ingesting: not for promotion.
MECHANICAL = ("content/tasks/.sync_state.json", "content/tasks/archive/", "_log/nightly_review/",
              "content/people/_data_view.md", "content/people/_index.md", "daily_logs/chats/",
              "content/tracking/ledger_outreach.md")
SEP = "\x1f"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True,
                          check=False).stdout


def load_state() -> dict:
    try:
        state = json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {}
    return state if isinstance(state, dict) else {}


def save_state(**changes) -> None:
    """Change the named keys and keep the rest: marking a run must not forget what it left unread."""
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps({**load_state(), **changes}, indent=2, ensure_ascii=False) + "\n")


def last_run() -> dt.datetime:
    try:
        return dt.datetime.fromisoformat(load_state()["last_run"])
    except (ValueError, KeyError, TypeError):
        return dt.datetime.now(dt.timezone.utc) - DEFAULT_WINDOW


def commits(since: dt.datetime) -> list[dict]:
    fmt = SEP.join(["%H", "%aI", "%ae", "%(trailers:key=Run-Tier,valueonly,separator=%x20)",
                    "%(trailers:key=Run-Model,valueonly,separator=%x20)",
                    "%(trailers:key=Run-Bot,valueonly,separator=%x20)", "%s"])
    floor = (since - dt.timedelta(days=2)).isoformat()
    rows = []
    for line in git("log", f"--since={floor}", "--no-merges", f"--format={fmt}").splitlines():
        parts = line.split(SEP)
        if len(parts) != 7:
            continue
        sha, when, email, tier, model, bot, subject = (p.strip() for p in parts)
        if email != BOX_EMAIL or (tier == "deep" and bot not in ALWAYS):
            continue
        if dt.datetime.fromisoformat(when) <= since:
            continue
        rows.append({"sha": sha, "when": when, "tier": tier or "untagged",
                     "model": model or "?", "subject": subject})
    return list(reversed(rows))


def files_of(sha: str) -> list[str]:
    return [f for f in git("show", "--name-only", "--format=", sha).splitlines() if f.strip()]


def mechanical(path: str) -> bool:
    return any(path == m or path.startswith(m) for m in MECHANICAL)


LONG_WORDS = 400   # words of the user's in one daily-log entry or desk prompt that make it a long input


def flat(text: str) -> str:
    """Text with quote markers and line breaks removed, for finding a snippet of a prompt in a log."""
    return " ".join(re.sub(r"(?m)^\s*>\s?", "", text).split())


def steward_messages(since: dt.datetime, days: list[dt.date]) -> list[tuple[str, int]]:
    """The user's long messages in Brutus's chat, which the daily log only points at. Nothing when the
    library keeps no steward (no `_steward/chat/`)."""
    folder = REPO / "_steward" / "chat"
    if not folder.is_dir():
        return []
    out = []
    for day in days:
        path = folder / f"{day}.md"
        if not path.exists():
            continue
        # Only the log's own turn headings split the file; a heading inside a message does not.
        # steward.py heads the user's turns "## <USER>, HH:MM" and Brutus's "## Brutus, HH:MM".
        turns = re.split(r"(?m)^(?=## [^\n,]+, \d\d:\d\d)", path.read_text(encoding="utf-8", errors="replace"))
        for turn in turns:
            head = re.match(r"## ([^\n,]+), (\d\d):(\d\d)", turn)
            if not head or head[1] == "Brutus":
                continue
            when = dt.datetime.combine(day, dt.time(int(head[2]), int(head[3]))).astimezone()
            words = len(turn.split("\n", 1)[-1].split())
            if when > since and words >= LONG_WORDS:
                out.append((f"_steward/chat/{day}.md  {turn.splitlines()[0]}", words))
    return out


def long_inputs(since: dt.datetime) -> None:
    """Long messages of the days since the last review. The daily log holds them verbatim; the desk
    work log (.claude/hooks/work_log.py, pastes cut to 1,000 characters) shows which long desk
    prompts never reached a daily log at all."""
    first = since.astimezone().date()
    days = [first + dt.timedelta(days=n) for n in range((dt.datetime.now().date() - first).days + 1)]
    logs = {day: (REPO / "daily_logs" / f"{day}.md") for day in days}
    texts = {day: path.read_text(encoding="utf-8", errors="replace") for day, path in logs.items() if path.exists()}
    print(f"Long inputs since {since.astimezone().isoformat(timespec='minutes')} "
          f"(daily-log entries with {LONG_WORDS}+ words quoted from them)")
    deferred = load_state().get("unread", [])
    if deferred:
        print("\nNot reached on an earlier night, read these first (then --read \"<ref>\"):")
        print("\n".join(f"- {ref}" for ref in deferred))
    found = 0
    for day, text in sorted(texts.items()):
        for entry in re.split(r"(?m)^(?=## )", text):
            if not entry.startswith("## "):
                continue
            words = sum(len(line.lstrip(" >").split()) for line in entry.splitlines() if line.lstrip().startswith(">"))
            if words < LONG_WORDS or f"daily_logs/{day}.md  {entry.splitlines()[0]}" in deferred:
                continue
            found += 1
            routing = re.search(r"(?m)^Routing:.*$", entry)
            print(f"\n- daily_logs/{day}.md  {entry.splitlines()[0]}")
            print(f"    {words} words. {routing.group(0) if routing else 'Routing: (no Routing line)'}")
    for ref, words in steward_messages(since, days):
        if ref not in deferred:
            found += 1
            print(f"\n- {ref}\n    {words} words, in Brutus's chat. Routing: the daily log's telegram-brutus entries")
    if not found:
        print("  none")

    haystack = flat("\n".join(texts.values())).lower()
    missing = []
    for day in days:
        for path in sorted((REPO / "_log" / "worklog" / str(day)).glob("*.jsonl")):
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                text = row.get("text") or ""
                if row.get("ev") != "prompt" or dt.datetime.fromisoformat(row["t"]) <= since:
                    continue
                pastes = re.findall(r"\[pasted(?:, (\d+) chars)?: (.*?)…?\] ", text + " ")
                size = len(text.split()) + sum(max(0, int(n or 0) - 1000) // 6 for n, _ in pastes)
                if size < LONG_WORDS:
                    continue
                # One stretch of the prompt, well inside it, that a verbatim log entry must contain.
                body = max([head for _, head in pastes] + [re.sub(r"\[pasted.*?\] ", " ", text)], key=len)
                snippet = " ".join(body.split())[40:110].lower()
                if snippet and snippet not in haystack:
                    missing.append(f"- {row['t']}  ~{size} words  {path.relative_to(REPO)}\n    \"{' '.join(body.split())[:160]}…\"")
    print("\nLong desk prompts with no verbatim copy in a daily log (the work log holds only the first "
          "1,000 characters of a paste; the full text is in the session transcript on the Mac):")
    print("\n".join(missing) if missing else "  none")


def main() -> int:
    now = dt.datetime.now(dt.timezone.utc)
    if "--long-inputs" in sys.argv:
        long_inputs(last_run())
        return 0
    for flag in ("--defer", "--read"):
        if flag in sys.argv:
            ref = " ".join(sys.argv[sys.argv.index(flag) + 1:]).strip().removeprefix("- ")
            unread = load_state().get("unread", [])
            if not ref or (flag == "--read" and ref not in unread):
                print(f"{flag} needs a reference as --long-inputs prints it; unread now: {unread or 'none'}")
                return 1
            unread = [u for u in unread if u != ref] + ([ref] if flag == "--defer" else [])
            save_state(unread=unread)
            print(f"unread: {unread or 'none'}")
            return 0
    if "--mark" in sys.argv:
        save_state(last_run=now.isoformat(timespec="seconds"))
        print(f"marked: {now.isoformat(timespec='seconds')}")
        return 0

    since = last_run()
    rows = commits(since)
    print(f"Nightly review scope — box commits below deep tier, and Brutus's at any tier, since {since.isoformat(timespec='seconds')}")
    if not rows:
        print("NOTHING IN SCOPE")
        return 0

    touched: dict[str, int] = {}
    days = set()
    for row in rows:
        row["files"] = files_of(row["sha"])
        days.add(row["when"][:10])
        for f in row["files"]:
            touched[f] = touched.get(f, 0) + 1
        print(f"\n{row['sha'][:9]}  {row['when']}  tier={row['tier']}  model={row['model']}")
        print(f"    {row['subject']}")
        for f in row["files"]:
            print(f"    {'· ' if mechanical(f) else '- '}{f}")

    print("\nRaw input to read first (what the user actually said):")
    for day in sorted(days):
        path = REPO / "daily_logs" / f"{day}.md"
        print(f"  daily_logs/{day}.md{'' if path.exists() else '  (missing)'}")
    content = sorted(f for f in touched if not mechanical(f))
    print(f"\n{len(rows)} commit(s), {len(content)} content file(s), "
          f"{len(touched) - len(content)} mechanical (marked ·, not diffed).")

    if "--diff" in sys.argv:
        budget = DIFF_CAP
        for row in rows:
            paths = [f for f in row["files"] if not mechanical(f)]
            if not paths:
                continue
            diff = git("show", "--format=commit %h %aI %s", "--unified=2", row["sha"], "--", *paths)
            if len(diff) > budget:
                print(f"\n[diff budget reached — read the rest with: git show {row['sha'][:9]}]")
                break
            budget -= len(diff)
            print("\n" + diff)
    return 0


if __name__ == "__main__":
    sys.exit(main())
