#!/bin/sh
set -eu
image=${1:?choose python:3.12-slim-bookworm or ubuntu:24.04}
case "$image" in python:3.12-slim-bookworm|ubuntu:24.04) ;; *) exit 2;; esac
git archive HEAD scripts deploy src pyproject.toml .env.example | docker run --rm -v /etc/ssl/certs/ca-certificates.crt:/trusted.pem:ro -e BRIDGE_CA_BUNDLE=/trusted.pem -i "$image" sh -ec '
mkdir /app
cd /app
tar xf -
if ! command -v python3.12 >/dev/null; then
 apt-get update -qq
 DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3.12-venv ca-certificates
fi
mkdir -p /etc/systemd/system
printf "#!/bin/sh\n[ \"\$1\" = daemon-reload ]\n" >/usr/local/bin/systemctl
chmod +x /usr/local/bin/systemctl
sh scripts/install.sh
sh scripts/backup.sh
stat -c "%U %a %n" /var/backups/polygun-bridge/snapshot-*/*
stat -c "%U %a %n" /var/lib/polygun-bridge/* /etc/polygun-bridge/*
runuser -u polygun -- /opt/polygun-bridge/current/bin/python -m polygun_bridge.runtime
'
