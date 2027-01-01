#!/bin/sh
# Use disposable local images with Git, Python 3.12, venv and setpriv.
set -eu
image=${1:?local Linux test image}
wheels=${2:?absolute directory of offline wheels}
suite=$(cat <<'CONTAINER'
set -eu
mkdir /app
cd /app
tar xf -
git init -q
git add .
git -c user.email=offline@example.invalid -c user.name=Tester commit -qm local
sha=$(git rev-parse HEAD)
python3.12 -V
mkdir -p /etc/systemd/system
cat > /usr/local/bin/systemctl <<'STUB'
#!/bin/sh
echo "$@" >>/tmp/systemctl.events
db=/var/lib/polygun-bridge/bridge.sqlite
inv=$(printf "%032x" 1)
case "$1" in
daemon-reload|disable|reset-failed) exit 0 ;;
show) if [ "$3" = ActiveState ]; then echo inactive; else echo "$inv"; fi ;;
stop)
 if [ -f /tmp/runtime.pid ]; then
    kill "$(cat /tmp/runtime.pid)" || exit 1
    rm /tmp/runtime.pid
    sleep 1
 fi ;;
is-active)
 if [ -f /tmp/fail ] && [ -f "$db.marker" ]; then
    rm /tmp/fail "$db.marker"
    exit 1
 fi
 if [ -f /tmp/fail ] && [ -f "/var/lib/polygun-bridge/ready-$inv" ]; then touch "$db.marker"; fi ;;
start)
 if [ -d /opt/polygun-bridge/maintenance ]; then
    rm -f "/var/lib/polygun-bridge/ready-$inv"
    env INVOCATION_ID="$inv" POLYGUN_DB="$db" POLYGUN_OWNER_ID=1 POLYGUN_ENABLE_NETWORK=0 setpriv --reuid=polygun --regid=polygun --init-groups /opt/polygun-bridge/current/bin/python -I -m polygun_bridge.runtime </dev/null >/tmp/worker.log 2>&1 &
    echo $! >/tmp/runtime.pid
 fi ;;
*) exit 7;;
esac
STUB
chmod +x /usr/local/bin/systemctl
sh scripts/install.sh
prefix=/opt/polygun-bridge
bin=$prefix/current/bin
cli=$bin/polygun-bridge
db=/var/lib/polygun-bridge/bridge.sqlite
key=/etc/polygun-bridge/archive.key
envf=/etc/polygun-bridge/bridge.env
"$bin/python" -m pip install pytest
"$bin/python" -m pip check
"$bin/python" -m pytest
catalog=/var/lib/polygun-bridge/catalog.key
for pass in 1 2; do
    runuser -u polygun -- "$bin/python" -I -c 'from pathlib import Path
from polygun_bridge.security.observations import observation_key
assert len(observation_key(Path("/var/lib/polygun-bridge"), ("test", "1", "4"))) == 32'
    test "$(stat -c %U:%a:%s "$catalog")" = polygun:600:32
done
for i in 1 2; do
runuser -u polygun -- env POLYGUN_DB="$db" POLYGUN_OWNER_ID=1 POLYGUN_ENABLE_NETWORK=0 "$bin/python" -I -m polygun_bridge.runtime &
pid=$!
runuser -u polygun -- "$bin/python" -I - "$db" <<'PY'
import sys,time,sqlite3
db=sqlite3.connect(sys.argv[1])
for _ in range(120):
    if db.execute('select running from service_state').fetchone()[0]: break
    time.sleep(.1)
else: raise RuntimeError("offline start failed")
db.execute('update service_state set running=0,paused=1')
db.commit()
PY
wait "$pid"
done
sh scripts/backup.sh
sh scripts/update.sh /var/lib/polygun-bridge /tmp/snap
"$cli" restore /tmp/snap/snapshot.*/db.sealed /tmp/restored --key "$key"
"$cli" unseal-config /var/backups/polygun-bridge/snapshot-*/env.sealed /tmp/out --key "$key"
cmp /tmp/out "$envf"
test "$(stat -c %a /etc/polygun-bridge/install.report)" = 600
test -s "$prefix/backup.status"
sh scripts/stage.sh "$sha"
test "$(cat "$prefix/candidate.sha")" = "$sha"
old=$(readlink "$prefix/current")
sh scripts/update.sh "$sha"
current=$(readlink "$prefix/current")
test "$current" != "$old"
test ! -e "$prefix/candidate.sha"
touch /tmp/fail
if sh scripts/update.sh "$sha"; then exit 8; fi
test ! -f /tmp/fail
test ! -e "$prefix/maintenance"
test "$current" = "$(readlink "$prefix/current")"
test "$(stat -c %U:%a "$db")" = polygun:600
"$bin/python" -I - "$db" <<'PY'
import sqlite3,sys
for p in (sys.argv[1],'/tmp/restored'):
 c=sqlite3.connect(p)
 assert c.execute("pragma integrity_check").fetchone()==('ok',)
 assert c.execute("select running,paused from service_state").fetchone()==(0,1)
PY
sh scripts/uninstall.sh --keep-data
test ! -e "$prefix"
test ! -e /etc/systemd/system/polygun-bridge.service
for f in "$key" "$envf" "$db" "$catalog"; do test "$(stat -c %a "$f")" = 600; done
cat /tmp/systemctl.events
echo PASS
CONTAINER
)
git archive "${3:-HEAD}" | docker run --pull=never --rm --network none -i \
  -v "$wheels:/wheels:ro" -e PIP_NO_INDEX=1 -e PIP_FIND_LINKS=/wheels \
  "$image" sh -ec "$suite"
