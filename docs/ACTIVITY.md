> Registro storico precedente. Per i risultati riproducibili consultare ROADMAP.md e REQUIREMENTS_MATRIX.md.

# Activity log

| ID | Requirement | State |
| --- | --- | --- |
| R01 | H24 process loop | Partial. runtime.py loops until stop. Not soak-tested. |
| R02 | Source CRUD and allow-list | Implemented. Covered by tests/test_sources_intake.py. |
| R03 | Telethon receive | Boundary only. No live login. |
| R04 | Message parser | Implemented offline. |
| R05 | Polymarket consultation via URL | Adapter sends the URL through a fake transport. Not live. |
| R06 | PolyGun reply monitoring | Stores replies when the router consults. |
| R07 | Inline buttons | Only the documented dashboard set. |
| R08 | Balance, portfolio, orders | Mapped to Wallet, Portfolio, Limit Orders. |
| R09 | Management bot commands | Router implemented. Aiogram dispatcher not bound. |
| R10 | Duplicates | Persistent unique key. Tested. |
| R11 | Errors and bounded reconnect | reconnect_delay caps at 6 attempts. |
| R12 | SQLite history | Messages, extracted fields, requests, events. |
| R13 | Linux installer | Script present, not executed on a VPS. |
| R14 | Credential protection | gitignore, redacting log filter, owner check. |
| R15 | Emergency stop | Latched until explicit clear. Does not cancel PolyGun orders. |
| R16 | Controlled updates | Not implemented beyond changelog. Rollback script absent. |
| R17 | Notifications individually configurable | Table and prefs. Delivery to Telegram not wired. |
| R18 | VPS metrics | /proc snapshot and threshold helper. |
| R19 | CI | Workflow committed. Result exists only after GitHub runs it. |
| R20 | Backup and restore | Implemented and unit-tested. Unencrypted. |
| R21 | Real-fund operations | Refused in code. |
| R22 | Phase B/C/D/E live tests | Not started. Owner participates later. |
