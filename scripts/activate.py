"""Run under the previously installed interpreter. Only manage this project's unit."""

import os
import pwd
import re
import subprocess
import sys
import time
from pathlib import Path

from polygun_bridge.core.updates import switch
from polygun_bridge.security.archive import backup, restore

UNIT = "polygun-bridge.service"


def system(*args):
    return subprocess.check_output(
        ["systemctl", *args, UNIT], text=True, timeout=120
    ).strip()


def activate(release, db, key, check, own, ctl=system):
    link = release.parent / "current"
    gate = release.parent / "maintenance"
    archive = release.with_suffix(release.suffix + ".sealed")
    ctl("is-active", "--quiet")
    previous = link.resolve(strict=True)
    if previous == release or not link.is_symlink():
        raise ValueError
    gate.mkdir(mode=0o755)
    started = False

    def validate():
        nonlocal started
        try:
            check()
            started = True
            ctl("start")
            invocation = ctl("show", "-p", "InvocationID", "--value")
            if not re.fullmatch("[0-9a-f]{32}", invocation):
                raise RuntimeError("no invocation")
            marker = db.parent / ("ready-" + invocation)
            # Hold intake closed during probation. Never restore over new intake.
            stable = 0
            for _ in range(90):
                ctl("is-active", "--quiet")
                if invocation != ctl("show", "-p", "InvocationID", "--value"):
                    raise RuntimeError("unexpected restart")
                if marker.is_file() and not marker.is_symlink():
                    if stable == 15:
                        return
                    stable += 1
                elif stable:
                    raise RuntimeError("readiness lost")
                time.sleep(1)
            raise TimeoutError("readiness timeout")
        except BaseException:
            if started:
                ctl("stop")
            raise

    ctl("stop")
    try:
        backup(db, archive, key)
    except BaseException:
        gate.rmdir()
        ctl("start")
        raise
    try:
        switch(link, release)
        validate()
    except BaseException:
        if started and ctl("show", "-p", "ActiveState", "--value") not in (
            "inactive",
            "failed",
        ):
            raise RuntimeError("service still active; maintenance retained")
        switch(link, previous)
        restore(archive, db, key, replace=True)
        own()
        gate.rmdir()
        ctl("reset-failed")
        ctl("start")
        raise
    gate.rmdir()


if __name__ == "__main__":
    release = Path(sys.argv[1])
    db = Path("/var/lib/polygun-bridge/bridge.sqlite")

    def check():
        subprocess.run(
            [
                "runuser",
                "-u",
                "polygun",
                "--",
                release / "bin/polygun-bridge",
                "init-db",
                db,
            ],
            check=True,
        )
        subprocess.run(
            [release / "bin/python", "-I", "-c", "import polygun_bridge.runtime"],
            check=True,
        )

    def own():
        user = pwd.getpwnam("polygun")
        os.chown(db, user.pw_uid, user.pw_gid, follow_symlinks=False)

    activate(release, db, "/etc/polygun-bridge/archive.key", check, own)
