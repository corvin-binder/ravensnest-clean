#!/usr/bin/env bash
# Build or repair the ravensnest droplet on Ubuntu 24.04: the Telegram bots (Argus, and optionally
# Cronos and Brutus; all one program: .claude/tools/telegram_daily.py), the git sync hooks, the
# 03:00 review, the day-close checklist, the firewall.
#
# Idempotent. Run it once to build the box, again after filling in the config files, and again
# after editing a unit file.
#
# Before the first run, as root on the droplet (the droplet section of SETUP.md walks through every step):
#   ssh-keygen -t ed25519 -f /root/.ssh/github_deploy_key -N ""   # add the .pub to the repo
#                                                                 # as a deploy key, write access
#   printf 'Host github.com\n  IdentityFile /root/.ssh/github_deploy_key\n  IdentitiesOnly yes\n' >> /root/.ssh/config
#   git clone git@github.com:<owner>/ravensnest.git /root/projects/ravensnest
#   bash /root/projects/ravensnest/.claude/vps/install_droplet.sh
#
# Left to you, because it is interactive or secret (the script ends by listing what is open):
#   - fill in /root/claude-code-telegram/.env (Argus; daily.env for Cronos and chat.env for Brutus,
#     both optional: a bot whose token is empty stays off), then re-run
#   - `claude`, then /login: subscription auth. Never set ANTHROPIC_API_KEY on this box.
#   - copy the Google credential over from the workstation (SETUP.md, Google OAuth)
#
# Optional environment:
#   RAVENSNEST_TZ=Area/City       set the host time zone ("today" in logs and tracking rows)
#   RAVENSNEST_REMOTE_BRANCH=<n>  the box's own branch (default remote-ravensnest). The units
#                                 and the workstation's git_converge.py name it too: change
#                                 all of them together, or keep the default.
set -euo pipefail

REPO=/root/projects/ravensnest
BRIDGE=/root/claude-code-telegram
BRANCH="${RAVENSNEST_REMOTE_BRANCH:-remote-ravensnest}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STAMP="$(date +%Y%m%d-%H%M%S)"
TODO=()

say()  { printf '\n== %s\n' "$*"; }
note() { printf '   %s\n' "$*"; }
die()  { printf 'install_droplet: %s\n' "$*" >&2; exit 1; }
todo() { TODO+=("$*"); }

# A KEY=value line from an env file, without sourcing it (sourcing would execute it).
val() { [ -r "$2" ] && sed -n "s/^$1=//p" "$2" | tail -1 | sed "s/^[\"']//; s/[\"']\$//" || true; }

# Copy src to dst only when it differs, keeping the old copy as dst.bak-<stamp>.
place() {
  local src="$1" dst="$2" mode="$3"
  if [ -e "$dst" ] && cmp -s "$src" "$dst"; then return 1; fi
  [ -e "$dst" ] && cp -p "$dst" "$dst.bak-$STAMP"
  install -m "$mode" "$src" "$dst"
  note "installed $dst"
}

[ "$(id -u)" = 0 ] || die "run as root"
[ "$(cd "$HERE/../.." && pwd)" = "$REPO" ] \
  || die "the repo must be cloned at $REPO (the unit files hard-code that path)"
grep -qi ubuntu /etc/os-release 2>/dev/null || note "warning: written for Ubuntu 24.04"

say "Host basics"
if [ -n "${RAVENSNEST_TZ:-}" ]; then
  timedatectl set-timezone "$RAVENSNEST_TZ"
fi
note "time zone: $(timedatectl show -p Timezone --value 2>/dev/null || cat /etc/timezone)"
if [ -z "$(swapon --show 2>/dev/null)" ] && [ "$(awk '/MemTotal/{print $2}' /proc/meminfo)" -lt 4000000 ]; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap -q /swapfile && swapon /swapfile
  grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
  note "added 2 GB swap (/swapfile)"
fi

say "Packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q >/dev/null
apt-get install -y -q git curl ca-certificates patch python3 python3-requests pipx ufw \
  unattended-upgrades >/dev/null
if ! command -v node >/dev/null || [ "$(node -p 'process.versions.node.split(".")[0]')" -lt 20 ]; then
  curl -fsSL https://deb.nodesource.com/setup_22.x | bash - >/dev/null
  apt-get install -y -q nodejs >/dev/null
fi
note "node $(node --version)"
command -v claude >/dev/null || npm install -g --silent @anthropic-ai/claude-code
note "claude $(claude --version 2>/dev/null | head -1) at $(command -v claude)"
[ -x /root/.local/bin/uvx ] || pipx install uv >/dev/null
note "uvx at /root/.local/bin/uvx (workspace-mcp runs through it)"

# Older builds ran the main chat on the claude-code-telegram package; Argus runs on the same
# program as the other bots. Remove the old service and package where they remain.
if [ -e /etc/systemd/system/claude-telegram.service ]; then
  systemctl disable -q --now claude-telegram 2>/dev/null || true
  rm -f /etc/systemd/system/claude-telegram.service
  systemctl daemon-reload
  note "removed the old claude-telegram unit (Argus runs as ravensnest-argus)"
fi
if pipx list --short 2>/dev/null | grep -q '^claude-code-telegram '; then
  pipx uninstall claude-code-telegram >/dev/null
  note "uninstalled the old claude-code-telegram package"
fi

say "Config in $BRIDGE"
mkdir -p "$BRIDGE/data"
chmod 700 "$BRIDGE"
[ -e "$BRIDGE/.env" ] || { install -m 600 "$HERE/bridge.env.example" "$BRIDGE/.env"; note "created .env from the template"; }
[ -e "$BRIDGE/chat.env" ] || { install -m 600 "$HERE/chat.env.example" "$BRIDGE/chat.env"; note "created chat.env from the template"; }
[ -e "$BRIDGE/daily.env" ] || { install -m 600 "$HERE/daily.env.example" "$BRIDGE/daily.env"; note "created daily.env from the template"; }
# The repo's own pull and sync hooks do the syncing; the units switch them on with
# RAVENSNEST_REMOTE_SYNC=1. They must be executable for the Claude hooks and the timer.
chmod 755 "$REPO/.claude/hooks/vps-pull.sh" "$REPO/.claude/hooks/vps-sync.sh" "$HERE"/*.sh

TOKEN="$(val TELEGRAM_BOT_TOKEN "$BRIDGE/.env")"
USERS="$(val ALLOWED_USERS "$BRIDGE/.env")"
AAI="$(val ASSEMBLYAI_API_KEY "$BRIDGE/.env")"
GID="$(val GOOGLE_OAUTH_CLIENT_ID "$BRIDGE/.env")"
GSECRET="$(val GOOGLE_OAUTH_CLIENT_SECRET "$BRIDGE/.env")"
GMAIL="$(val USER_GOOGLE_EMAIL "$BRIDGE/.env")"
CHAT_TOKEN="$(val CHAT_TELEGRAM_BOT_TOKEN "$BRIDGE/chat.env")"
DAILY_TOKEN="$(val DAILY_TELEGRAM_BOT_TOKEN "$BRIDGE/daily.env")"
[ -n "$TOKEN" ] && [ -n "$USERS" ] || todo "fill TELEGRAM_BOT_TOKEN, TELEGRAM_BOT_USERNAME and ALLOWED_USERS in $BRIDGE/.env, then re-run this script"
[ -n "$AAI" ] || todo "fill ASSEMBLYAI_API_KEY in $BRIDGE/.env for voice notes (then: systemctl restart ravensnest-argus ravensnest-daily ravensnest-chat)"

# mcp-servers.json: written once from the .env values, then left alone so hand edits survive.
# Delete it and re-run to regenerate. Without Google values it is an empty server list, which
# keeps `--mcp-config` valid for the nightly run.
if [ ! -e "$BRIDGE/mcp-servers.json" ] || { [ -n "$GID" ] && ! grep -q workspace-mcp "$BRIDGE/mcp-servers.json"; }; then
  GID="$GID" GSECRET="$GSECRET" GMAIL="$GMAIL" python3 - "$BRIDGE/mcp-servers.json" <<'PY'
import json, os, sys
servers = {}
if os.environ["GID"] and os.environ["GSECRET"] and os.environ["GMAIL"]:
    servers["workspace-mcp"] = {
        "type": "stdio",
        "command": "/root/.local/bin/uvx",
        "args": ["workspace-mcp", "--permissions", "tasks:full", "calendar:full", "gmail:readonly"],
        "env": {"HOME": "/root", "GOOGLE_OAUTH_CLIENT_ID": os.environ["GID"],
                "GOOGLE_OAUTH_CLIENT_SECRET": os.environ["GSECRET"],
                "USER_GOOGLE_EMAIL": os.environ["GMAIL"]},
    }
fd = os.open(sys.argv[1], os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as f:
    json.dump({"mcpServers": servers}, f, indent=2)
    f.write("\n")
PY
  note "wrote mcp-servers.json ($(grep -q workspace-mcp "$BRIDGE/mcp-servers.json" && echo 'workspace-mcp' || echo 'no servers yet'))"
  BRIDGE_CHANGED=1
fi
if [ -n "$GMAIL" ]; then
  [ -s "/root/.google_workspace_mcp/credentials/$GMAIL.json" ] \
    || todo "copy ~/.google_workspace_mcp/credentials/$GMAIL.json from the workstation to the same path here (SETUP.md, Google OAuth), then: python3 $REPO/.claude/tools/google_workspace.py doctor"
elif ! grep -q workspace-mcp "$BRIDGE/mcp-servers.json" 2>/dev/null; then
  todo "optional: fill GOOGLE_OAUTH_CLIENT_ID, GOOGLE_OAUTH_CLIENT_SECRET and USER_GOOGLE_EMAIL in $BRIDGE/.env for Tasks and Calendar, then re-run"
fi

say "Repo clone ($BRANCH)"
cd "$REPO"
git config user.name ravensnest-vps
git config user.email vps-bot@ravensnest.local
current="$(git rev-parse --abbrev-ref HEAD)"
if [ "$current" != "$BRANCH" ]; then
  if [ -n "$(git status --porcelain)" ]; then
    todo "the clone is on '$current' with uncommitted changes: commit or stash, then re-run to switch to $BRANCH"
  else
    git fetch -q origin
    if git rev-parse -q --verify "origin/$BRANCH" >/dev/null; then
      git switch -q "$BRANCH" 2>/dev/null || git switch -q -c "$BRANCH" --track "origin/$BRANCH"
    else
      git switch -q -c "$BRANCH" origin/main
      git push -q -u origin "$BRANCH"
    fi
    note "switched to $BRANCH"
  fi
fi
place "$HERE/prepare-commit-msg" "$REPO/.git/hooks/prepare-commit-msg" 755 || true

say "systemd units"
units_changed=0
for unit in "$HERE"/*.service "$HERE"/*.timer; do
  place "$unit" "/etc/systemd/system/$(basename "$unit")" 644 && units_changed=1 || true
done
systemctl daemon-reload
if [ -n "$TOKEN" ] && [ -n "$USERS" ]; then
  systemctl enable -q --now ravensnest-sync.timer ravensnest-nightly.timer ravensnest-nightly-retry.timer
  if systemctl is-active -q ravensnest-argus && [ "${BRIDGE_CHANGED:-0}$units_changed" != 00 ]; then
    systemctl restart ravensnest-argus; note "restarted ravensnest-argus"
  else
    systemctl enable -q --now ravensnest-argus
  fi
  if [ -n "$CHAT_TOKEN" ]; then
    if systemctl is-active -q ravensnest-chat && [ "$units_changed" = 1 ]; then
      systemctl restart ravensnest-chat; note "restarted ravensnest-chat"
    else
      systemctl enable -q --now ravensnest-chat
    fi
  else
    note "Brutus left off (no CHAT_TELEGRAM_BOT_TOKEN in chat.env; optional)"
  fi
  # The daily bot's evening check-in replaces the deterministic day-close checklist timer.
  if [ -n "$DAILY_TOKEN" ]; then
    systemctl disable -q --now ravensnest-evening.timer 2>/dev/null || true
    if systemctl is-active -q ravensnest-daily && [ "$units_changed" = 1 ]; then
      systemctl restart ravensnest-daily; note "restarted ravensnest-daily"
    else
      systemctl enable -q --now ravensnest-daily
    fi
  else
    systemctl enable -q --now ravensnest-evening.timer
    note "daily bot left off (no DAILY_TELEGRAM_BOT_TOKEN in daily.env); day-close checklist timer on instead"
  fi
  note "argus: $(systemctl is-active ravensnest-argus); cronos: $(systemctl is-active ravensnest-daily 2>/dev/null); brutus: $(systemctl is-active ravensnest-chat 2>/dev/null); timers: sync, nightly 03:00 and 05:30"
else
  note "services left off until the bot token and allowlist are filled in"
fi

say "Firewall and updates"
ufw allow OpenSSH >/dev/null      # always before enabling, or the session that runs this is cut
ufw status | grep -q 'Status: active' || ufw --force enable >/dev/null
note "ufw: $(ufw status | head -1 | cut -d' ' -f2), inbound SSH only (the bot polls outbound)"
printf 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n' \
  > /etc/apt/apt.conf.d/20auto-upgrades

say "Checks"
if claude auth status 2>/dev/null | grep -q '"loggedIn": *true'; then
  note "claude: logged in"
else
  todo "log Claude in with the subscription: run \`claude\`, then /login (never set ANTHROPIC_API_KEY here)"
fi
# GitHub refuses a shell, so ssh -T exits 1 even when the key works: judge by its greeting.
GH_GREETING="$(ssh -o BatchMode=yes -T git@github.com 2>&1 || true)"
grep -q "successfully authenticated" <<<"$GH_GREETING" \
  && note "GitHub deploy key: ok" || todo "the GitHub deploy key does not authenticate: check /root/.ssh/config and the key's write access"

if [ ${#TODO[@]} -eq 0 ]; then
  say "Done. Message the bot to test it; /droplet is the runbook from here."
else
  say "Still to do:"
  for item in "${TODO[@]}"; do printf '   - %s\n' "$item"; done
fi
