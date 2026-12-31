# Base offline della PR 14

Usare solo dati sintetici e una macchina di prova dedicata. L'avvio della rete è
rifiutato in questa versione. La presenza dei client e del dispatcher non abilita
la ricezione Telegram o consultazioni autentiche. Nessun ordine viene inviato.

## Installazione

Su Debian 12 predisporre separatamente CPython 3.12 con venv, pip e il supporto
SQLite per serialize. Su Ubuntu 24.04 predisporre python3.12-venv. L'interprete deve
essere accessibile all'utente di sistema polygun. Da un checkout revisionato eseguire

    sudo env PYTHON312=/percorso/python3.12 sh scripts/install.sh

Lo script usa percorsi dedicati in /opt, /etc e /var/lib sotto polygun-bridge,
installa una nuova release e genera la chiave locale se assente. Non abilita servizio
o timer. Non eseguire su un'installazione di produzione. Il modello di configurazione
ha solo campi vuoti. Per una prova del ciclo offline impostare nel file locale
bridge.env POLYGUN_DB sul percorso /var/lib/polygun-bridge/bridge.sqlite,
POLYGUN_OWNER_ID su un intero positivo sintetico e POLYGUN_ENABLE_NETWORK a zero.
Lasciare vuote le credenziali.

## Backup e recupero

Da root sul sistema di prova eseguire `sh scripts/backup.sh`. Le copie cifrate di
database e configurazione finiscono in una directory snapshot sotto
/var/backups/polygun-bridge. La retention predefinita è 30 giorni. Conservare una
copia protetta della chiave separatamente. La sessione Telethon non è inclusa.
Con servizio fermo, ripristinare in percorsi nuovi e privati usando il comando
polygun-bridge in /opt/polygun-bridge/current/bin.

    polygun-bridge restore db.sealed /percorso/nuovo.sqlite --key /etc/polygun-bridge/archive.key
    polygun-bridge unseal-config env.sealed /percorso/nuovo.env --key /etc/polygun-bridge/archive.key

Verificare proprietario, permessi, database e configurazione prima di sostituire dati.
Il database ripristinato parte in pausa. Nessun ripristino automatico delle sessioni.
Il comando `sh scripts/update.sh DATA_DIR BACKUP_DIR` prepara solo una copia cifrata
del database. La funzione Python di rollback ripristina collegamento e database se
il controllo di una release fallisce. Non certifica il riavvio di systemd.

## Verifica riproducibile

In un ambiente virtuale Python 3.12 isolato eseguire

    python -m pip install . pytest
    python -m pip check
    python -m pytest
    python .github/check_credentials.py

La verifica delle credenziali richiede la cronologia Git completa. Consultare
SECURITY.md prima di pubblicare. Nessuna prova richiede token o account reali.
