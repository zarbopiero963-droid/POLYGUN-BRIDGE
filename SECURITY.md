# Security policy

## Scope and status

This is a public repository for an independent personal-use project. The README describes intended features, not a deployed or certified service. No live credentials, Telegram sessions, personal chat contents, wallet private keys or production data belong in the repository.

## Mandatory protection requirements

- Treat the Telegram session file, API hash, bot token, password and authentication codes as secrets. Do not send them in chat, issues, pull requests, CI output, screenshots or logs.
- Keep secrets out of source control, build artifacts and unencrypted backups. Examples must contain only fictitious values.
- Restrictive filesystem permissions are necessary but do not by themselves isolate processes running under the same OS identity. Real account authentication requires verified isolation.
- Do not expose private chat content, personal identifiers or account information in public diagnostics. Use synthetic data for documented tests.
- Reject unauthorized access by default. A missing or unverified control must be treated as an open security requirement, not a passed test.
- No real financial operations may be initiated during development or tests. Account activity involving real funds remains the owner's responsibility.
- Never treat a successful local test as proof of deployment security.

## Incident handling

Do not publish suspected credentials or private details in public issues. Report the affected component privately to the repository owner, with minimal redacted evidence. If a secret is exposed, revoke or rotate it through the official service and review affected access. Deleting a file or adding an ignore rule does not remove previously committed secrets.

## Known limitations

No authentication, session isolation, backup security, live connectivity or runtime protection has been certified. The ignore file is a preventive convenience, not a guarantee against disclosure. No real account data is required for repository-side security checks.

Database backups produced by polygun-bridge backup are plain SQLite copies. They must not be stored where a session file is readable, and this build does not encrypt them. Do not put the Telethon session inside the database path.
