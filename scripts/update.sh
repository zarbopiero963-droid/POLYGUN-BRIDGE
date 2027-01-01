#!/bin/sh
# Prepare a snapshot with two paths or upgrade from a reviewed commit.
set -eu
umask 077
if [ "$#" = 2 ]; then
[ -f "$1/bridge.sqlite" ] || exit 2
mkdir -p "$2"
target=$(mktemp -d "$2/snapshot.XXXXXXXX")
cli=/opt/polygun-bridge/current/bin/polygun-bridge
"$cli" backup "$1/bridge.sqlite" "$target/db.sealed" --key /etc/polygun-bridge/archive.key
printf 'Encrypted backup %s/db.sealed\n' "$target"
exit 0
fi
# Upgrade only from a reviewed Git commit. Exclude local and ignored files.
[ "$#" = 1 ] && [ "$(id -u)" = 0 ] || exit 2
cd "$(dirname "$0")/.."
[ "$(git rev-parse HEAD)" = "$1" ] && [ -z "$(git status --porcelain)" ] || exit 3
. ./scripts/tls.sh
prefix=/opt/polygun-bridge
[ -L "$prefix/current" ] || exit 4
exec 9>"$prefix/update.lock"
flock -n 9
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
git archive --format=tar -o "$build/source.tar" "$1"
tar xf "$build/source.tar" -C "$build"
release=$(mktemp -d "$prefix/release.XXXXXXXX")
chmod 755 "$release"
(
 umask 022
 "${PYTHON312:-python3.12}" -m venv "$release"
 "$release/bin/python" -c 'import sys; assert sys.version_info[:2]==(3,12)'
 "$release/bin/python" -m pip install "$build"
 "$release/bin/python" -m pip check
)
runuser -u polygun -- "$release/bin/python" -I -c 'import polygun_bridge.runtime'
"$prefix/current/bin/python" -I "$build/scripts/activate.py" "$release"
install -m 644 "$build/scripts/backup.sh" "$prefix/"
if [ -f "$prefix/candidate.sha" ] && [ "$(cat "$prefix/candidate.sha")" = "$1" ]; then
    rm "$prefix/candidate.sha"
fi
