#!/usr/bin/env bash
# Commit and push a remote agent turn on its own branch.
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
IDENTITY=(-c user.name='ravensnest-vps' -c user.email='vps-bot@ravensnest.local')

if [ -z "$REPO" ]; then
  echo "sync: RAVENSNEST_REPO is not set" >&2
  exit 1
fi

cd "$REPO" 2>/dev/null || {
  echo "sync: repository is unavailable: $REPO" >&2
  exit 1
}

if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  echo "sync: lock is busy; skipping"
  exit 0
fi
release_lock() {
  rmdir "$LOCK_DIR" 2>/dev/null || true
}
trap release_lock EXIT INT TERM

current_branch="$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo '?')"
if [ "$current_branch" != "$BRANCH" ]; then
  echo "sync: on '$current_branch', expected '$BRANCH'; refusing to commit" >&2
  exit 1
fi

if [ -n "$(git status --porcelain)" ]; then
  git add -A
  # A repo cloned into the worktree must not go in as an empty gitlink.
  python3 "$REPO/.claude/hooks/git_converge.py" drop-gitlinks --repo "$REPO"
  git diff --cached --quiet || git "${IDENTITY[@]}" commit -q -m "remote sync: $(date -u +%FT%TZ)" || {
    echo "sync: commit failed; changes remain in the checkout" >&2
    exit 1
  }
fi

if [ -z "$(git rev-list '@{upstream}..HEAD' 2>/dev/null)" ]; then
  exit 0
fi

git fetch -q origin 2>/dev/null || true

rebased=0
if git "${IDENTITY[@]}" rebase "$BASE" -q; then
  rebased=1
elif python3 "$REPO/.claude/hooks/git_converge.py" resolve --repo "$REPO"; then
  rebased=1
fi

if [ "$rebased" = 1 ]; then
  if git push -q --force-with-lease origin "$BRANCH"; then
    echo "sync: pushed $BRANCH after rebasing onto $BASE"
    exit 0
  fi
  echo "sync: push rejected; commits remain safe locally" >&2
  exit 1
fi

echo "sync: resolver could not settle the rebase; pushing the remote branch without rebasing" >&2
git rebase --abort 2>/dev/null || true
if git push -q --force-with-lease origin "$BRANCH"; then
  echo "sync: pushed $BRANCH; the next workstation session start folds it into main"
  exit 0
fi

echo "sync: could not push $BRANCH; commits remain safe locally" >&2
exit 1
