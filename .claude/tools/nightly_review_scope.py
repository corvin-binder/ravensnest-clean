#!/usr/bin/env python3
"""What the 03:00 review has to look at: bot commits made below the deep tier.

ravensnest-sync.sh tags every bridge commit with `Run-Model:` / `Run-Tier:` trailers
(.claude/hooks/run_tier.py). In scope is every commit authored by the box since the
last review whose tier is not `deep`; an untagged box commit counts as in scope.
Desk commits are out of scope. Author dates are used because the box rebases, which
rewrites committer dates and hashes.

    nightly_review_scope.py            # commits, files, daily logs to read
    nightly_review_scope.py --diff     # plus the diffs (content files; mechanical ones named only)
    nightly_review_scope.py --mark     # record now as the last review
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
STATE = REPO / "_log" / "nightly_review" / "state_nightly_review.json"
BOX_EMAIL = "vps-bot@ravensnest.local"
DEFAULT_WINDOW = dt.timedelta(hours=36)
DIFF_CAP = 250_000
# Deterministic bookkeeping: named in the scope, never diffed.
# daily_logs/chats/ holds chat-bot transcripts the user logged without ingesting: not for promotion.
MECHANICAL = ("content/tasks/.sync_state.json", "content/tasks/archive/", "_log/nightly_review/",
              "content/people/_data_view.md", "content/people/_index.md", "daily_logs/chats/")
SEP = "\x1f"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True,
                          check=False).stdout


def last_run() -> dt.datetime:
    try:
        return dt.datetime.fromisoformat(json.loads(STATE.read_text())["last_run"])
    except (OSError, ValueError, KeyError):
        return dt.datetime.now(dt.timezone.utc) - DEFAULT_WINDOW


def commits(since: dt.datetime) -> list[dict]:
    fmt = SEP.join(["%H", "%aI", "%ae", "%(trailers:key=Run-Tier,valueonly,separator=%x20)",
                    "%(trailers:key=Run-Model,valueonly,separator=%x20)", "%s"])
    floor = (since - dt.timedelta(days=2)).isoformat()
    rows = []
    for line in git("log", f"--since={floor}", "--no-merges", f"--format={fmt}").splitlines():
        parts = line.split(SEP)
        if len(parts) != 6:
            continue
        sha, when, email, tier, model, subject = (p.strip() for p in parts)
        if email != BOX_EMAIL or tier == "deep":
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


def main() -> int:
    now = dt.datetime.now(dt.timezone.utc)
    if "--mark" in sys.argv:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps({"last_run": now.isoformat(timespec="seconds")}, indent=2) + "\n")
        print(f"marked: {now.isoformat(timespec='seconds')}")
        return 0

    since = last_run()
    rows = commits(since)
    print(f"Nightly review scope — box commits below deep tier since {since.isoformat(timespec='seconds')}")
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
