#!/bin/sh
# Announce a locally reviewed candidate. Never fetch or execute remote code.
set -eu
[ "$(id -u)" = 0 ]
cd "$(dirname "$0")/.."
[ "$(git rev-parse HEAD)" = "$1" ]
[ -z "$(git status --porcelain)" ]
dir=/opt/polygun-bridge
temp=$(mktemp "$dir/.candidate.XXXXXXXX")
printf '%s\n' "$1" >"$temp"
chmod 644 "$temp"
mv "$temp" "$dir/candidate.sha"
