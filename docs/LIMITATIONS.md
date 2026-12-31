# Technical limitations (this build)

1. pytest for this commit was executed on CPython 3.10.22 in the development sandbox. GitHub Actions is the Python 3.12 run, on ubuntu-24.04. A local pass is not a 3.12 pass.
2. Telethon and Aiogram are declared dependencies. Unit tests do not import them and do not open sockets.
3. PolyGun has no developer API. Coded button labels are only: Search Markets, Portfolio, Limit Orders, Wallet, Community Chat, Refresh, Referrals, Settings, Help and FAQs.
4. place_order always raises LiveTradeRefused.
5. Backups are unencrypted SQLite copies.
6. scripts/install.sh was not executed. This sandbox is not Debian 12 or Ubuntu 24.04 with systemd.
7. PR 1 is still open. This branch repeats gitignore and SECURITY.md. A trivial conflict is possible.
8. The repository is public while the README describes personal use. Making it private is an owner setting.
9. No load test. Hardware figures in README section 18 stay indicative.
10. Fee numbers are support-communicated and documented as mutable.
