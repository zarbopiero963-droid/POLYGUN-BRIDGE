#!/bin/sh
# Offline update helper. Refuses to run without an existing database backup.
# Does not git pull and does not start Telegram.
set -eu
if [ "$#" -ne 2 ]; then
  echo "usage: update.sh DATA_DIR BACKUP_DIR" >&2
  exit 1
fi
DATA="$1"
BACKUP="$2"
mkdir -p "$BACKUP"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
if [ ! -f "$DATA/bridge.sqlite" ]; then
  echo "missing database" >&2
  exit 2
fi
cp -a "$DATA/bridge.sqlite" "$BACKUP/bridge.sqlite.$STAMP"
echo "backup=$BACKUP/bridge.sqlite.$STAMP"
echo "rollback=cp -a $BACKUP/bridge.sqlite.$STAMP $DATA/bridge.sqlite"
