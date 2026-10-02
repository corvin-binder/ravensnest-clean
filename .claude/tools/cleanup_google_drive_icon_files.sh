#!/bin/zsh
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/../.." && pwd -P)"
icon_name=$'Icon\r'

find "$repo_root" -type f -name "$icon_name" -print -delete
