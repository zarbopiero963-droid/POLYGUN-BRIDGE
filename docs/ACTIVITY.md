> Registro storico offline. Per il runtime consultare OPERATIONS.md e LIMITATIONS.md.

# Activity log

| ID | Requirement | State |
| --- | --- | --- |
| R01 | H24 process loop | Partial. runtime.py loops until stop. Not soak-tested. |
| R02 | Source CRUD and allow-list | Implemented. Covered by tests/test_offline_base.py. |
| R03 | Telethon receive | Boundary only. No live login. |
| R04 | Message parser | Implemented offline. |
| R05 | Polymarket consultation via URL | Strict URL validation. Synthetic transport only in tests. |
| R06 | PolyGun reply monitoring | No live response monitoring in this baseline. |
| R07 | Inline buttons | Only the documented dashboard set. |
| R08 | Balance, portfolio, orders | Mapped to Wallet, Portfolio, Limit Orders. |
| R09 | Management bot commands | Dispatcher constructible. No live polling. |
| R10 | Duplicates | Persistent unique key. Tested. |
| R11 | Errors and bounded reconnect | reconnect_delay caps at 6 attempts. |
| R12 | SQLite history | Messages, extracted fields, requests, events. |
| R13 | Linux installer | Script present, not executed on a VPS. |
| R14 | Credential protection | gitignore, redacting log filter, owner check. |
| R15 | Emergency stop | Latched until explicit clear. Does not cancel PolyGun orders. |
| R16 | Controlled updates | Encrypted pre-update snapshot and offline rollback helper. |
| R17 | Notifications individually configurable | Table and prefs. Delivery to Telegram not wired. |
| R18 | VPS metrics | /proc snapshot and threshold helper. |
| R19 | CI | Workflow committed. Result exists only after GitHub runs it. |
| R20 | Backup and restore | Authenticated backup and paused restore tested locally. |
| R21 | Real-fund operations | Refused in code. |
| R22 | Phase B/C/D/E live tests | Not started. Owner participates later. |
