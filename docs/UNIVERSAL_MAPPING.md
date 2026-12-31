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
