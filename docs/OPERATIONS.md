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
- /history elenca gli ID, /stats i conteggi e /logs i codici. /markets ID consulta un elemento in coda, /markets URL un link diretto. /markets, /balance, /portfolio e /orders richiedono la dashboard PolyGun già visibile. Il gestionale visualizza i valori riconosciuti e la data del messaggio. Controllare la chat originale per i risultati incerti o incompleti. In caso di timeout verificare manualmente prima di ogni nuova consultazione.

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

## TLS, staging e attivazione

Usare ca-certificates aggiornato. In presenza di una CA privata autorizzata, installarla nel trust store della macchina oppure passare BRIDGE_CA_BUNDLE con il percorso assoluto del bundle PEM verificato a install.sh e update.sh. La variabile riguarda pip. Evitare PIP_TRUSTED_HOST. Non importare certificati ricevuti da un server non autenticato. Controllare /etc/polygun-bridge/install.report al termine.

Per aggiornare una release con layout current già attiva, usare un checkout pulito e revisionato come root. SHA indica il commit completo revisionato. Lo staging locale attiva la notifica di disponibilità. Il gestionale mostra lo stato della manutenzione senza eseguire operazioni privilegiate.

    sh scripts/stage.sh "$SHA"
    sh scripts/update.sh "$SHA"

L'attivazione ferma solo polygun-bridge.service e crea un archivio cifrato. La candidata verifica Telegram, identità del titolare, token gestionale tramite getMe e integrità del DB prima di aprire la ricezione. Il controllo attende per 60 secondi un indicatore con lo stesso InvocationID di systemd. Non certifica la successiva stabilità del polling o l'accesso a tutti i provider.

Se fallisce l'avvio, il processo candidato deve essere fermo prima del ripristino. Si recuperano release precedente e database in pausa e si richiede il riavvio. Se rimane /opt/polygun-bridge/maintenance, mantenere fermo il servizio e verificare manualmente current, database e archivio di rollback prima di togliere il blocco. Una perdita di alimentazione, una modifica delle unità o un errore successivo al controllo iniziale richiedono intervento separato.

## Gestione universale, schema 3

Conservare il file protetto esistente. BRIDGE_PROVIDERS=polygun è il valore iniziale. /providers e /connections elencano gli adattatori configurati. /providers select polygun cambia la selezione. /providers off polygun interrompe la consultazione e memorizza la pausa. /providers on polygun richiede una nuova connessione. Dopo un ripristino riabilitare separatamente i provider desiderati e verificare /status prima di /resume.

Il comando /sources format ID json:link usa il campo link come URL. La presenza contemporanea di link e url è ambigua. Le voci Backup e ripristino e Aggiornamenti rimandano alle procedure locali autorizzate. Nessun comando remoto esegue operazioni privilegiate.

## Consultazione del catalogo

1. Nella chat privata verificare /connections. Con /providers on polygun si avvia la connessione e se ne riceve lo stato.
2. Scegliere /providers select polygun e verificare /status. La pausa e l'arresto di emergenza sospendono le nuove osservazioni.
3. Aprire personalmente nel provider la schermata informativa. Non aprire pagine di esportazione o prelievo.
4. Usare /inline oppure /inline 2 per consultare le pagine locali. I pulsanti locali non modificano la schermata del provider. Le coordinate sono tastiera.riga.colonna.
5. Richiedere la lettura del dato visibile. Se non riconosciuto, il risultato resta incerto. Nessuna procedura gestionale consente di autorizzare callback o di inviare dati ai campi di input.

## Schermate e recupero dei guasti

Nella chat privata del proprietario selezionare il provider con `/providers select ID`.

1. Con `/menus [pagina]` consultare dieci revisioni per pagina in ordine di registrazione. Il timestamp UTC indica l'ultima osservazione. L'ID locale identifica la revisione.
2. Scegliere una schermata o digitare `/screen ID [pagina]`. Le coordinate partono da zero e indicano tastiera, riga e colonna. Un trattino sostituisce le etichette sconosciute o escluse. Un collegamento a una risposta diretta Telegram è distinto da una risposta attribuita a un pulsante.
3. Usare `/changes ID [pagina]` per confrontare la revisione precedente dello stesso messaggio. Un pulsante spostato può risultare rimosso e aggiunto. Se le impronte sono omesse il confronto non può rilevarne il cambiamento. Nessuno di questi comandi contatta il provider.
4. Controllare `/capabilities [pagina]` per stato dichiarato ed evidenze. Consultare `/connections` per lo stato corrente e l'attesa residua. `/providers on ID` avvia la connessione nel runtime e rispetta il limite Telegram anche dopo un riavvio. Dopo un errore di identità verificare localmente ID e username prima di riattivare.
5. Con `/notify EVENTO on` o `off` configurare anche keyboard_changed, menu_ambiguous, provider_offline, provider_recovered e flood_wait. Un limite esplicito del bot gestionale accorpa per tipo le notifiche differite. Il monitor ne riprende una per ciclo e ricontrolla le preferenze. Un timeout con esito incerto può comportare la perdita della notifica.

Per la ricerca tramite URL, evitare una conversazione in attesa di input. Il bridge rifiuta l'invio in presenza di richieste esplicite di risposta, messaggi uscenti, inoltrati o indicatori sensibili riconosciuti. Lo stato interno del bot remoto non è osservabile integralmente.
