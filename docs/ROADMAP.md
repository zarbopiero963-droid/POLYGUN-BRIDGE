# Roadmap numerata e subentro

La sostitutiva della #4 parte da main 50ac3c0. Mantiene i controlli delle #1, #18 e #19 e aggiunge il rollback sul fallimento immediato di systemctl. Restano aperte la prova reale e la verifica dei guasti tardivi. Il prospetto seguente è storico.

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

1. Base universale e regressioni sintetiche sul ramo dev/universal-clean. Revisionare il delta rispetto alla PR #21 e preservare la priorità del README su main.
2. Verificare su VM la migrazione 2→3, il ripristino, le rotazioni di configurazione e gli arresti durante consultazioni simultanee. Estendere audit e collaudo H24 con #6.
3. Proseguire con #5 solo dopo la fase offline. Verificare le mappature PolyGun insieme al proprietario prima di interpretare le schermate.
4. Rivalutare PolyCopy solo quando saranno disponibili riscontri e documentazione adeguati. Nessuna attivazione automatica.

## Ricostruzione della #10
1. Riesaminare il collegamento operativo, la lettura passiva e il rollback limitato alla manutenzione.
2. Dopo approvazione, trattare separatamente il catalogo inline e la cronologia dei menu.
3. Completare il formato dei segnali nella #20. Confermare i formati del provider e collaudare systemd e H24 con il proprietario.

## Ricostruzione della #12 su main dopo #23

1. Revisionare migrazione v5, osservazione degli aggiornamenti e paginazione privata.
2. Verificare con il proprietario le schermate informative effettive e le lingue necessarie. Non esplorare funzioni finanziarie o di esportazione.
3. Trattare separatamente il recupero dei menu della #17 e la semantica dei segnali della #20. Nessuna selezione economica deriva dalla posizione o dall'etichetta di un pulsante.

## Ricostruzione della #17 dopo la #24

1. Riesaminare il ramo dev/menu-clean su main e2296472. Verificare navigazione privata, revisioni v5 con impronte HMAC e ripresa delle connessioni. La #17 originale resta aperta fino all'approvazione e ai controlli successivi al merge.
2. Affrontare separatamente la #20 con dizionario verificato, configurazioni per fonte e controlli di ambiguità.
3. Completare l'audit funzionale delle 30 sezioni. La verifica automatica confronta titoli e testo dei requisiti con la matrice, senza attestare l'implementazione di ogni voce.
4. Organizzare con il proprietario installazione, autenticazione, verifiche informative Telegram e PolyGun, systemd reale e continuità H24.

## Dopo le otto integrazioni

1. Revisionare la PR della [issue #20](ISSUE_20_COMPATIBILITY.md). Parser e riepilogo sono collegati al gestionale. Il dizionario è locale e la risoluzione positiva è verificata soltanto con dati sintetici.
2. Verificare con il proprietario la completezza del catalogo reale e dei regolamenti prima di abilitare mapping specifici. Mantenere separati i callback.
3. Audit funzionale delle 535 voci, installazione controllata e collaudi autentici Telegram, PolyGun, systemd e H24 ancora da eseguire.

## Estensione della PR #26

1. Revisione indipendente della [matrice della issue #20](ISSUE_20_MATRIX.md) e dei percorsi guidati.
2. Conferma con il proprietario delle identità, dei formati osservati e dei regolamenti. Nessuna rotta remota abilitata dal pannello.
3. Audit delle 535 voci e collaudi reali separati dopo autorizzazione.

La terza revisione della PR #26 copre UI01–UI16, parser condivisi, mapping multilinea e copie persistenti. Validare separatamente le tastiere su Android e le procedure amministrative sul sistema reale.
