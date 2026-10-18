#!/usr/bin/env bash
# Send the evening tracking checklist straight to Telegram (ravensnest-evening.timer).
#
# Why this exists as a timer and not as a step inside /evening: a prompt cannot
# guarantee that a model relays deterministic output. The /evening skill gained a
# "run this, paste it verbatim, unconditional" step on 2026-09-17 and dropped the
# paste on its very first real run the next night, because CLAUDE.md's Telegram
# voice rule tells every run to suppress status-checklist scaffolding. The user's
# own framing, 2026-09-17: "This can just be directly sent out as a message,
# hardcoded again. This doesn't need to be ingested by Claude."
#
# So: no Claude, no model, no decision. Read the schema, read the day's row,
# POST the result to the bot. The only judgement is the skip below.
#
#   Skips silently when the day's row has 0 open fields — the checklist exists to
#   show what is LEFT to report, so a complete row has nothing to say.
#
# Log: .git/ravensnest-evening.log     Manual run: systemctl start ravensnest-evening
#                                      Preview:    .claude/vps/evening_checklist_push.sh --dry-run
set -uo pipefail

export HOME=/root
export PATH=/usr/local/bin:/usr/bin:/bin:/root/.local/bin

REPO="${RAVENSNEST_REPO:-/root/projects/ravensnest}"
BRIDGE="${RAVENSNEST_BRIDGE:-/root/claude-code-telegram}"
# The repo's pull hook is inert without these.
export RAVENSNEST_REMOTE_SYNC=1 RAVENSNEST_REPO="$REPO"
export RAVENSNEST_REMOTE_BRANCH="${RAVENSNEST_REMOTE_BRANCH:-remote-ravensnest}"
LOG="$REPO/.git/ravensnest-evening.log"
DRY_RUN=0
[ "${1:-}" = "--dry-run" ] && DRY_RUN=1

cd "$REPO" || exit 1
say() { echo "$(date +%FT%T%z) $*" | tee -a "$LOG"; }

# The date is resolved here, in local time, not passed in — a timer that fires at
# 22:30 host-local time is always reporting on the day it fires.
DATE="$(date +%F)"

# Pull first. The bot only pulls when a prompt arrives and the nightly run at
# 03:00, so on a day with no Telegram traffic the clone still holds the morning's
# tree: once the push went out without a field added from the workstation that morning,
# and reported "no row yet" for a row that existed. A failed pull still
# sends, flagged, because a stale checklist beats none.
STALE=""
if ! "$REPO/.claude/hooks/vps-pull.sh" </dev/null >>"$LOG" 2>&1; then
  say "pull failed - sending from the local checkout, flagged as possibly stale"
  STALE=$'\n\n(Sync with GitHub failed: this may miss fields or values added since the last pull.)'
fi

CHECKLIST="$(python3 "$REPO/.claude/tools/evening_checklist.py" "$DATE" 2>&1)"
if [ $? -ne 0 ] || [ -z "$CHECKLIST" ]; then
  say "evening_checklist.py failed for $DATE - not sending"
  say "$CHECKLIST"
  exit 1
fi

# Skip a fully-answered day. The script's own last line carries the count, so the
# count is never re-derived here.
if printf '%s' "$CHECKLIST" | grep -q '^0 field(s) still open'; then
  say "$DATE: 0 fields open - nothing to ask, not sending"
  exit 0
fi

if [ "$DRY_RUN" = "1" ]; then
  printf '%s\n' "$CHECKLIST"
  say "$DATE: dry run, not sent"
  exit 0
fi

# Credentials stay in the bridge's environment file; nothing is hardcoded here and
# nothing is echoed to the log.
ENV_FILE="$BRIDGE/.env"
if [ ! -r "$ENV_FILE" ]; then
  say "no readable bridge environment at $ENV_FILE - not sending"
  exit 1
fi
set -a
# shellcheck disable=SC1090
. "$ENV_FILE"
set +a

CHAT_ID="${RAVENSNEST_EVENING_CHAT_ID:-${ALLOWED_USERS%%,*}}"
if [ -z "${TELEGRAM_BOT_TOKEN:-}" ] || [ -z "$CHAT_ID" ]; then
  say "missing bot token or chat id - not sending"
  exit 1
fi

# No parse_mode: the checklist contains characters Telegram's Markdown would choke
# on, and it needs no formatting.
HTTP="$(curl -sS -o /tmp/ravensnest-evening-resp.json -w '%{http_code}' \
  -X POST "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendMessage" \
  --data-urlencode "chat_id=${CHAT_ID}" \
  --data-urlencode "disable_notification=false" \
  --data-urlencode "text=${CHECKLIST}${STALE}" 2>>"$LOG")"

if [ "$HTTP" = "200" ]; then
  OPEN="$(printf '%s' "$CHECKLIST" | grep -o '^[0-9]* field(s) still open' | head -1)"
  say "$DATE: sent to Telegram (${OPEN:-no row yet, everything open})"
else
  say "$DATE: Telegram sendMessage returned HTTP $HTTP - see /tmp/ravensnest-evening-resp.json"
  exit 1
fi
