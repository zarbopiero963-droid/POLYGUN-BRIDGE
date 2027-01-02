# Manuale operativo per i collaudi

## Installazione isolata

Su un host dedicato Debian 12 o Ubuntu 24.04 con systemd, predisporre Python 3.12 con venv, pip e sqlite3 con serialize. Il Python di sistema di Debian 12 non soddisfa il requisito. Conservare l'interprete in un percorso leggibile dall'utente di servizio anche con ProtectHome. Usare un checkout pulito e revisionato. Il nome polygun e le directory del servizio devono essere dedicati.

    sudo env PYTHON312=/usr/bin/python3.12 sh scripts/install.sh
    sudoedit /etc/polygun-bridge/bridge.env

Adattare il percorso dell'interprete. Il file root 0600 contiene le sole credenziali locali richieste dal modello .env.example. Inserire ID proprietario, dati API personali, token del gestionale e identità verificata del bot PolyGun (username e ID numerico). Il modello ha campi vuoti. Impostare TELEGRAM_SESSION_PATH=/var/lib/polygun-bridge/owner.session, POLYGUN_DB=/var/lib/polygun-bridge/bridge.sqlite e POLYGUN_ENABLE_NETWORK=0. Nessuna credenziale in argomenti, commit, log o issue.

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
- /history elenca gli ID, /stats i conteggi e /logs i codici. /markets ID consulta un elemento in coda, /markets URL un link diretto. /markets, /balance, /portfolio e /orders riconoscono la dashboard ma non eseguono clic in assenza di callback verificati. Usare manualmente la chat PolyGun. Se manca il riferimento diretto nella risposta a un URL, la richiesta in coda viene sospesa. Leggere i risultati nella chat originale. In caso di timeout verificare manualmente prima di ogni nuova consultazione.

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

## Aggiornamento controllato

Usare un checkout pulito del commit revisionato, come root. La release installata deve usare il collegamento current e il servizio deve essere attivo. Per installazione e aggiornamento pip usa il bundle CA di sistema oppure BRIDGE_CA_BUNDLE con il percorso di un bundle PEM attendibile verificato localmente. PIP_TRUSTED_HOST viene rifiutato. Il rapporto di installazione è in /etc/polygun-bridge/install.report.

    sh scripts/stage.sh "$SHA"
    sh scripts/update.sh "$SHA"

Lo staging annuncia il commit locale al gestionale. /updates mostra la release e il numero di archivi di rollback. /backup mostra l'ultima esecuzione registrata dello script di backup. Nessuno di questi comandi Telegram avvia operazioni privilegiate.

Il programma crea una copia cifrata prima della migrazione. Durante la manutenzione blocca la ricezione applicativa. In modalità connessa controlla identità, getMe e integrità del database. In modalità locale verifica il database senza accedere a Telegram. La candidata deve restare attiva con lo stesso InvocationID e indicatore per 15 secondi consecutivi entro 90 controlli. Se fallisce, lo script arresta la candidata e verifica che sia ferma prima di ripristinare software e dati in pausa. Controllare /status, provider e coda prima di riprendere.

Se rimane /opt/polygun-bridge/maintenance fermare il servizio e verificare manualmente collegamento current, archivio .sealed, stato SQLite e processo attivo. Un guasto dopo l'apertura della ricezione richiede verifica manuale per non sovrascrivere nuovi dati. La prova non copre interruzioni di alimentazione né sostituzione delle unità systemd.

Il comando precedente `sh scripts/update.sh DATA_DIR BACKUP_DIR` rimane disponibile solo per la copia cifrata. Con rete a zero il processo esegue il ciclo locale. Lasciando il flag vuoto termina senza avviare i client. Usare esclusivamente il servizio dedicato, evitando processi concorrenti sulla stessa sessione.

## Disinstallazione conservativa

Eseguire un backup prima di procedere. Come root eseguire `sh scripts/uninstall.sh --keep-data` dal checkout. Le unità vengono arrestate e rimosse e la directory delle release viene spostata sotto /opt in una directory privata. Sono conservati utente, chiave, configurazione, sessione, archivi e dati. Revocare personalmente la sessione Telegram se il servizio viene dismesso.

## Gestione universale, schema 5

Conservare il file protetto esistente. BRIDGE_PROVIDERS=polygun è il valore iniziale. /providers e /connections elencano gli adattatori configurati. /providers select polygun cambia la selezione. /providers off polygun interrompe la consultazione e memorizza la pausa. /providers on polygun richiede una nuova connessione. Dopo un ripristino riabilitare separatamente i provider desiderati e verificare /status prima di /resume.

Il comando /sources format ID json:link usa il campo link come URL. La presenza contemporanea di link e url è ambigua. Ripristino live e Aggiornamenti rimandano alle procedure locali autorizzate. Nessun comando remoto esegue operazioni privilegiate.

Un BRIDGE_PROVIDERS vuoto usa polygun. Indicare gli ID separati da virgole. Il timeout locale BRIDGE_TIMEOUT_POLYGUN è facoltativo e usa secondi, con valore predefinito 30 e massimo 120. Il lettore PolyGun mantiene il proprio limite interno di 25 secondi. Consultare /capabilities per le evidenze e /connections per lo stato. I pulsanti della dashboard privi di callback verificato restano nascosti. Usare /markets URL oppure /markets ID. Dopo un timeout controllare /connections. Il monitor tenta la riconnessione mentre il servizio è attivo. Per anticipare una normale attesa di rete usare /providers on polygun. Non viene ripetuto automaticamente alcun invio.

L'ID del proprietario viene associato al database al primo avvio, anche locale. Usare un database separato per i test offline. Prima della migrazione conservare una copia cifrata v2, v3 o v4 verificata e la vecchia release. Il ripristino con la nuova release migra la copia a v5 in pausa. Per ritornare alla versione precedente utilizzare la copia e il software della versione precedente.

## Recupero manuale di una consultazione

1. Controllare la chat del provider. Un timeout può verificarsi dopo la consegna del messaggio. Attendere se non è chiaro cosa sia accaduto.
2. Verificare la selezione con /providers. Se i tentativi iniziali sono esauriti o la lettura è andata in timeout, usare `/providers on ID_PROVIDER` e verificare /connections. Questo riapre solo la connessione, senza ripetere una lettura. Se appare “chiusura fallita”, il provider è bloccato finché non riesce il rilascio delle risorse.
3. In /history individuare l'ID della consultazione, prima colonna. Solo per l'ultimo tentativo suspended o unknown associato a un segnale valido, inviare personalmente `/retry ID_CONSULTAZIONE`. Per esempio, con consultazione 17 e segnale 5 usare `/retry 17`. Non usare 5. Ogni tentativo resta nello storico e può avere un solo successore.
4. Le consultazioni dirette senza ID di coda non sono recuperabili con /retry. Le risposte received o correlated, la revoca della fonte, la scadenza, la pausa e l'arresto bloccano il recupero. Non viene riattivata una coda sospesa da un arresto di emergenza o da un ripristino.

## Lettura visibile facoltativa

Per impostazione predefinita usare /markets ID o /markets URL. Per leggere anche l'ultimo messaggio già visibile, impostare localmente POLYGUN_VISIBLE_READS=1 nel file protetto e riavviare. Aprire personalmente la schermata desiderata. Senza argomento /markets cerca i link ammessi, /balance il saldo negoziabile, /portfolio gli aggregati e /orders il capitale impegnato. Il lettore non preme pulsanti e non cerca indietro nella cronologia. Verificare sempre updated_at e la chat originale. Se non ci sono dati riconoscibili non viene salvata alcuna istantanea.

Il termine FloodWait di PolyGun resta nel database anche dopo il riavvio, inclusa la ricerca iniziale del bot. Trascorsa l'attesa, se offline usare /providers on polygun. Il limite RetryAfter delle notifiche è separato e persistente. Gli avvisi differiti sono accorpati per tipo e persistono tra i riavvii.

### Età del messaggio visibile

Le soglie sono una scelta prudenziale del bridge, senza garanzia di freschezza del provider. Mantenere sincronizzato l'orologio del sistema. Il controllo usa UTC e la data di invio originale. Una modifica può interessare solo la tastiera e non prolunga la validità.

| Età alla lettura | Classificazione | Risultato |
|---|---|---|
| Da 0 a 60 secondi inclusi | Recente | Solo campi riconosciuti, con avviso e data del messaggio o dell'ultima modifica |
| Oltre 60 secondi e fino a 15 minuti inclusi | Storico | Avviso senza valori |
| Oltre 15 minuti | Scaduto | Avviso senza valori |
| Data assente, senza fuso, non valida, anteriore al 14 agosto 2013 UTC o futura | Non verificabile | Avviso senza valori |

Anche una modifica anteriore all'invio, futura o malformata rende il messaggio non verificabile. Nessuna tolleranza per date future. Per gli ultimi tre casi lo storico conserva la consultazione come unknown senza salvare un'istantanea. Aggiornare personalmente la schermata del provider. Un messaggio recente può contenere dati già vecchi alla fonte.

### Risposte a /markets URL e /markets ID

Un riferimento diretto valido prova solo la correlazione Telegram. Senza una mappatura verificata del mercato e della selezione, il gestionale indica correlated e non mostra né registra prezzi, volume o liquidità. Vale anche per link identici, più mercati o link discordanti. Una risposta priva di riferimento diretto valido rimane sospesa. Nessuna ripetizione automatica. Con la lettura visibile /markets senza argomento può elencare i link ammessi, senza associare loro prezzi.

## Consultazione del catalogo

1. Nella chat privata verificare /connections. Con /providers on polygun si avvia la connessione e se ne riceve lo stato.
2. Scegliere /providers select polygun e verificare /status. La pausa e l'arresto di emergenza sospendono le nuove osservazioni.
3. Aprire personalmente nel provider la schermata informativa. Non aprire pagine di esportazione o prelievo.
4. Usare /inline oppure /inline 2 per consultare le pagine locali. I pulsanti locali non modificano la schermata del provider. Le coordinate sono tastiera.riga.colonna.
5. Richiedere la lettura del dato visibile. Se non riconosciuto, il risultato resta incerto. Nessuna procedura gestionale consente di autorizzare callback o di inviare dati ai campi di input.

### Chiave del catalogo

Il primo utilizzo del catalogo crea automaticamente `catalog.key` nella directory privata del database. Nell'installazione standard il percorso è `/var/lib/polygun-bridge/catalog.key`, proprietario polygun, file 0600 e directory 0700. Ogni directory dati rappresenta un'installazione. Il servizio rifiuta file non privati, collegamenti o chiavi di lunghezza errata. Se la chiave è danneggiata, fermare il servizio e recuperarla dalla copia sicura.

Il backup SQLite e quello della configurazione escludono la chiave. Custodirne una copia separata e protetta. Per mantenere la continuità su un altro host ripristinarla prima di avviare il servizio. In sua assenza viene generata una nuova chiave. Lo storico resta disponibile e la prima osservazione di ogni messaggio genera una nuova revisione. La chiave degli archivi ha uno scopo diverso e non va riutilizzata.

All'apertura di un database v5 precedente e durante backup e ripristino vengono ritirati gli identificativi non protetti, le relative etichette, impronte e firme delle schermate. Restano revisioni, coordinate e relazioni. La bonifica non modifica le copie già prodotte o eventuali residui su disco. Conservare i vecchi archivi in ambiente protetto secondo la politica di conservazione.

## Schermate e recupero dei guasti

Nella chat privata del proprietario selezionare il provider con `/providers select ID`.

1. Con `/menus [pagina]` consultare dieci revisioni per pagina in ordine di registrazione. Il timestamp UTC indica l'ultima osservazione. L'ID locale identifica la revisione.
2. Scegliere una schermata o digitare `/screen ID [pagina]`. Le coordinate partono da zero e indicano tastiera, riga e colonna. Un trattino sostituisce le etichette sconosciute o escluse. Un collegamento a una risposta diretta Telegram è distinto da una risposta attribuita a un pulsante.
3. Usare `/changes ID [pagina]` per confrontare la revisione precedente dello stesso messaggio. Un pulsante spostato può risultare rimosso e aggiunto. Se le impronte sono omesse il confronto non può rilevarne il cambiamento. Nessuno di questi comandi contatta il provider.
4. Controllare `/capabilities [pagina]` per stato dichiarato ed evidenze. Consultare `/connections` per lo stato corrente e l'attesa residua. `/providers on ID` avvia la connessione nel runtime e rispetta il limite Telegram anche dopo un riavvio. Dopo un errore di identità verificare localmente ID e username prima di riattivare.
5. Con `/notify EVENTO on` o `off` configurare anche keyboard_changed, menu_ambiguous, provider_offline, provider_recovered e flood_wait. Un limite esplicito del bot gestionale accorpa per tipo le notifiche differite. Il monitor ne riprende una per ciclo e ricontrolla le preferenze. Un timeout con esito incerto può comportare la perdita della notifica.

Per la ricerca tramite URL, evitare una conversazione in attesa di input. Il bridge rifiuta l'invio in presenza di richieste esplicite di risposta, messaggi uscenti, inoltrati o indicatori sensibili riconosciuti. Lo stato interno del bot remoto non è osservabile integralmente.

### Diagnostica del recupero automatico

Usare `/connections` per controllare il provider. Dopo errori transitori il monitor riprova la connessione con intervalli crescenti da 30 a 900 secondi dopo il ciclo iniziale. Una lettura interrotta da un errore di rete lascia almeno cinque secondi prima del recupero automatico. Se la chiusura fallisce il monitor ritenta il rilascio, senza aprire una seconda connessione mentre restano risorse da chiudere. Pausa e arresto impediscono la pianificazione automatica.

In caso di identità rifiutata o configurazione non valida, verificare localmente sessione, identità, configurazione e orologio. Dopo la correzione usare `/providers on ID` oppure riavviare se è cambiato l'ambiente. Il comando non annulla le scadenze obbligatorie, neppure dopo disattivazione o riavvio. Non modificare manualmente le scadenze in SQLite. Il recupero non ripete le consultazioni sospese. Prima di un eventuale `/retry` verificare personalmente l'esito nella chat del provider.

## Pannello privato

Usare `/menu` per aprire il [pannello Telegram](TELEGRAM_PANEL.md). Solo il proprietario autenticato può configurare fonti, editor e profili. Stop controllato arresta il motore di ricezione e conserva il gestionale. Il riavvio del processo passa da `/restart` con conferma e da Restart=on-failure dell'unità installata. Se la chat è irraggiungibile, dalla macchina amministrata usare `sudo systemctl restart polygun-bridge.service` e verificare lo stato prima di riprendere. Un riavvio non sblocca un'emergenza.

### Copie permanenti del gestionale

Il servizio scrive nella directory privata del database. La sottodirectory `snapshots/` contiene archivi cifrati con nome UTC e suffisso `.sealed`. Conservare separatamente `snapshots.key` (0600, proprietario del servizio) e `catalog.key`. Chiavi, configurazione Linux e sessione Telegram non fanno parte di queste copie. Il timer root continua a usare le proprie chiavi e procedure. Un archivio locale e la chiave sulla stessa macchina non proteggono dalla compromissione dell'account di servizio. Trasferire le copie e le chiavi separatamente in luogo sicuro.

Il ripristino guidato scrive solo in `snapshots/restore-*/bridge.db`. È una copia SQLite in chiaro privata, sospesa, con provider disattivati. Verificare lo spazio disponibile, custodire o rimuovere manualmente le copie di prova dopo il controllo e gestire la conservazione degli archivi. Il bot non applica una rotazione automatica né sostituisce il file live. Per il recupero del servizio fermare prima servizio e timer, seguire la procedura locale di ripristino con la chiave corrispondente e verificare proprietario, permessi, integrità e pausa prima di riattivare.
