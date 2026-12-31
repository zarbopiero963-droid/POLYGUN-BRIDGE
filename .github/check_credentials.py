"""Offline repository checks. Never print matched values or file contents."""

import re
import subprocess
from pathlib import Path

PROTECTED = [
    ".env",
    ".env.production",
    ".env.example.local",
    ".envrc",
    "bridge.env",
    "local/dev.env.bak",
    "local/.env.example",
    "bot_token.txt",
    "telegram.token",
    "token.json",
    "bot-token.prod",
    "TELEGRAM_API_HASH",
    "BOT_TOKEN",
    ".credentials",
    "credentials.json",
    "nested/secrets.json",
    "private/settings",
    "credentials/account",
    "secrets/token",
    "auth/data",
    ".netrc",
    ".git-credentials",
    "auth.json",
    "api_id.txt",
    "apiHash.txt",
    "client.Session",
    "bot.Db-wal",
    "foo.Sqlite3",
    "api.key.bak",
    "password.txt",
    "otp.txt",
    "2fa.txt",
    "wallet.json",
    "private_key.txt",
    "seed_phrase.txt",
    "archive.key",
    "keys/key",
    "client.pem",
    "server.p12",
    "cert.pfx",
    "id_ed25519",
    ".ssh/config",
    "a.session",
    "a.session-journal",
    "a.session-wal",
    "a.session-shm",
    "a.session.bak",
    "local/client.SESSION",
    "user.tgsession",
    "string_session.txt",
    "session.txt",
    "sessions/user",
    "tdata/map",
    "bridge.db",
    "bridge.db-wal",
    "bridge.db-shm",
    "bridge.db-journal",
    "bridge.db.bak",
    "local/one.sqlite",
    "local/one.sqlite3",
    "local/one.sqlite3-wal",
    "local/one.sqlite-shm",
    "state/a",
    "data/a",
    "runtime/a",
    "dump.sql",
    "copy.sql.gz",
    "backup/db",
    "backups/archive",
    "snapshot-01/a",
    "db.sealed",
    "env.enc",
    "archive.tar.gz",
    "bundle.zip",
    "logs/a",
    "bridge.log",
    "bridge.log.1",
    "config.toml",
    "bridge.conf",
    "settings.local.json",
]
PUBLIC = [
    ".env.example",
    "README.md",
    "SECURITY.md",
    ".gitignore",
    ".github/check_credentials.py",
    ".github/workflows/protect.yml",
    "src/polygun_bridge/runtime.py",
    "docs/OPERATIONS.md",
]


def git(*args):
    return subprocess.check_output(["git", "-c", "core.excludesFile=/dev/null", *args])


def require(condition, reason):
    if not condition:
        raise SystemExit(reason)


def ignored(paths):
    result = subprocess.run(
        [
            "git",
            "-c",
            "core.excludesFile=/dev/null",
            "check-ignore",
            "--no-index",
            "-z",
            "--stdin",
        ],
        input=b"\0".join(paths) + b"\0",
        stdout=subprocess.PIPE,
        check=False,
    )
    require(result.returncode in (0, 1), "git check-ignore failed")
    return set(result.stdout.split(b"\0")) - {b""}


# Telegram formats must be detected even inside checksum or reference expressions.
TELEGRAM = (
    rb"(?<!\d)\d{5,16}:[\w-]{30,50}(?![\w-])",
    rb"(?<![\w-])1[A-Za-z0-9_-]{340,370}={0,2}(?![\w-])",
)
HEX = re.compile(rb"(?i)(?<![a-f0-9])(?:[a-f0-9]{32}|[a-f0-9]{64})(?![a-f0-9])")
# Recognize only the digest itself, never suppress the rest of a matching line.
CHECKSUM = re.compile(
    rb"""(?ix)(?:\b|_)(?P<kind>sha-?256|md5|checksum)['"]?[ \t]*[:=][ \t]*['"]?"""
    rb"""(?P<digest>[a-f0-9]{64}|[a-f0-9]{32})(?![a-f0-9])"""
)
ASSIGNMENT = re.compile(
    rb"""(?i)\b(api_hash|bot_token|string_session|password|seed_phrase|private_key)"""
    rb"""['"]?\s*([:=])[ \t]*(?:\r?\n[ \t]*(?![A-Z_][A-Z_0-9]*[ \t]*=))*(['"]?)([a-z0-9_+/.-]{6,})"""
)
# Public release hash already present in the history of the original workflow.
RELEASE_HASH = b"551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb"


def python_reference(match):
    key, operator, quote, value = match.groups()
    if quote:
        return False
    if operator == b":":
        return value in (b"SecretStr", b"Optional", b"Annotated", b"SecretBytes")
    following = match.string[match.end() : match.end() + 1]
    if value in (b"os.getenv", b"os.environ.get", b"getenv", b"getpass.getpass"):
        return following == b"("
    if value in (b"os.environ", b"config", b"settings", b"environ"):
        return following == b"["
    # Keyword forwarding, including settings.bot_token and self.api_hash.
    return bool(re.fullmatch(rb"(?:[a-zA-Z_]\w*\.)*" + re.escape(key), value))


def suspect(data, *, python=False):
    if any(re.search(rule, data) for rule in TELEGRAM):
        return True
    for match in ASSIGNMENT.finditer(data):
        if not python or not python_reference(match):
            return True
    checksums = {
        m.span("digest")
        for m in CHECKSUM.finditer(data)
        if len(m["digest"])
        == {b"sha256": 64, b"md5": 32}.get(
            m["kind"].lower().replace(b"-", b""), len(m["digest"])
        )
    }
    return any(
        m.group() != RELEASE_HASH and m.span() not in checksums
        for m in HEX.finditer(data)
    )


def detector_tests():
    digest = b"ab" * 32
    token = b"123456:" + b"x" * 35
    key = b"bot_token"
    bad = (
        token,
        b"1" + b"x" * 352,
        digest[:32],
        digest,
        key + b"=examplevalue",
        key + b"='settings.bot_token'",
        b"sha256=" + digest + b" " + token,
        b"sha256=" + digest + b" " + digest,
        b"api_hash=" + digest[:32],
        b"private_key=" + digest,
        b"md5=" + digest,
        key + b"=\n'examplevalue'",
        b"private_key=" + RELEASE_HASH,
        b"password=" + b"'examplevalue'",
    )
    good = (
        key + b"=settings.bot_token",
        key + b"=" + key,
        b"api_hash=" + b"os.environ['API_HASH']",
        b"password=" + b"os.getenv('PASSWORD')",
        b"password:" + b" SecretStr",
        b"API_HASH=\nBOT_TOKEN=\nPASSWORD=\n",
        b"SHA256 = '" + digest + b"'",
        b"--hash=sha256:" + digest,
        b"md5:" + digest[:32],
        b"EXPECTED_SHA256 = " + digest,
        b"SHA-256: " + digest,
        b"commit=" + digest[:40],
        b'{"checksum": "' + digest + b'"}',
    )
    for example in bad:
        require(suspect(example, python=True), "Missed sensitive value")
    for example in good:
        require(not suspect(example, python=True), "Unexpected detector match")
    require(suspect(good[0]), "Python exemption outside source")
    return len(bad), len(good)


def check_content(name, content):
    require(
        not suspect(content, python=name.endswith(b".py")), "Sensitive content detected"
    )
    if name == b".env.example":
        require(
            all(
                re.fullmatch(rb"[A-Z][A-Z0-9_]*=", line.strip())
                for line in content.splitlines()
                if line.strip()
            ),
            "Template must contain blank assignments only",
        )


def main():
    require(
        git("rev-parse", "--is-shallow-repository").strip() == b"false",
        "Full history required",
    )
    blocked = {name.encode() for name in PROTECTED}
    require(
        ignored(blocked | {name.encode() for name in PUBLIC}) == blocked,
        "Unexpected ignore policy for synthetic paths",
    )
    bad, good = detector_tests()
    tracked = git("ls-files", "-z").split(b"\0")[:-1]
    require(not ignored(tracked), "Ignored path in index")
    for name in tracked:
        path = Path(name.decode())
        require(not path.is_symlink() and path.is_file(), "Unexpected file type")
        check_content(name, path.read_bytes())
        check_content(name, git("show", b":" + name))
    commits = git("rev-list", "HEAD").splitlines()
    objects = set()
    paths = set()
    for commit in commits:
        require(
            not suspect(git("show", "-s", "--format=%B", commit)),
            "Sensitive commit message",
        )
        for entry in git("ls-tree", "-r", "-z", commit).split(b"\0")[:-1]:
            meta, name = entry.split(b"\t", 1)
            paths.add(name)
            oid = meta.split()[2]
            if (oid, name) not in objects:
                check_content(name, git("cat-file", "blob", oid))
                objects.add((oid, name))
    require(not ignored(paths), "Protected path in reachable history")
    print(
        f"OK: {len(blocked)} protected, {len(PUBLIC)} public, {bad} sensitive and {good} benign probes, "
        f"{len(commits)} commits, {len(objects)} path/blob pairs"
    )


if __name__ == "__main__":
    main()
