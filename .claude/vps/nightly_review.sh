#!/usr/bin/env bash
# 03:00 consolidation run on the droplet (ravensnest-nightly.timer).
#
#   1. wait until no Telegram run is in flight
#   2. pull: rebase the remote branch onto origin/main (conflicts -> headless resolver)
#   3. headless Claude, Opus at xhigh: /nightly-review in review mode
#   4. push the remote branch, then fast-forward origin/main to it
#
# After a clean run main == the remote branch and every bot commit below the deep tier
# has been reviewed. Runs from the repo clone, so a pull updates this script too.
# Subscription auth only: ANTHROPIC_API_KEY is stripped, same as the git resolver.
# Log: .git/ravensnest-nightly.log    Manual run: systemctl start ravensnest-nightly
set -uo pipefail

export HOME=/root
export PATH=/usr/local/bin:/usr/bin:/bin:/root/.local/bin
unset ANTHROPIC_API_KEY

REPO="${RAVENSNEST_REPO:-/root/projects/ravensnest}"
BRANCH="${RAVENSNEST_REMOTE_BRANCH:-remote-ravensnest}"
BRIDGE="${RAVENSNEST_BRIDGE:-/root/claude-code-telegram}"
MODEL="${NIGHTLY_MODEL:-opus}"
EFFORT="${NIGHTLY_EFFORT:-xhigh}"
LOG="$REPO/.git/ravensnest-nightly.log"
# The repo's pull and sync hooks are inert without these; the headless run inherits them.
export RAVENSNEST_REMOTE_SYNC=1 RAVENSNEST_REPO="$REPO" RAVENSNEST_REMOTE_BRANCH="$BRANCH"

cd "$REPO" || exit 1
say() { echo "$(date +%FT%T%z) $*" | tee -a "$LOG"; }

exec 8>/tmp/ravensnest-nightly.lock
flock -n 8 || { say "another nightly run holds the lock - exiting"; exit 0; }

# A bridge run edits the same working tree. Wait for quiet, up to an hour.
for _ in $(seq 60); do
  pgrep -f -- "--output-format stream-json" >/dev/null || break
  say "a Telegram run is in flight - waiting"
  sleep 60
done

say "start: model=$MODEL effort=$EFFORT"
"$REPO/.claude/hooks/vps-pull.sh" </dev/null >>"$LOG" 2>&1 || {
  say "pull failed (exit $?) - not reviewing a stale or conflicted tree"
  exit 1
}

PROMPT="/nightly-review review

Unattended 03:00 run. Nobody is present: do not ask questions in chat and do not wait
for input. Run the skill's review mode end to end, then stop."

RAVENSNEST_NIGHTLY=1 RAVENSNEST_RUN_MODEL="$MODEL" RAVENSNEST_RUN_EFFORT="$EFFORT" \
timeout 3000 claude -p "$PROMPT" \
  --model "$MODEL" --effort "$EFFORT" --max-turns 200 \
  --mcp-config "$BRIDGE/mcp-servers.json" \
  --allowedTools "Read,Edit,Write,Glob,Grep,Bash,Skill,ToolSearch,mcp__workspace-mcp" \
  </dev/null >>"$LOG" 2>&1
say "claude exit $?"

# The run's Stop hook has normally committed and pushed already; this is the net.
RAVENSNEST_RUN_MODEL="$MODEL" RAVENSNEST_RUN_EFFORT="$EFFORT" \
  "$REPO/.claude/hooks/vps-sync.sh" >>"$LOG" 2>&1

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
