#!/bin/sh
# From a reviewed checkout, with expected commit as sole argument.
set -eu
cd "$(dirname "$0")/.."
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
systemctl stop polygun-bridge.service
"$prefix/current/bin/python" -I - "$release" <<'PY'
import os,sys,subprocess,pwd
from pathlib import Path
from polygun_bridge.core.updates import apply_with_rollback
release=Path(sys.argv[1])
db=Path('/var/lib/polygun-bridge/bridge.sqlite')
def check():
    subprocess.run(['runuser','-u','polygun','--',str(release/'bin/polygun-bridge'),'init-db',str(db)],check=True)
    subprocess.run([release/'bin/python','-I','-c','import polygun_bridge.runtime'],check=True)
try:
    apply_with_rollback(release.parent/'current',release,db,release.with_suffix(release.suffix+'.sealed'),'/etc/polygun-bridge/archive.key',check)
finally:
    user=pwd.getpwnam('polygun')
    os.chown(db,user.pw_uid,user.pw_gid,follow_symlinks=False)
PY
systemctl start polygun-bridge.service
