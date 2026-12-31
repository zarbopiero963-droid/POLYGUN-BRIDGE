"""Offline maintenance commands. Never connects to Telegram."""

from __future__ import annotations

import argparse
import sys

from polygun_bridge import __version__
from polygun_bridge.database.store import Database


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="polygun-bridge")
    parser.add_argument("--version", action="store_true")
    sub = parser.add_subparsers(dest="cmd")
    init = sub.add_parser("init-db")
    init.add_argument("path")
    backup = sub.add_parser("backup")
    backup.add_argument("source")
    backup.add_argument("destination")
    restore = sub.add_parser("restore")
    restore.add_argument("backup_path")
    restore.add_argument("destination")
    args = parser.parse_args(argv)
    if args.version or args.cmd is None:
        print(__version__)
        return 0
    if args.cmd == "init-db":
        db = Database(args.path)
        print("ok" if db.integrity_ok() else "corrupt")
        db.close()
        return 0
    if args.cmd == "backup":
        db = Database(args.source)
        db.backup_to(args.destination)
        db.close()
        print(args.destination)
        return 0
    if args.cmd == "restore":
        db = Database(args.destination)
        db.restore_from(args.backup_path)
        db.close()
        print("restored_paused")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
