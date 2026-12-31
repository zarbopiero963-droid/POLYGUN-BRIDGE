"""Run under the previously installed interpreter. Only manage this project's unit."""

import os
import pwd
import sys
import time
import subprocess
from pathlib import Path
from polygun_bridge.core.updates import switch
from polygun_bridge.security.archive import backup, restore

UNIT = "polygun-bridge.service"


def system(*args):
    return subprocess.check_output(["systemctl", *args, UNIT], text=True).strip()


def activate(release, db, key, check, own, ctl=system):
    link = release.parent / "current"
    gate = release.parent / "maintenance"
    archive = release.with_suffix(release.suffix + ".sealed")
    ctl("is-active", "--quiet")
    gate.mkdir(mode=0o755)
    previous = link.resolve(strict=True)
    if previous == release or not link.is_symlink():
        raise ValueError
    started = False

    def validate():
        nonlocal started
        try:
            check()
            started = True
            ctl("start")
            invocation = ctl("show", "-p", "InvocationID", "--value")
            if not invocation or not invocation.isalnum():
                raise RuntimeError("no invocation")
            for _ in range(60):
                ctl("is-active", "--quiet")
                if (db.parent / ("ready-" + invocation)).is_file():
                    if invocation == ctl("show", "-p", "InvocationID", "--value"):
                        return
                    raise RuntimeError("unexpected restart")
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
