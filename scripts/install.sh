#!/bin/sh
# Installer for Debian 12 and Ubuntu 24.04 only.
# Does not touch unrelated systemd units. Does not start Telegram login.
set -eu
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
PREFIX="${PREFIX:-/opt/polygun-bridge}"
DATA="${DATA:-/var/lib/polygun-bridge}"
if [ "$(id -u)" -ne 0 ]; then
  echo "run as root on the VPS" >&2
  exit 1
fi
. /etc/os-release
case "${ID}-${VERSION_ID}" in
  debian-12|ubuntu-24.04) ;;
  *) echo "unsupported OS: ${ID} ${VERSION_ID}" >&2; exit 2 ;;
esac
python3 --version
install -d -m 0750 "$PREFIX" "$DATA" /etc/polygun-bridge /var/log/polygun-bridge
if [ ! -x "$PREFIX/.venv/bin/python" ]; then
  python3 -m venv "$PREFIX/.venv"
fi
"$PREFIX/.venv/bin/pip" install --upgrade pip
"$PREFIX/.venv/bin/pip" install -r "$ROOT/requirements.txt"
mkdir -p "$PREFIX/app"
cp -a "$ROOT/src" "$ROOT/pyproject.toml" "$ROOT/requirements.txt" "$PREFIX/app/"
"$PREFIX/.venv/bin/python" -m polygun_bridge.cli init-db "$DATA/bridge.sqlite" || \
  PYTHONPATH="$PREFIX/app/src" "$PREFIX/.venv/bin/python" -m polygun_bridge.cli init-db "$DATA/bridge.sqlite"
chmod 0600 "$DATA/bridge.sqlite"
if [ ! -f /etc/polygun-bridge/bridge.env ]; then
  install -m 0600 "$ROOT/.env.example" /etc/polygun-bridge/bridge.env
  echo "wrote /etc/polygun-bridge/bridge.env from example; replace placeholders locally" >&2
fi
install -m 0644 "$ROOT/deploy/polygun-bridge.service" /etc/systemd/system/polygun-bridge.service
systemctl daemon-reload
echo "installed. systemctl enable --now is intentionally NOT run until credentials exist."
