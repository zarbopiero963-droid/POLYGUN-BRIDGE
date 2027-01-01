# Compatibilità del runtime con la [issue #20](https://github.com/zarbopiero963-droid/POLYGUN-BRIDGE/issues/20)

La #21 recupera la consultazione manuale del link. Lo stato `accepted` del parser indica che il link supera i controlli locali. Non conferma mercato, selezione o esito. Nessuna richiesta viene convertita in ordine.

## Riscontri riproducibili

Eseguire `python -m pytest tests/test_issue20_compatibility.py` sul pacchetto installato. Sono prove del comportamento corrente, da aggiornare quando verrà implementato il contratto della #20.

| Ingresso | Comportamento attuale | Lavoro residuo |
|---|---|---|
| Esempio strutturato della #20 | Il percorso localizzato /it/sports/ viene respinto. Con /event/test passa solo il link perché le chiavi del testo sono minuscole e senza spazi. | Verificare le rotte ufficiali e interpretare le chiavi senza perdere campi. |
| Link ammesso seguito da Over 2.5 YES | Viene estratto il link. Il parser scambia anche https per una chiave e inserisce il resto della riga nel campo spurio `https`, senza strutturare la selezione. | Separare periodo, linea, selezione, partecipante ed esito. |
| JSON piatto | Conserva campi espliciti, anche esiti non verificati. Controlla con Decimal amount, price e odds. | Dare un significato a valuta, probabilità, quote decimali e americane, tipo di ordine, prezzo massimo e conflitti. |
| Configurazione per fonte | Registro, attivazione e formato auto/json/text. Il formato text può ancora riconoscere JSON. | Lingue, alias, valori predefiniti, limiti, durata e precedenza esplicita per fonte. |
| Coda e storico | Scarto per stesso ID o contenuto nella fonte, finestra fissa di un'ora, motivazioni persistenti. | Gestire revisioni dei segnali, conflitti, validità e deduplicazione configurabili. |

Il modello normalizzato distingue già evento, mercato, periodo, linea, selezione, partecipante ed esito. Mancano il dizionario sportivo e non sportivo, la verifica univoca mediante catalogo reale e il riepilogo al proprietario. Non dedurre l'opposto da NO. Occorre verificare regole, rimborsi, annullamenti, stato evento e disponibilità del mercato. Nella PR dedicata serviranno casi multilingue, più fonti indipendenti, ambiguità, scadenze, limiti e risposte sintetiche prima dei collaudi autentici. Nessuna modifica alle altre PR.

## Estrazione delle risposte informative

La prova test_price_not_selection separa i prezzi YES e NO della risposta dal lato scelto nel segnale. Il riferimento Telegram identifica il messaggio. Non prova che il mercato corrisponda alla selezione. Il lettore non compila la linea da una cifra presente nel testo libero e non attribuisce al messaggio un ID di mercato. Se il riferimento Telegram è valido, anche una risposta con link discordanti o più mercati resta correlated senza dati economici. Senza riferimento valido la consultazione viene sospesa. Per il dizionario e il confronto semantico rimane aperta la #20.

Un link evento, un link mercato o una sola coppia YES/NO non consentono di identificare univocamente una selezione. Per passare a un dato economico attribuibile serviranno evidenze verificabili sul provider e un confronto univoco delle dimensioni applicabili, inclusi periodo, linea, partecipante ed esito. Nessuna deduzione dal percorso URL, dall'ordine dei valori o da una somiglianza testuale.

## Cronologia dei menu

Gli ID di /screen identificano revisioni locali. Non sono identificativi di mercato, segnale o tentativo di /retry. Il test test_history_scope_and_hidden_text verifica che variazioni sintetiche di etichette Over 2.5 YES e NO rimangano nel catalogo senza generare istantanee economiche. Le dimensioni del modello Market e Selection restano separate. La cronologia non risolve il mercato, non verifica il regolamento e non aggiunge configurazioni per fonte o un dizionario.
