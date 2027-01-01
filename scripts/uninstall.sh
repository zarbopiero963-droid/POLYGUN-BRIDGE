#!/bin/sh
# Retire only this installation. Keep private data, keys, snapshots and account.
set -eu
[ "$(id -u)" = 0 ] && [ "${1:-}" = --keep-data ] || exit 2
prefix=/opt/polygun-bridge
[ ! -L "$prefix" ] && [ -L "$prefix/current" ] || exit 3
exec 9>"$prefix/update.lock"
flock -n 9
systemctl disable --now polygun-bridge-backup.timer polygun-bridge.service
systemctl stop polygun-bridge-backup.service
for unit in polygun-bridge.service polygun-bridge-backup.service polygun-bridge-backup.timer; do
 rm -f "/etc/systemd/system/$unit"
done
systemctl daemon-reload
retired=$(mktemp -d /opt/retired-polygun-bridge.XXXXXXXX)
mv "$prefix" "$retired/"
printf 'Retained releases and encrypted snapshots in %s\n' "$retired"
