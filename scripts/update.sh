#!/bin/sh
# From a reviewed checkout, with expected commit as sole argument.
set -eu
cd "$(dirname "$0")/.."
. ./scripts/tls.sh
[ "$(id -u)" = 0 ]
[ "$(git rev-parse HEAD)" = "$1" ]
[ -z "$(git status --porcelain)" ]
prefix=/opt/polygun-bridge
exec 9>"$prefix/update.lock"
flock -n 9
release=$(mktemp -d "$prefix/release.XXXXXXXX")
chmod 755 "$release"
"${PYTHON312:-python3.12}" -m venv "$release"
"$release/bin/python" -c 'import sys; assert sys.version_info[:2]==(3,12)'
"$release/bin/python" -m pip install .
"$release/bin/python" -m pip check
"$prefix/current/bin/python" -I scripts/activate.py "$release"
if [ -f "$prefix/candidate.sha" ] && [ "$(cat "$prefix/candidate.sha")" = "$1" ]; then
    rm "$prefix/candidate.sha"
fi
