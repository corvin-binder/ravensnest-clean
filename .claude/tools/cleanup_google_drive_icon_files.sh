#!/bin/zsh
# Clears what Google Drive leaves in the Mac working copy. Run every 5 minutes by the launch agent
# com.example.ravensnest.cleanup-google-drive-icons (~/Library/LaunchAgents/; log in /tmp).
#
# 1. `Icon\r` files anywhere in the repo: deleted.
# 2. Drive's copies inside `.git/` (`main (1)`, `index 2`, `.DS_Store`): moved out to a quarantine
#    folder, not deleted. Git forbids spaces in ref names, so any file under `.git/` whose name has a
#    space is a Drive copy, and a copy under refs/ makes every fetch fail with "bad object"
#    (and stops a desk sync until it is moved). Objects and packs never carry spaces.
#    Quarantine: ~/Library/Application Support/ravensnest/drive-quarantine/<timestamp>/<path in .git>.
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/../.." && pwd -P)"
icon_name=$'Icon\r'

find "$repo_root" -type f -name "$icon_name" -print -delete

git_dir="$repo_root/.git"
[[ -d "$git_dir" ]] || exit 0
quarantine="$HOME/Library/Application Support/ravensnest/drive-quarantine/$(date +%Y-%m-%dT%H%M%S)"
find "$git_dir" -path "$git_dir/objects" -prune -o -type f \( -name "* *" -o -name ".DS_Store" \) -print0 |
  while IFS= read -r -d '' file; do
    rel="${file#$git_dir/}"
    mkdir -p "$quarantine/$(dirname "$rel")"
    mv "$file" "$quarantine/$rel"
    print -r -- "$(date +%FT%T) moved .git/$rel to $quarantine/$rel"
  done
