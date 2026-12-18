#!/usr/bin/env bash
# The night run on the droplet: 03:00 local time (ravensnest-nightly.timer), when nobody uses
# the bots. A step that meets an empty usage window, or desk handoffs that run out of time, is
# noted in .git/ravensnest-nightly-pending. The second run at 05:30 (ravensnest-nightly-retry.timer,
# NIGHTLY_RETRY=1) does only those steps and ends at once when there are none.
#
#   1. wait until no Telegram run is in flight
#   2. pull: rebase the remote branch onto origin/main (conflicts -> headless resolver)
#   3. headless Claude, Opus at xhigh: /nightly-review in review mode
#   4. headless Claude, Opus at xhigh: the desk handoffs (tasks the bots left "At the desk")
#   5. if the library keeps a steward (_steward/ exists): Brutus's own night run (steward.py night)
#   6. headless Claude, Opus at high: the outreach curation, which picks what the bots
#      raise today and schedules it (_prompts/protocol_outreach.md §Nightly curation)
#   7. push the remote branch, then fast-forward origin/main to it
#   8. if a step failed, one Telegram message that says which and why (notify_failure.py)
#
# After a clean run main == the remote branch and every bot commit below the deep tier
# has been reviewed. Runs from the repo clone, so a pull updates this script too.
# NIGHTLY_ONLY=outreach runs step 6 alone (a trial run by hand);
# NIGHTLY_ONLY=review runs step 3 alone. NIGHTLY_OUTREACH=0 leaves the outreach curation out.
# Subscription auth only: ANTHROPIC_API_KEY is stripped, same as the git resolver.
# Log: .git/ravensnest-nightly.log    Manual run: systemctl start ravensnest-nightly
set -uo pipefail

export HOME=/root
export PATH=/usr/local/bin:/usr/bin:/bin:/root/.local/bin
unset ANTHROPIC_API_KEY
# also set in the unit; here so a run started by hand behaves the same (/droplet §Model, effort, and subagents)
export CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1

REPO="${RAVENSNEST_REPO:-/root/projects/ravensnest}"
BRANCH="${RAVENSNEST_REMOTE_BRANCH:-remote-ravensnest}"
BRIDGE="${RAVENSNEST_BRIDGE:-/root/claude-code-telegram}"
MODEL="${NIGHTLY_MODEL:-opus}"
EFFORT="${NIGHTLY_EFFORT:-xhigh}"
HANDOFF_EFFORT="${HANDOFF_EFFORT:-xhigh}"
# Minutes for the desk handoffs: a whole piece of building work fits into one night. The
# second run has less, so it ends before the morning check-in.
OUTREACH_EFFORT="${OUTREACH_EFFORT:-high}"
OUTREACH="${NIGHTLY_OUTREACH:-1}"
ONLY="${NIGHTLY_ONLY:-}"
RETRY="${NIGHTLY_RETRY:-}"
LOG="$REPO/.git/ravensnest-nightly.log"
PENDING="$REPO/.git/ravensnest-nightly-pending"
HANDOFF_MINUTES="${HANDOFF_MINUTES:-$([ -n "$RETRY" ] && echo 50 || echo 150)}"
# The same tools a desk session uses on library work. Edits to .claude/hooks/ and the
# settings files stay denied (allow_bot_harness_edits.py), so no run loosens its own guards.
TOOLS="Read,Edit,Write,Glob,Grep,Bash,Skill,ToolSearch,WebFetch,WebSearch,Agent,mcp__workspace-mcp"
# The repo's pull and sync hooks are inert without these; the headless run inherits them.
export RAVENSNEST_REMOTE_SYNC=1 RAVENSNEST_REPO="$REPO" RAVENSNEST_REMOTE_BRANCH="$BRANCH"

cd "$REPO" || exit 1
say() { echo "$(date +%FT%T%z) $*" | tee -a "$LOG"; }

# Failures are collected and sent as one message when the script ends, however it ends.
FAILED=()
fail() { FAILED+=("$1"); }
# The last thing a step printed: for a claude that could not start, that is the reason.
last_line() { grep -v '^[[:space:]]*$' "$LOG" | tail -n 1 | cut -c1-300; }
limited() { printf '%s' "${1:-$(last_line)}" | grep -qiE "hit your .*limit"; }
# Does this run do the step? All of them in the first run, only the noted ones in the second.
wants() {
  [ -z "$ONLY" ] || [ "$ONLY" = "$1" ] || return 1
  [ -z "$RETRY" ] || printf '%s\n' "${TODO[@]}" | grep -qx "$1"
}
# postpone STEP EXIT [LAST LINE]: leave a step to the second run. Fails when this is the second
# run, or the reason is another.
postpone() {
  [ -z "$RETRY" ] || return 1
  limited "${3:-}" || { [ "$1" = handoffs ] && [ "$2" = 124 ]; } || return 1
  echo "$1" >>"$PENDING"
  say "$1: left to the 05:30 run: ${3:-$(last_line)}"
}
report_failures() {
  [ "${#FAILED[@]}" -gt 0 ] || return 0
  python3 "$REPO/.claude/vps/notify_failure.py" --key ravensnest-nightly.service \
    "The night run" "${FAILED[@]}" >>"$LOG" 2>&1 || say "failure message not sent"
}
TODO=()
trap report_failures EXIT
trap 'fail "stopped from outside before it was finished (the time limit of the unit, or the box went down)"; exit 143' TERM INT

exec 8>/tmp/ravensnest-nightly.lock
if [ -n "$RETRY" ]; then
  flock -w 1800 8 || { fail "second run: the first was still going at 06:00"; exit 1; }
  [ -s "$PENDING" ] || exit 0
  while IFS= read -r step; do TODO+=("$step"); done <"$PENDING"
  say "second run for: ${TODO[*]}"
else
  flock -n 8 || { say "another nightly run holds the lock - exiting"; exit 0; }
fi
rm -f "$PENDING"

# A bot run edits the same working tree. Wait for quiet, up to an hour.
for _ in $(seq 60); do
  pgrep -f -- "--output-format stream-json" >/dev/null || break
  say "a Telegram run is in flight - waiting"
  sleep 60
done

say "start: model=$MODEL effort=$EFFORT"
"$REPO/.claude/hooks/vps-pull.sh" </dev/null >>"$LOG" 2>&1 || {
  PULL_EXIT=$?
  fail "pull failed (exit $PULL_EXIT), so nothing ran tonight: $(last_line)"
  say "pull failed (exit $PULL_EXIT) - not reviewing a stale or conflicted tree"
  exit 1
}

PROMPT="/nightly-review review

Unattended night run. Nobody is present: do not ask questions in chat and do not wait
for input. Run the skill's review mode end to end. The run is finished only when the
log entry is written and the scope script has been run with --mark; until then do not
end a turn with text alone. In particular do not stop on a summary that announces the
next step without taking it, on an offer to continue, on a list of open decisions none
of which blocks the work, or because one part is done. Put a status note in the same
message as the next tool call and carry on."

if wants review; then
STATE="$REPO/_log/nightly_review/state_nightly_review.json"
last_run() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("last_run",""))' "$STATE" 2>/dev/null || true; }
MARK_BEFORE="$(last_run)"

RAVENSNEST_NIGHTLY=1 RAVENSNEST_RUN_MODEL="$MODEL" RAVENSNEST_RUN_EFFORT="$EFFORT" \
timeout 3000 claude -p "$PROMPT" \
  --model "$MODEL" --effort "$EFFORT" --max-turns 200 \
  --mcp-config "$BRIDGE/mcp-servers.json" \
  --allowedTools "$TOOLS" \
  </dev/null >>"$LOG" 2>&1
CLAUDE_EXIT=$?
REVIEW_LAST="$(last_line)"
say "claude exit $CLAUDE_EXIT"

# A run that ended without marking leaves no trace in the library otherwise: a skipped
# night would be visible only in this box's log. Write it down.
if [ "$(last_run)" = "$MARK_BEFORE" ] && ! postpone review "$CLAUDE_EXIT" "$REVIEW_LAST"; then
  say "run ended without marking - noting it in the monthly log"
  fail "review: ended without finishing (exit $CLAUDE_EXIT): $REVIEW_LAST"
  mkdir -p "$REPO/_log/nightly_review"
  printf '\n## %s %s\n\nThe run ended without marking (claude exit %s). Nothing was reviewed or the review stopped early; the next run picks up the same scope. Box log: `.git/ravensnest-nightly.log`.\n' \
    "$(date +%F)" "$(date +%H:%M)" "$CLAUDE_EXIT" >> "$REPO/_log/nightly_review/$(date +%Y-%m).md"
fi
fi  # review

# Desk handoffs: the tasks the bot chats left "At the desk". Its own run, so a long piece
# of work neither cuts the review short nor costs the day's messages. Before the outreach
# curation, so what it finished can be raised today.
if wants handoffs; then
  HANDOFF_PROMPT="/nightly-review handoffs

Unattended run after the nightly review. Nobody is present: do not ask questions in chat and
do not wait for input. Run the skill's handoffs mode end to end. The run is finished only
when its paragraph is in tonight's entry of the nightly log and everything is committed;
until then do not end a turn with text alone. Put a status note in the same message as the
next tool call and carry on.

Time: the run is cut off after $HANDOFF_MINUTES minutes. Start no new work in the last 25, and
commit each finished piece as you go. What is left then stays in the task's Next: line."
  say "desk handoffs: model=$MODEL effort=$HANDOFF_EFFORT minutes=$HANDOFF_MINUTES"
  RAVENSNEST_NIGHTLY=1 RAVENSNEST_RUN_MODEL="$MODEL" RAVENSNEST_RUN_EFFORT="$HANDOFF_EFFORT" \
  timeout "${HANDOFF_MINUTES}m" claude -p "$HANDOFF_PROMPT" \
    --model "$MODEL" --effort "$HANDOFF_EFFORT" --max-turns 600 \
    --mcp-config "$BRIDGE/mcp-servers.json" \
    --allowedTools "$TOOLS" \
    </dev/null >>"$LOG" 2>&1
  HANDOFF_EXIT=$?
  { [ "$HANDOFF_EXIT" = 0 ] && ! limited; } || postpone handoffs "$HANDOFF_EXIT" || fail "desk handoffs: exit $HANDOFF_EXIT: $(last_line)"
  say "desk handoffs: claude exit $HANDOFF_EXIT"
fi

# The steward's own night run, only if the library keeps a steward: Brutus under its own
# prompt (steward.py night, _steward/night_steward.md). After the review and the handoffs, so
# it can read what they did; before the curation, so what it wants raised can be picked.
if wants steward \
   && [ -f _steward/night_steward.md ] && [ -f .claude/tools/steward.py ]; then
  say "steward: Brutus's night run"
  RAVENSNEST_NIGHTLY=1 timeout 1500 python3 .claude/tools/steward.py night </dev/null >>"$LOG" 2>&1
  STEWARD_EXIT=$?
  { [ "$STEWARD_EXIT" = 0 ] && ! limited; } || postpone steward "$STEWARD_EXIT" || fail "steward: Brutus's night run ended with exit $STEWARD_EXIT: $(last_line)"
  say "steward: exit $STEWARD_EXIT"
fi

# Outreach curation: its own run, so a long or failed review does not cost the day's messages.
if wants outreach && [ "$OUTREACH" = "1" ] && [ -f _prompts/protocol_outreach.md ]; then
  OUTREACH_PROMPT="Outreach curation for $(date +%A) $(date +%F).

Unattended run after the nightly review. Nobody is present: do not ask questions in chat and
do not wait for input. Read _prompts/protocol_outreach.md and run its section 'Nightly
curation' end to end, steps 1 to 6. The run is finished only when every item you picked is
scheduled with outreach.py and the report line is written; until then do not end a turn
with text alone. Put a status note in the same message as the next tool call and carry on."
  say "outreach curation: model=$MODEL effort=$OUTREACH_EFFORT"
  RAVENSNEST_NIGHTLY=1 RAVENSNEST_RUN_MODEL="$MODEL" RAVENSNEST_RUN_EFFORT="$OUTREACH_EFFORT" \
  timeout 1500 claude -p "$OUTREACH_PROMPT" \
    --model "$MODEL" --effort "$OUTREACH_EFFORT" --max-turns 120 \
    --mcp-config "$BRIDGE/mcp-servers.json" \
    --allowedTools "$TOOLS" \
    </dev/null >>"$LOG" 2>&1
  OUTREACH_EXIT=$?
  { [ "$OUTREACH_EXIT" = 0 ] && ! limited; } || postpone outreach "$OUTREACH_EXIT" || fail "outreach curation: exit $OUTREACH_EXIT, so the bots may raise nothing today: $(last_line)"
  say "outreach curation: claude exit $OUTREACH_EXIT; $(python3 "$REPO/.claude/tools/outreach.py" status 2>/dev/null | tr '\n' ';' | cut -c1-400)"
fi

# The run's Stop hook has normally committed and pushed already; this is the net.
RAVENSNEST_RUN_MODEL="$MODEL" RAVENSNEST_RUN_EFFORT="$EFFORT" \
  "$REPO/.claude/hooks/vps-sync.sh" >>"$LOG" 2>&1 || fail "sync with GitHub: $(last_line)"

# Converge: main takes the remote branch, fast-forward only. If the workstation pushed main
# in the meantime the ancestor test fails and the next pull or workstation session settles it.
git fetch -q origin main "$BRANCH" 2>>"$LOG"
if [ -n "$(git status --porcelain)" ]; then
  say "working tree not clean after sync - leaving main alone"
elif [ "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" ]; then
  say "main already equals $BRANCH"
elif git merge-base --is-ancestor origin/main HEAD; then
  if git push -q origin "HEAD:main" 2>>"$LOG"; then
    say "main fast-forwarded to $BRANCH ($(git rev-parse --short HEAD))"
  else
    say "push to main rejected - the workstation's session start will converge"
  fi
else
  say "origin/main is not an ancestor of $BRANCH - the workstation's session start will converge"
fi
say "done"
