# Architettura universale

## Percorso di una richiesta

1. Telethon consegna i messaggi delle fonti abilitate. Il registro delle fonti mantiene ID, tipo, formato e stato. La coda comune conserva il messaggio e lo stato della validazione.
2. Il proprietario sceglie un provider in Aiogram e richiede una consultazione esplicita. Il registro controlla identità, stato globale, pausa locale, capacità e disponibilità. Il limite economico appartiene al provider. La validazione comune richiede importi positivi.
3. Per un ID della coda SQLite impedisce una seconda consultazione della stessa richiesta per provider e account. Un altro provider può consultarla indipendentemente. Le consultazioni dirette senza ID sono ripetibili. La coda resta comune e lo storico delle consultazioni è separato.
4. Ogni adattatore ha un solo invio in corso e un timeout proprio. La connessione iniziale viene tentata al massimo tre volte per errori di rete con attese di 0, 1 e 3 secondi. Dopo un timeout il registro pianifica una riconnessione limitata per il singolo provider. La scadenza FloodWait persiste per peer. Il comando on attende la nuova connessione e restituisce lo stato risultante. Nessun reinvio automatico della consultazione.
5. Il registro salva le risposte validate, marca come unknown quelle non riconosciute e sospende le richieste interrotte. Al riavvio le operazioni pending diventano suspended. Un arresto non ritira messaggi già consegnati.

## Confini di fiducia

Una installazione ha un proprietario Telegram. Al primo avvio viene associato al DB, gli avvii con un altro ID vengono rifiutati. I provider condividono la sessione Telethon del titolare, SQLite e il processo. Errori di un adattatore sono isolati logicamente. Una caduta del trasporto comune interessa tutti. Gli adattatori sono codice locale fidato, senza sandbox. Nessun caricamento di moduli da input Telegram.

BRIDGE_PROVIDERS nel file locale protetto elenca le factory abilitate, separate da virgole. Il valore predefinito è polygun. Ogni factory riceve solo le proprie chiavi dichiarate. I segreti restano fuori dai manifest. La connessione attiva è effimera. Selezione, sospensione, soglie, preferenze e formati persistono in SQLite. Il cambio di provider non cambia il proprietario.

## Migrazione

La v3 aggiunge provider_accounts, mappings, snapshots e consultations con chiavi esterne e trigger di audit. I dati precedenti rimangono nelle tabelle originali. Le risposte storiche prive di account non vengono attribuite arbitrariamente. Il nuovo storico interroga le consultazioni separate. Il ripristino di un archivio v2 migra la copia temporanea. La configurazione e la sessione restano separate. La ripresa richiede attivazione dei provider e sblocco globale. Verificare su copia prima dell'uso su Linux.

## Catalogo inline e sicurezza

La migrazione 4 crea screens e controls senza eliminare le tabelle precedenti. Il ripristino migra le copie di schema 2 e 3 prima della pubblicazione in pausa. Ogni schermata ha un riferimento esterno alla versione di mappatura del provider e dell'account. Il registro filtra il peer, la connessione, la pausa individuale e l'arresto globale. Il catalogo rifiuta mittenti diversi dal peer, messaggi uscenti, inoltri e messaggi tramite altri bot. Il runtime osserva NewMessage e MessageEdited. Il lettore può inoltre censire l'ultima schermata richiesta esplicitamente.

Il catalogo non dispone del client necessario per inviare richieste. Unica sede del clic applicativo è security/inline.py. La politica richiede contemporaneamente callback, categoria informativa o di navigazione e corrispondenza esatta con un vincolo revisionato di provider, peer, versione, menu, azione, testo e impronta dei byte. Le esclusioni esplicite precedono la verifica del vincolo. URL, input, configurazioni, operazioni finanziarie, richieste di password e voci sconosciute restano senza esecuzione. Nessuna approvazione si apprende automaticamente dalle osservazioni.

Il riconoscimento linguistico è parziale. Un'etichetta in una lingua ignota può rimanere sconosciuta. Il blocco predefinito vale anche in quel caso. La tabella di approvazione in produzione è vuota. I test autorizzano una callback sintetica nel solo processo pytest. Le policy non sono modificabili da Telegram. Gli adattatori sono codice fidato nel processo. Prima di accettarne uno nuovo verificare che non effettui chiamate dirette al di fuori della politica.

Le risposte sensibili non devono essere richieste. Telethon consegna gli aggiornamenti della sessione in memoria prima del filtro applicativo. Il catalogo non salva corpi testuali, URL o callback in chiaro e omette etichette sospette. Non usare fonti che contengono segreti. I filtri euristici non possono garantire il riconoscimento di ogni possibile segreto arbitrario né cancellano dati storici.

## Consultazione locale e recupero · #13

Gli eventi Telethon di creazione e modifica passano da Registry a Catalog. Il confronto delle coordinate distingue le variazioni di tastiera dalle revisioni prive di cambiamenti visibili. Il dispatcher Aiogram ammette collegamenti locali di sola lettura a screen e changes con ID numerico. La query ripete il controllo di provider e account. La navigazione locale funziona anche durante una sospensione e non crea consultazioni.

Dopo tre errori transitori consecutivi di connessione il monitor pianifica nuovi cicli con intervalli crescenti da 30 a 900 secondi. Una pausa annulla il tentativo. Il recupero ripete solo la connessione. I termini FloodWait del peer e i rinvii espliciti del bot gestionale sono separati in SQLite. Il ritardo ordinario per errori di rete resta in memoria. I rinvii del gestionale conservano solo nomi di eventi ammessi e una scadenza per proprietario. La rimozione prima dell'invio evita il replay in caso di esito incerto, con possibile perdita dopo un arresto improvviso.
