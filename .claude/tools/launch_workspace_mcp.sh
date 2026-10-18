#!/bin/sh
# Launch the workspace-mcp server (Google Tasks + Calendar, Gmail read-only) for a harness that cannot expand
# variables in its MCP config. Codex loads MCP servers only from ~/.codex/config.toml and takes
# literal env values, so registering the server there directly would mean pasting the OAuth
# secrets into a file outside this repo. Register this wrapper instead:
#
#   codex mcp add workspace-mcp -- sh "$PWD/.claude/tools/launch_workspace_mcp.sh"
#
# Credentials, in order: the environment, then the repo's dotenv file (tolerant of `KEY = value`),
# then the client id and secret already inside workspace-mcp's cached credential — which is the
# usual case, and needs no second copy of the secrets anywhere.
#
# Claude Code needs none of this; it expands ${VAR} in .mcp.json itself.
set -eu

REPO=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
DOTENV="$REPO/.env"

for KEY in USER_GOOGLE_EMAIL GOOGLE_OAUTH_CLIENT_ID GOOGLE_OAUTH_CLIENT_SECRET; do
  eval "CUR=\${$KEY:-}"
  [ -n "$CUR" ] && continue
  [ -f "$DOTENV" ] || continue
  VAL=$(sed -n "s/^[[:space:]]*$KEY[[:space:]]*=[[:space:]]*//p" "$DOTENV" | head -1 | sed 's/^"\(.*\)"$/\1/; s/^'"'"'\(.*\)'"'"'$/\1/')
  [ -n "$VAL" ] && export "$KEY=$VAL"
done

if [ -z "${USER_GOOGLE_EMAIL:-}" ]; then
  echo "USER_GOOGLE_EMAIL is not set (environment or .env); workspace-mcp needs the Google account." >&2
  exit 1
fi

CRED="${WORKSPACE_MCP_CREDENTIALS_DIR:-$HOME/.google_workspace_mcp/credentials}/$USER_GOOGLE_EMAIL.json"
if [ -z "${GOOGLE_OAUTH_CLIENT_ID:-}" ] && [ -f "$CRED" ]; then
  GOOGLE_OAUTH_CLIENT_ID=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["client_id"])' "$CRED")
  GOOGLE_OAUTH_CLIENT_SECRET=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["client_secret"])' "$CRED")
  export GOOGLE_OAUTH_CLIENT_ID GOOGLE_OAUTH_CLIENT_SECRET
fi

UVX=$(command -v uvx || echo uvx)
exec "$UVX" workspace-mcp --permissions tasks:full calendar:full gmail:readonly "$@"
