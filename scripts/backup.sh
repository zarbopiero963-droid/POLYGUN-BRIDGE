#!/bin/sh
set -eu
umask 077
dir=/var/backups/polygun-bridge
install -d -m 700 "$dir"
stamp=$(mktemp -d "$dir/.partial.XXXXXXXX")
cli=/opt/polygun-bridge/current/bin/polygun-bridge
key=/etc/polygun-bridge/archive.key
"$cli" backup /var/lib/polygun-bridge/bridge.sqlite "$stamp/db.sealed" --key "$key"
"$cli" seal-config /etc/polygun-bridge/bridge.env "$stamp/env.sealed" --key "$key"
mv "$stamp" "$dir/snapshot-$(date -u +%Y%m%dT%H%M%SZ)-${stamp##*.}"
days=${RETENTION_DAYS:-30}
case "$days" in ''|*[!0-9]*|0) exit 2;; esac
find "$dir" -mindepth 1 -maxdepth 1 -type d -name 'snapshot-*' -mtime "+$days" -exec rm -r -- {} +
date -u +%FT%TZ > /opt/polygun-bridge/backup.status
chmod 644 /opt/polygun-bridge/backup.status
