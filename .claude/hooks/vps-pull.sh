#!/usr/bin/env bash
# Refresh a remote-owned branch from the main branch before an agent answers.
# This script is inert unless RAVENSNEST_REMOTE_SYNC=1.
set -uo pipefail

# The conflict resolver's own agent run must not re-enter this hook.
if [ "${RAVENSNEST_REMOTE_SYNC:-0}" != "1" ] || [ -n "${RAVENSNEST_GIT_RESOLVER:-}" ]; then
  exit 0
fi

REPO="${RAVENSNEST_REPO:-${CLAUDE_PROJECT_DIR:-}}"
BRANCH="${RAVENSNEST_REMOTE_BRANCH:-remote-ravensnest}"
BASE="${RAVENSNEST_BASE:-origin/main}"
LOCK="${RAVENSNEST_SYNC_LOCK:-/tmp/ravensnest-remote-sync.lock}"
LOCK_DIR="${LOCK}.d"

if [ -z "$REPO" ]; then
  echo "pull: RAVENSNEST_REPO is not set" >&2
  exit 2
fi

cd "$REPO" 2>/dev/null || {
  echo "pull: repository is unavailable: $REPO" >&2
  exit 2
}

if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  echo "pull: sync lock is busy; refusing to answer from a possibly stale checkout" >&2
  exit 2
fi
release_lock() {
  rmdir "$LOCK_DIR" 2>/dev/null || true
}
trap release_lock EXIT INT TERM

current_branch="$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo '?')"
if [ "$current_branch" != "$BRANCH" ]; then
  echo "pull: on '$current_branch', expected '$BRANCH'; refusing to sync" >&2
  exit 2
fi

resolve() {
  python3 "$REPO/.claude/hooks/git_converge.py" resolve --repo "$REPO"
}

if [ -d .git/rebase-merge ] || [ -d .git/rebase-apply ]; then
  # Left over from an interrupted resolver run: finish it, else drop it.
  resolve || git rebase --abort 2>/dev/null || true
fi

if ! git fetch -q origin; then
  echo "pull: could not fetch origin; refusing to answer from stale state" >&2
  exit 2
fi

old_head="$(git rev-parse --short HEAD 2>/dev/null || echo '?')"
if git -c user.name='ravensnest-vps' -c user.email='vps-bot@ravensnest.local' \
    rebase --autostash "$BASE" -q; then
  new_head="$(git rev-parse --short HEAD 2>/dev/null || echo '?')"
  if [ "$old_head" != "$new_head" ]; then
    echo "pull: rebased $BRANCH onto $BASE ($old_head -> $new_head)"
  fi
  exit 0
fi

echo "pull: rebase onto $BASE conflicted; handing it to the headless conflict resolver"
if resolve; then
  exit 0
fi
echo "pull: resolver could not settle the rebase; aborting and blocking this turn" >&2
git rebase --abort 2>/dev/null || true
exit 2
