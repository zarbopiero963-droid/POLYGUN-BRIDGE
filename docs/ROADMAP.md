# Roadmap numerata e subentro

1. **0.5.1 · #2 · PR #4**. Ripristinare gli import, integrare ricezione e controllo, verificare stato persistente, sicurezza e manutenzione offline. Revisione indipendente sullo SHA della PR. Il riferimento ufficiale resta main.
2. **0.5.2 · regressioni offline**. Estendere formati per fonte, gestione degli inoltri tra fonti e conservazione dati. Coprire tutte le notifiche, gli errori autenticazione e i guasti di storage. Estendere le prove sintetiche Aiogram e svolgere il collaudo di carico.
3. **0.6 · #6**. Provare unità e timer su VM pulite, interruzione durante aggiornamento, rollback successivo al riavvio, ripristino a freddo e rotazione chiavi. Completare il rapporto di installazione.
4. **0.6 · #5**. Dopo la fase offline, con il titolare verificare autenticazione, accessi alle fonti e limiti Telegram. Validare separatamente i menu PolyGun, messaggi modificati, risposta inattesa, campi economici e tipologie di mercato. Conservare solo esempi autorizzati e depurati. Nessun ordine.
5. **1.0**. Prova H24 e riavvio controllato, verifica di conformità privata, rapporto dei requisiti effettivamente collaudati e revisione indipendente positiva prima del merge. Eventuali operazioni personali restano esterne.

## Verifica delle undici anomalie su d60e4d13a116e63e248a6858863a75d72d8629c2

Il branch era avanti di sei commit e 45 file rispetto all'antenato 93defb5. Nessun test tracciato, pytest senza raccolta. Import mancanti per parsers.messages e management_bot.commands. Le dichiarazioni storiche in ACTIVITY non sono prove riproducibili.

| N. | Riscontro iniziale | PR #4 e limiti |
|---|---|---|
|1|Loop sleep senza client|Runtime asincrono, sessione autorizzata, identità verificate, arresto congiunto. Prova sintetica|
|2|Solo RecordingReceiver|NewMessage filtrato per chat e stato. Permessi reali da provare|
|3|Solo FakeTransport|Reader Telethon esplicito, callback esatte e URL. Mancano interpretazione delle schermate e modifiche in linea|
|4|Sottostringa nel dominio|Lista stretta di URL HTTPS. Query e URL localizzati esclusi|
|5|python3 generico e utente assente|3.12 esplicito, account di servizio, pacchetto installato. Debian richiede 3.12 già disponibile|
|6|Solo pytest|Installazione pacchetto e pip check in Actions|
|7|start automatico azzerava la pausa|boot non riattiva e sospende richieste interrotte|
|8|Copia SQLite in chiaro|Fernet, chiave separata, configurazione e DB, ripristino in pausa. Timer da provare|
|9|Copia singolo file|Cambio release e recupero DB su eccezione del controllo offline. Resta il guasto dopo lo start|
|10|Nessun test presente|Suite in tests/test_bridge.py e prove container. Fasi autentiche aperte|
|11|.gitignore identico a #1, SECURITY.md con paragrafo aggiuntivo obsoleto|PR basata su dev/offline-bridge-0.5 senza toccare questi due file. Allineare il paragrafo sui backup prima dell'integrazione in main|

La [matrice](REQUIREMENTS_MATRIX.md) segue main 0b7243490bedfb03bc85d0fe2467faf40c9f5a8f. Nessun merge eseguito.

## Priorità integrativa, issue #7 e PR #8

1. Base universale e regressioni sintetiche sul ramo dev/universal. Revisionare il delta rispetto alla PR #4 e preservare la priorità del README su main.
2. Verificare su VM la migrazione 2→3, il ripristino, le rotazioni di configurazione e gli arresti durante consultazioni simultanee. Estendere audit e collaudo H24 con #6.
3. Proseguire con #5 solo dopo la fase offline. Verificare le mappature PolyGun insieme al proprietario prima di interpretare le schermate.
4. Rivalutare PolyCopy solo quando saranno disponibili riscontri e documentazione adeguati. Nessuna attivazione automatica.

## Integrazione operativa · #9 e PR #10

1. Riesaminare il delta #4 → #8 → #10, nell'ordine delle basi. La PR #1 condivide due file con il branch iniziale. Prima dell'integrazione riconciliare il testo di SECURITY.md sulla cifratura e preservare le esclusioni Git.
2. Dopo approvazione indipendente dei singoli SHA, integrare le dipendenze in ordine e far riesaminare una PR complessiva dal ramo di sviluppo verso main aggiornato. Rieseguire CI su ogni SHA risultante. Non assumere che la revisione di una base copra i commit successivi.
3. Provare gli aggiornamenti su systemd reale e verificare i casi #5 e #6. Conservare localmente i dati reali. Completare il dettaglio delle singole posizioni e degli ordini solo su formati verificati.

## Estensione inline · #11 e PR #12

1. Revisionare #12 sullo SHA della #10 dopo le dipendenze #4 e #8. Conservare #1 separata e risolvere la divergenza SECURITY.md nella futura integrazione verso main.
2. Verificare acquisizione passiva, revisioni, associazioni e controlli locali su un account autorizzato. Escludere prelievi, chiavi e frasi di recupero da ogni collaudo.
3. Riesaminare esclusivamente le callback informative dimostrate, per singola versione. Non abilitare azioni sconosciute. Provare riconnessioni e riavvio su systemd reale prima del collaudo H24.

## Revisione dopo #12

1. Riesaminare #16 contro la base di #14. La CI originale di #14 termina con codice 5 per assenza di test. La #16 aggiunge verifiche di accesso indipendenti. La #4 contiene la correzione dell'installazione in CI.
2. Esaminare in ordine #4, #8, #10, #12 e #17. Verificare anche la compatibilità con #16 e riconciliare separatamente #1. Dopo approvazione, consolidare le modifiche sul ramo di sviluppo prima del riesame finale di #14 verso main. Rieseguire CI e revisione su ogni nuovo SHA.
3. Con il proprietario verificare i menu documentati, le modifiche Telegram e i tempi di attesa su account autorizzato. Mantenere bloccati i callback senza evidenza verificabile. Completare le prove di ripristino e continuità con systemd reale (#6).
