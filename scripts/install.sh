#!/bin/sh
set -eu
[ "$(id -u)" = 0 ]
. /etc/os-release
case "$ID-$VERSION_ID" in debian-12|ubuntu-24.04) ;; *) exit 2;; esac
PY=${PYTHON312:-python3.12}
"$PY" -c 'import sys,sqlite3; assert sys.version_info[:2]==(3,12) and hasattr(sqlite3.Connection,"serialize")'
cd "$(dirname "$0")/.."
. ./scripts/tls.sh
prefix=/opt/polygun-bridge
data=/var/lib/polygun-bridge
[ ! -e "$prefix/current" ] || exit 3
if ! id polygun >/dev/null 2>&1; then
 useradd --system --user-group --home-dir "$data" --shell /usr/sbin/nologin polygun
fi
[ "$(df -Pk /opt | awk 'END{print $4}')" -ge 524288 ] || exit 4
[ "$(awk '/^MemTotal:/{print $2}' /proc/meminfo)" -ge 524288 ] || exit 4
install -d -m 755 "$prefix"
install -d -o polygun -g polygun -m 700 "$data"
install -d -m 700 /etc/polygun-bridge
release=$(mktemp -d "$prefix/release.XXXXXXXX")
chmod 755 "$release"
"$PY" -m venv "$release"
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
cp -R src pyproject.toml "$build/"
"$release/bin/python" -m pip install "$build"
"$release/bin/python" -m pip check
runuser -u polygun -- "$release/bin/polygun-bridge" init-db "$data/bridge.sqlite"
envfile=/etc/polygun-bridge/bridge.env
if [ ! -e "$envfile" ]; then install -m 600 .env.example "$envfile"; fi
chmod 600 "$envfile"
if [ ! -e /etc/polygun-bridge/archive.key ]; then
 "$release/bin/polygun-bridge" keygen /etc/polygun-bridge/archive.key
fi
ln -s "$release" "$prefix/current"
install -m 644 deploy/polygun-bridge.service /etc/systemd/system/
install -m 644 scripts/backup.sh "$prefix/"
install -m 644 deploy/polygun-bridge-backup.* /etc/systemd/system/
systemctl daemon-reload
echo "Installed offline. Configure locally before enable."
{
    echo "OS=$ID-$VERSION_ID"
    "$release/bin/python" --version
    "$release/bin/polygun-bridge" --version
    stat -c '%U %a %n' "$data" "$data/bridge.sqlite" "$envfile" /etc/polygun-bridge/archive.key
    echo "Service installed. Login, startup and restart pending."
} > /etc/polygun-bridge/install.report
chmod 600 /etc/polygun-bridge/install.report
