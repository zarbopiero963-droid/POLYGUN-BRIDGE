# Operational manual (offline build)

Live Telegram and PolyGun checks are a later phase with the owner present.

Supported installer OS strings: debian 12 and ubuntu 24.04.

    sudo sh scripts/install.sh

The script creates /opt/polygun-bridge, /var/lib/polygun-bridge and /etc/polygun-bridge/bridge.env mode 0600 when missing. It does not enable the service and does not run a Telethon login.

Create the service user before enable:

    sudo useradd --system --home /var/lib/polygun-bridge --shell /usr/sbin/nologin polygun
    sudo chown -R polygun:polygun /var/lib/polygun-bridge

Maintenance, from a checkout:

    PYTHONPATH=src python -m polygun_bridge.cli --version
    PYTHONPATH=src python -m polygun_bridge.cli init-db ./bridge.sqlite
    PYTHONPATH=src python -m polygun_bridge.cli backup ./bridge.sqlite ./bridge.sqlite.bak
    PYTHONPATH=src python -m polygun_bridge.cli restore ./bridge.sqlite.bak ./bridge.sqlite

Restore forces the service paused and rewrites in-progress requests to suspended.

Management commands: /start /help /status /sources /settings /markets /balance /portfolio /orders /history /stats /logs /pause /resume /stop /system /version /emergency

Only POLYGUN_OWNER_ID is accepted. Market, balance, portfolio and orders return polygun offline until a transport is attached. They do not send orders.

/emergency latches intake and reports queued or suspended requests. Orders already open inside PolyGun are not cancelled.
