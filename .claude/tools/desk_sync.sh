#!/usr/bin/env zsh
# Periodic workstation-side git sync. Runs `git_converge.py desk-sync`, which is
# opt-in behind RAVENSNEST_DESK_SYNC=1 — export it here or in the launch agent
# that calls this script.
#
# The Claude Code Stop hook already syncs at the end of every agent turn. A timer
# on top of it covers what no agent turn ends: a session in a harness that does not
# fire repo-scoped hooks, an edit made in an external editor, and a dirty tree left
# sitting while a remote agent keeps pushing. Same script and same lock as the hook,
# so the two never race.
#
# Install as a launch agent (macOS) or a systemd timer (Linux); 10 minutes matches
# the remote host's own safety-net timer.
set -uo pipefail
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export RAVENSNEST_DESK_SYNC="${RAVENSNEST_DESK_SYNC:-1}"
REPO="${RAVENSNEST_REPO:-$HOME/ravensnest}"
cd "$REPO" 2>/dev/null || exit 0
exec python3 "$REPO/.claude/hooks/git_converge.py" desk-sync --repo "$REPO" < /dev/null
