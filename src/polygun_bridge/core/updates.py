"""Offline release switch. Caller stops the dedicated service first."""

import os
from pathlib import Path

from ..security.archive import backup, restore


def switch(link, release):
    tmp = link.with_name(".next-" + str(os.getpid()))
    tmp.symlink_to(release)
    try:
        os.replace(tmp, link)
    finally:
        tmp.unlink(missing_ok=True)


def apply_with_rollback(link, release, database, archive, key, check):
    previous = link.resolve(strict=True)
    release = Path(release).resolve(strict=True)
    if not link.is_symlink() or previous == release:
        raise ValueError
    backup(database, archive, key)
    try:
        switch(link, release)
        check()
    except BaseException:
        switch(link, previous)
        restore(archive, database, key, replace=True)
        raise
