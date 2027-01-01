# Architettura universale

## Percorso di una richiesta

1. Telethon consegna i messaggi delle fonti abilitate. Il registro delle fonti mantiene ID, tipo, formato e stato. La coda comune conserva il messaggio e lo stato della validazione.
2. Il proprietario sceglie un provider in Aiogram e richiede una consultazione esplicita. Il registro controlla identità, stato globale, pausa locale, capacità e disponibilità. Il limite economico appartiene al provider. La validazione comune richiede importi positivi.
3. Per un ID della coda SQLite impedisce di duplicare il primo tentativo della stessa richiesta per provider e account. Un altro provider può consultarla indipendentemente. Le consultazioni dirette senza ID sono ripetibili. La coda resta comune e lo storico delle consultazioni è separato.
4. Ogni adattatore ha un solo invio in corso e un timeout proprio. La connessione iniziale viene tentata al massimo tre volte per errori di rete con attese di 0, 1 e 3 secondi. Dopo un timeout di lettura il monitor attende almeno cinque secondi prima di tentare la riconnessione. Nessun reinvio automatico della consultazione.
5. Il registro salva le risposte validate, marca come unknown quelle non riconosciute e sospende le richieste interrotte. Al riavvio le operazioni pending diventano suspended. Un arresto non ritira messaggi già consegnati.

## Confini di fiducia

Una installazione ha un proprietario Telegram. Al primo avvio viene associato al DB, gli avvii con un altro ID vengono rifiutati. I provider condividono la sessione Telethon del titolare, SQLite e il processo. Errori di un adattatore sono isolati logicamente. Una caduta del trasporto comune interessa tutti. Gli adattatori sono codice locale fidato, senza sandbox. Nessun caricamento di moduli da input Telegram.

BRIDGE_PROVIDERS nel file locale protetto elenca le factory abilitate, separate da virgole. Il valore predefinito è polygun. Ogni factory riceve solo le proprie chiavi dichiarate. I segreti restano fuori dai manifest. La connessione attiva è effimera. Selezione, sospensione, soglie, preferenze e formati persistono in SQLite. Il cambio di provider non cambia il proprietario.

## Migrazione

La v3 aggiunge provider_accounts, mappings, snapshots e consultations con chiavi esterne e trigger di audit. I dati precedenti rimangono nelle tabelle originali. Le risposte storiche prive di account non vengono attribuite arbitrariamente. Il nuovo storico interroga le consultazioni separate. Il ripristino di un archivio v2 migra la copia temporanea. La configurazione e la sessione restano separate. La ripresa richiede attivazione dei provider e sblocco globale. Verificare su copia prima dell'uso su Linux.

La ricostruzione della #8 deriva da main dopo la #21. Le richieste restano nella coda comune, mentre lo storico e la sospensione di una consultazione si riferiscono alla singola coppia provider e account. La ripetizione del comando iniziale resta bloccata. Per recuperare una consultazione vedere la procedura manuale in OPERATIONS.md. I dati della vecchia tabella polygun_responses restano leggibili nel database precedente e migrato. Per le nuove consultazioni il runtime usa il registro e non copia i corpi privati delle risposte. Un collegamento Telegram correlato non costituisce conferma del significato economico.

Le connessioni iniziali partono in parallelo. Il primo provider connesso rende disponibile il gestionale senza attendere quelli lenti. L’identità errata del solo provider configurato impedisce l’avvio. Una configurazione incompleta viene isolata se rimane almeno un provider registrato. Cambiare l’identità Telegram di un provider già memorizzato richiede una nuova mappatura revisionata.

## Schema v4 e ciclo di vita

La migrazione transazionale conserva gli ID v3 e introduce retry_of. Un indice univoco protegge il tentativo iniziale e un secondo indice impedisce più tentativi pending sullo stesso segnale per provider e account. Ogni ID precedente può essere usato una sola volta. Un trigger verifica stato, provider, account, azione e segnale della consultazione precedente. Gli archivi v2 e v3 sono verificati contro il rispettivo schema prima di aggiornare la copia temporanea. La nuova versione accetta anche gli archivi v4.

La disattivazione locale interrompe connessione e lettura e attende la chiusura. Una riattivazione sovrapposta attende il rilascio delle risorse. Lo spegnimento del runtime chiude gli adattatori prima della sessione Telethon, senza trasformare una normale uscita in una pausa persistente. Nessun recupero di connessione effettua letture automatiche.

## Osservazione passiva e SQLite v5

Telethon consegna nuovi messaggi e modifiche al registro. Il registro controlla stato e provider connesso. Catalog verifica origine e contesto, separa provider e account e scrive screens e controls in una transazione. Lo stesso percorso serve durante le consultazioni. Il catalogo è privo di client Telegram. La paginazione Aiogram è locale e riservata al proprietario.

La v5 segue la v4 ufficiale con retry_of, che resta invariata. Un database sperimentale della vecchia #12 con numero v4 incompatibile viene rifiutato. Conservare la copia originale. La riconnessione dopo FloodWait o timeout riguarda la connessione del provider e non ripete la consultazione. Restano valide le condizioni di /retry.

Le associazioni tra controlli e risposte richiedono un abbinamento univoco nella stessa mappatura. La navigazione richiede sia i byte verificati con validatore di risposta sia il consenso nel registro di codice per provider, peer, versione, menu, azione, testo e impronta. Entrambi i registri di produzione sono vuoti. Prelievi, trasferimenti e chiavi sono esclusi. Nessuno sblocco dal gestionale.

### Separazione delle impronte

La chiave casuale locale di 32 byte genera tramite HMAC-SHA-256 una chiave per provider, account e versione della mappatura. I tag h1 usano domini distinti per destinazione, controllo e struttura della schermata. Le etichette sconosciute non sospette contribuiscono solo al tag del controllo. Gli indicatori di credenziali, codici numerici e frasi di recupero vengono filtrati prima del calcolo. Variazioni del solo segreto escluso non generano revisioni. Un segreto privo di indicatori può risultare indistinguibile da un normale testo breve. Le euristiche non offrono una garanzia assoluta.

La verifica dei callback usa un registro separato, vuoto in produzione. Il digest di autorizzazione si calcola in memoria e non è il tag del catalogo. Conoscere il database, o anche la chiave del catalogo, non concede diritti di navigazione. Proteggere separatamente chiave e database perché il possesso di entrambi consente confronti su valori prevedibili.

## Consultazione locale e recupero · #13

Gli eventi Telethon di creazione e modifica passano da Registry a Catalog. Il confronto delle coordinate distingue le variazioni di tastiera dalle revisioni prive di cambiamenti visibili. Il dispatcher Aiogram ammette collegamenti locali di sola lettura a screen e changes con ID numerico. La query ripete il controllo di provider e account. La navigazione locale funziona anche durante una sospensione e non crea consultazioni.

Dopo tre errori transitori consecutivi di connessione il monitor pianifica nuovi cicli con intervalli crescenti da 30 a 900 secondi. Una pausa annulla il tentativo. Il recupero ripete solo la connessione. I termini FloodWait del peer e i rinvii espliciti del bot gestionale sono separati in SQLite. Il registro salva scadenza e numero di guasti di rete nella tabella settings di SQLite v5 per provider e account. La pausa globale sospende la pianificazione. La riattivazione esplicita può anticipare l’attesa di rete, preservando il limite Telegram. I rinvii del gestionale conservano solo nomi di eventi ammessi e una scadenza per proprietario. La rimozione prima dell'invio evita il replay in caso di esito incerto, con possibile perdita dopo un arresto improvviso.
