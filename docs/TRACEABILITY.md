# README traceability

Status: implemented, partial, or missing. Tested means an offline pytest covered the behavior. Authentic means a live Telegram or PolyGun check. None of those authentic checks have been run.

| Section | Topic | Code | Test | Authentic |
| --- | --- | --- | --- | --- |
| 1 | Personal self-hosted bridge, no web or MCP | partial | no | no |
| 2 | H24, sources, parse, PolyGun read, duplicates, emergency stop | partial | partial | no |
| 3 | Independent, private credentials, modular | partial | partial | no |
| 4 | Separated receiver, parser, queue, PolyGun, db, bot | partial | partial | no |
| 5 | Source kinds and CRUD | implemented | tested | no |
| 6 | Parser and rejection of ambiguous input | implemented locally; must be on the branch with tests | tested locally | no |
| 7 | PolyGun via Telethon, no official API, no live orders | partial | tested offline | no |
| 8 | Market types kept as data | partial | parser set | no |
| 9 | Fee constants marked mutable | implemented | tested | no |
| 10 | Management commands and owner-only access | partial | router tested | Aiogram socket not opened |
| 11 | Notification switches | partial | preference persistence tested | delivery not tested |
| 12 | Duplicate key persists | implemented | tested | no |
| 13 | Bounded reconnect | partial | backoff cap tested | no live FloodWait |
| 14 | SQLite, history, backup, restore | implemented | tested | no |
| 15 | No secrets in git, redacting logs, session mode | partial | tested | no 2FA login |
| 16 | Emergency latch, no PolyGun cancel | implemented | tested | no |
| 17 | Host snapshot | partial | disk field tested | no |
| 18 | Hardware table | missing load test | no | no |
| 19 | Stack and CI | Python 3.12 | offline pytest | no live test |
| 20 | Repository layout | partial | n/a | n/a |
| 21 | Installer | script | isolated containers | no |
| 22 | Backup, restore, sealed copy | partial | tested | no |
| 23 | Update with rollback | partial | offline release rollback tested | no VPS |
| 24 | Phases A-E | A partial, B-E missing | A partial | B-E not run |
| 25 | Roadmap through V1.0 | not V1.0 | no | no |
| 26 | Compliance notes stay private | no legal memo in git | no | no |
| 27 | No SaaS and no third-party custody | non-goal | no | no |
| 28 | Documentation links | references only | no | no |
| 29 | All rights reserved | LICENSE | no | no |
| 30 | Not an official PolyGun product | documented | no | no |

The approved security policy and workflow come from main. See LIMITATIONS.md for the scope of the offline tests.
