# Mappatura universale

Le strutture in models.py descrivono il contratto interno. Un adattatore traduce i dati di origine in JSON strutturato privo di segreti. snapshots.original conserva esattamente questo JSON prima della validazione e snapshots.normalized la serializzazione tipizzata. Non vengono copiate schermate arbitrarie del wallet. Il messaggio di una fonte autorizzata resta in messages.body.

| Entità | Identità e dati |
|---|---|
| Fonte | ID interno e Telegram, tipo, autorizzazione, attivazione, formato auto, text, json o json:campo per rinominare la chiave URL |
| Evento e mercato | UUIDv5 ottenuto dalla tupla provider, account, tipo, ID originale. URL, evento collegato, sport, competizione, partecipanti, orario, mercato, esiti, stato e aggiornamento |
| Economia | YES e NO e probabilità implicita fra 0 e 1, quota decimale almeno 1, liquidità, volume, valuta, minimo, commissioni in valuta e disponibilità dello slippage |
| Account | Saldo con valuta, posizione open o closed, ordine pending o completed, storico, prezzo medio, quantità, commissioni, ID transazioni e PnL |
| Menu | Chiave interna, etichette attese, versione, formati ed errori documentati. Elenchi vuoti restano privi di interpretazione |

Numeri economici in stringhe decimali con punto, senza simboli, separatori delle migliaia o esponenti. Nessun passaggio attraverso float. Campi opzionali mancanti restano null. Data e ora richiedono un fuso. Nessuna conversione automatica tra quote e probabilità, tassi e importi, YES e NO. Chiavi duplicate, campi sconosciuti e tipi incompatibili causano rifiuto. Un'identità con stessa revisione e mappatura ammette una sola rappresentazione originale. Un conflitto sospende la consultazione.

Il minimo riportato in #3 e README §9 riguarda PolyGun. Per gli acquisti sopra 0,90 USD il supporto indica 0,5%, altrimenti 1%. La tolleranza configurabile riguarda il copy trading. Non trasferire queste condizioni ad altri provider. Le cifre effettive non sono state collaudate.

## Preparazione della issue #20

`Market` separa l’evento (`event_id`), il mercato (`market_id` e `market_type`), il periodo (`period`) e la linea (`line`, Decimal con segno). La selezione contiene `label`, `participant` e `outcome` distinti. Si può rappresentare Over 2.5 YES con label Over, linea "2.5" ed esito YES. Un esito NO non modifica la selezione. Sport, periodo e partecipante possono mancare. Non si presume che un mercato sia sportivo o binario.

Questi campi appartengono al contratto dati. Il parser attuale non ricava una selezione dal testo libero. Restano aperti il dizionario dei mercati, le regole di precedenza per fonte e la risoluzione univoca mediante catalogo reale. Vedere [limiti del parser](ISSUE_20_COMPATIBILITY.md).

## Letture informative PolyGun

Le mappature 3 e 3-visible conservano in original.quoted_values soltanto token numerici con unità riconosciute. La normalizzazione usa stringhe decimali, converte i centesimi di dollaro in dollari e conserva la precisione. La data proviene dal messaggio o dalla modifica. L'ID originale identifica il messaggio nella chat del provider. Gli aggregati portfolio_summary e orders_summary non identificano posizioni o ordini singoli. La lista market_list contiene soltanto link ammessi.

I test usano righe con etichetta, due punti e valore. L'unità deve essere esplicita, in dollari o USD, oppure in centesimi con ¢ per YES e NO. Valori duplicati o ambigui non producono istantanee. La sintassi resta da verificare su risposte autentiche.

I token economici di una risposta a un URL possono essere analizzati come unassigned_quote. Questo modello transitorio non accetta URL, ID di evento o mercato, periodo, linea né selezione valorizzati. Non è ammesso da save, neppure senza azione attesa. Il registro riceve soltanto correlated. Il modello Market resta disponibile per dati identificati da una futura mappatura verificata. Le istantanee delle versioni precedenti non vengono cancellate né rivalidate. Non considerarle prova di una selezione verificata.
