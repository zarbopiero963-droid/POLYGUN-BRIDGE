#!/bin/sh
# Offline baseline: prepare a protected snapshot before a reviewed update.
set -eu
umask 077
[ "$#" = 2 ] || { echo "usage: update.sh DATA_DIR BACKUP_DIR" >&2; exit 1; }
[ -f "$1/bridge.sqlite" ] || exit 2
mkdir -p "$2"
target=$(mktemp -d "$2/snapshot.XXXXXXXX")
cli=/opt/polygun-bridge/current/bin/polygun-bridge
"$cli" backup "$1/bridge.sqlite" "$target/db.sealed" --key /etc/polygun-bridge/archive.key
printf 'Encrypted backup %s/db.sealed\n' "$target"
