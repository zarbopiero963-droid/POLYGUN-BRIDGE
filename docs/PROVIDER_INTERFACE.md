# Interfaccia provider

Il Protocol Adapter in providers/base.py richiede manifest, connect() asincrono e read(action, argument) asincrono. La factory locale riceve client, servizio e dizionario delle sole variabili config_keys. Non inserire token o sessioni nel manifest.

- Manifest contiene ID stabile, nome, versione adattatore, versione mapping, ID Telegram, documentazione, capacità, limiti, menu, formati, errori e data facoltativa di verifica. La registrazione rifiuta modifiche allo stesso manifest senza incremento di versione.
- connect verifica l'identità prima di abilitare l'adattatore. Sollevare ConnectionError per un guasto transitorio o PermissionError per identità incompatibile.
- read accetta le azioni interne markets, balance, portfolio e orders. Soltanto markets può ricevere un argomento. Validare il dominio nel provider. Questi nomi appartengono al gestionale.
- Result con stato received richiede payload JSON conforme al tipo richiesto. Gli stati unknown, missing e changed non autorizzano ulteriori azioni. Rispettare cancellazione e FloodWait. Non registrare risposte private nei log.
- Il registro applica la selezione, i permessi, le scadenze e la persistenza. Le azioni finanziarie sono escluse dal contratto.

Lo stato `correlated` indica una risposta collegata alla richiesta senza estrazione di dati strutturati. Il registro registra solo tale esito. Lo stato `received` è riservato ai payload validati. I comandi ammessi derivano da READ_KINDS, separatamente dalle capacità descrittive. L'adattatore deve richiamare la verifica della consultazione corrente prima dell'invio dopo operazioni asincrone. Il lettore PolyGun applica questo controllo anche dopo l'apertura della conversazione.

## Chiusura e riattivazione

Ogni adattatore implementa `async close()` idempotente anche dopo una connessione parziale. Deve rilasciare le risorse proprie e propagare la cancellazione delle coroutine. Non deve disconnettere il client Telethon condiviso. Il registro attende la fine delle operazioni annullate prima della chiusura. La chiusura ha un timeout cooperativo pari al minore fra cinque secondi e il timeout del provider. Se fallisce, il registro riprova il rilascio prima di una nuova connessione. Non vengono caricati adattatori esterni non revisionati.

Per definire viste informative aggiuntive, dichiarare nel manifest la capacità e la relativa voce views. I nomi usano il prefisso view_ e il valore identifica lo schema informativo atteso. Il registro filtra stato ed evidenza e Aiogram crea i comandi locali disponibili. Queste viste non sono comandi del provider. I manifest restano codice locale revisionato. Cambiare versione quando si aggiunge una vista. Per la mappatura delle tastiere associare Catalog al provider, dichiarare le firme dei menu e le regole locali di classificazione. Non assegnare mai un'autorizzazione basandosi sulla sola classificazione.
