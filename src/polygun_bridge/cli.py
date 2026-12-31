import argparse
import os

from cryptography.fernet import Fernet

from . import __version__
from .database.store import Database
from .security.archive import backup, restore


def main(argv=None):
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("init-db", "keygen", "backup", "restore"):
        p = sub.add_parser(name)
        p.add_argument("path")
        if name in ("backup", "restore"):
            p.add_argument("destination")
            p.add_argument("--key", required=True)
    args = parser.parse_args(argv)
    if args.cmd == "keygen":
        with open(args.path, "xb") as f:
            f.write(Fernet.generate_key())
    elif args.cmd == "init-db":
        db = Database(args.path)
        try:
            if not db.integrity_ok():
                raise RuntimeError("integrity check failed")
        finally:
            db.close()
    else:
        {"backup": backup, "restore": restore}[args.cmd](
            args.path, args.destination, args.key
        )
    return 0


if __name__ == "__main__":
    main()
