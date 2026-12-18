#!/usr/bin/env python3
"""Tell a Telegram run which tier it is, and tag its commits with it.

The bots (telegram_daily.py) export RAVENSNEST_RUN_MODEL / RAVENSNEST_RUN_EFFORT into the
Claude process they spawn (see /droplet, "Run tiers"). Desk sessions carry neither,
so every mode below is silent there.

    run_tier.py            UserPromptSubmit hook: print the tier's working rules
    run_tier.py trailers   commit trailers for ravensnest-sync.sh
    run_tier.py tier       just the tier name

Tiers:
    fast      sonnet, haiku            facts and mechanics only; reviewed at 03:00
    standard  opus <= high, fable < high   full work; reviewed at 03:00
    deep      opus xhigh/max, fable high+  full work; not reviewed, except the steward's runs
                                           (`Run-Bot: brutus`), which are reviewed at any tier
"""

from __future__ import annotations

import os
import sys

DEEP_EFFORT = {"opus": {"xhigh", "max"}, "fable": {"high", "xhigh", "max"}}

SPEED_RULES = """\
Telegram run ({label}, tier: {tier}). The user is waiting on their phone; latency is turns.
- Put independent tool calls in ONE turn: several Reads, several manage_task or
  manage_event calls, an Edit plus an MCP push. Never one call per turn when they
  don't depend on each other.
- Several changes to one file = one Edit pass or one short script, not ten Edits.
- For /morning and /evening, start with `python3 .claude/tools/briefing_context.py`
  instead of reading the orientation files one by one.
- Work this run cannot finish well (a long library sweep, reading that needs more
  than one turn, anything you would hand "to the desk"): make it a task whose `Next:`
  starts with "At the desk:" and says exactly what done looks like. The 03:00 run's
  desk pass does those overnight (/nightly-review §Desk handoffs); tell the user that,
  not that the user has to remember it."""

FAST_RULES = """\
Fast-tier rule: you handle facts and mechanics; interpretation is not yours to write.
- Do: answer, log the raw text to daily_logs/ via /conversation-log, tasks + Google
  Tasks, calendar, tracking rows, plain facts (history, people, observations, medical).
- Do NOT write to psychology.md, blind_spots.md (instance-log lines are fine),
  values_and_goals.md, content/conditions/, content/synthesis/ or content/wisdom/,
  and do not run /incorporate. If the message carries something that belongs there
  (a pattern, a character insight, a lesson), make sure the raw text is in the daily
  log and add one line under a `### For nightly review` heading in that day's log
  saying what deserves a deeper pass. The 03:00 run picks it up.
- If the user explicitly wants deep work now, tell them to resend with
  "opus extra high effort" or "fable high effort" in front."""


def tier_of(model: str, effort: str) -> str:
    model, effort = model.lower(), effort.lower()
    for family, efforts in DEEP_EFFORT.items():
        if family in model:
            return "deep" if effort in efforts else "standard"
    return "fast"


def main() -> int:
    model = os.environ.get("RAVENSNEST_RUN_MODEL", "").strip()
    effort = os.environ.get("RAVENSNEST_RUN_EFFORT", "").strip()
    if not model:
        return 0
    tier = tier_of(model, effort)
    label = f"{model}/{effort}" if effort else model
    mode = sys.argv[1] if len(sys.argv) > 1 else "hook"
    if mode == "tier":
        print(tier)
    elif mode == "trailers":
        bot = os.environ.get("RAVENSNEST_BOT", "").strip()
        print(f"Run-Model: {label}\nRun-Tier: {tier}" + (f"\nRun-Bot: {bot}" if bot else ""))
    elif os.environ.get("RAVENSNEST_NIGHTLY") or os.environ.get("RAVENSNEST_GIT_RESOLVER"):
        pass  # unattended runs: nobody is waiting, and their prompt carries its own rules
    else:
        print(SPEED_RULES.format(label=label, tier=tier))
        if tier == "fast":
            print()
            print(FAST_RULES)
    return 0


if __name__ == "__main__":
    sys.exit(main())
