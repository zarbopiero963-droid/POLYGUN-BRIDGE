# Manuale operativo per i collaudi

## Installazione isolata

Su un host dedicato Debian 12 o Ubuntu 24.04 con systemd, predisporre Python 3.12 con venv, pip e sqlite3 con serialize. Il Python di sistema di Debian 12 non soddisfa il requisito. Conservare l'interprete in un percorso leggibile dall'utente di servizio anche con ProtectHome. Usare un checkout pulito e revisionato. Il nome polygun e le directory del servizio devono essere dedicati.

    sudo env PYTHON312=/usr/bin/python3.12 sh scripts/install.sh
    sudoedit /etc/polygun-bridge/bridge.env

Adattare il percorso dell'interprete. Il file root 0600 contiene le sole credenziali locali richieste dal modello .env.example. Inserire ID proprietario, dati API personali, token del gestionale e identità verificata del bot PolyGun (username e ID numerico). Mantenere i percorsi predefiniti e POLYGUN_ENABLE_NETWORK=0. Nessuna credenziale in argomenti, commit, log o issue.

## Fase autentica futura con il proprietario

A servizio fermo, l'operatore esegue il login interattivo su terminale privato senza registrazione. Il login apre una connessione indipendentemente dal flag del runtime.

    sudo systemd-run --pty --wait --collect -p User=polygun -p UMask=0077 -p EnvironmentFile=/etc/polygun-bridge/bridge.env /opt/polygun-bridge/current/bin/python -m polygun_bridge.login

Inserire telefono, OTP e 2FA solo sul terminale. Proteggere owner.session come una password. Per revocare, fermare il servizio, terminare la sessione dai dispositivi Telegram, ruotare il token tramite BotFather se compromesso, sostituire i valori locali e ripetere l'accesso. Verificare anche la sicurezza degli archivi precedenti.

Dopo il collaudo concordato impostare POLYGUN_ENABLE_NETWORK=1 nel file protetto. Attivare solo le unità dedicate.

    sudo systemctl enable --now polygun-bridge.service
    sudo systemctl status polygun-bridge.service
    sudo systemctl enable --now polygun-bridge-backup.timer

## Comandi privati del gestionale

- /start mostra il menu. /help elenca i comandi. /status, /system e /version mostrano stato e risorse. /restart richiede il riavvio tramite systemd.
- /sources add ID tipo nome usa ID numerico con segno e nome iniziale senza spazi. Tipi public_group, private_group, public_channel, private_channel, private_chat, bot, saved_messages. Usare /sources rename ID nome, /sources format ID json, /sources off ID, /sources on ID. /sources remove ID revoca logicamente mantenendo lo storico. Usare on per ripristinare.
- /settings min_disk_mb 512 e /settings min_ram_mb 128 configurano soglie in MiB. /notify elenca le preferenze, /notify duplicate off disabilita un evento.
- /resume avvia la ricezione, /pause la sospende. /stop e /emergency bloccano localmente. Controllare i pendenti, poi /clear mantiene la pausa fino a /resume. Nessuna cancellazione esterna. Un invio già avvenuto non è revocabile.
- /history elenca gli ID, /stats i conteggi e /logs i codici. /markets ID consulta un elemento in coda, /markets URL un link diretto. /markets, /balance, /portfolio e /orders richiedono la dashboard PolyGun già visibile. Leggere i risultati nella chat originale. In caso di timeout verificare manualmente prima di ogni nuova consultazione.

## Manutenzione locale come root

    sh /opt/polygun-bridge/backup.sh
    cd /var/backups/polygun-bridge
    ls -ld snapshot-*

Il timer usa RETENTION_DAYS=30 modificabile con un override systemd. Custodire separatamente una copia sicura di /etc/polygun-bridge/archive.key. Senza chiave non esiste recupero. Le sessioni non sono archiviate. Per provare un ripristino impostare SNAP al percorso dello snapshot scelto e lavorare come root in una directory privata nuova.

    umask 077
    cli=/opt/polygun-bridge/current/bin/polygun-bridge
    key=/etc/polygun-bridge/archive.key
    "$cli" restore "$SNAP/db.sealed" ./restored.sqlite --key "$key"
    "$cli" unseal-config "$SNAP/env.sealed" ./restored.env --key "$key"

Le destinazioni devono essere assenti. Prima di sostituire i dati fermare servizio e timer, creare un backup preventivo, verificare integrità e assenza di journal attivi. Controllare la configurazione ripristinata e disabilitare la rete. Installare il DB come polygun e la configurazione come root con modo 0600. Verificare la pausa prima di riattivare. Non ripristinare token revocati.

Dalla versione con layout current, usare sh scripts/update.sh SHA_COMPLETO come root da un checkout dedicato, nuovo e revisionato, senza file estranei. Il controllo offline avviene a servizio fermo. In caso di errore verificare collegamento current, archivio .sealed e stato SQLite prima di avviare manualmente. Il rollback automatico copre eccezioni della migrazione e dell'import. Il riavvio systemd, le modifiche alle unità e le interruzioni improvvise richiedono verifica separata.

## Gestione universale, schema 3

Conservare il file protetto esistente. BRIDGE_PROVIDERS=polygun è il valore iniziale. /providers e /connections elencano gli adattatori configurati. /providers select polygun cambia la selezione. /providers off polygun interrompe la consultazione e memorizza la pausa. /providers on polygun richiede una nuova connessione. Dopo un ripristino riabilitare separatamente i provider desiderati e verificare /status prima di /resume.

Il comando /sources format ID json:link usa il campo link come URL. La presenza contemporanea di link e url è ambigua. Le voci Backup e ripristino e Aggiornamenti rimandano alle procedure locali autorizzate. Nessun comando remoto esegue operazioni privilegiate.
