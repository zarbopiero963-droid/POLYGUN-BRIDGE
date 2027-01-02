# Segnali informativi · issue #20

## Prova locale

Gli URL e i dati seguenti sono illustrativi. In una fonte autorizzata in modalità automatica il formato strutturato è il seguente.

```text
URL: https://polymarket.com/it/sports/demo/match
Market: Total Goals
Selection: Over 2.5
Outcome: YES
Amount: 5 USD
Order: Limit
Max Price: 0.65
```

Per la forma compatta usare una delle prime due righe qui sotto. La terza e la quarta mostrano il linguaggio naturale controllato. Inviare ogni esempio separatamente.

```text
https://polymarket.com/it/sports/demo/match + Over 2.5 YES
https://polymarket.com/it/sports/demo/match Under 3 NO
https://polymarket.com/it/sports/demo/match scelgo più di 2.5 NO
https://polymarket.com/it/sports/demo/match I choose home YES
```

Una sorgente JSON può usare un singolo oggetto piatto.

```json
{"url":"https://polymarket.com/event/demo","market":"player points","participant":"Demo","period":"quarter 1","selection":"under","line":"7.5","outcome":"NO","american_odds":"+120"}
```

## Impostazioni private

Sostituire -42 con l'ID Telegram della fonte già autorizzata. I comandi di gestione richiedono il proprietario in chat privata. Usare un comando per messaggio.

```text
/sources format -42 standard
/signals -42 {"language":"it","fields":{"pick":"selection"},"aliases":{"sopra":"over"},"amount":"5","order":"limit","max_price":"0.65","ttl":300,"dedup":"semantic","precedence":"reject"}
/signals -42
/sources off -42
/sources on -42
/signal
/signal 1
```

- `/sources format` accetta auto (default), standard (una coppia campo e valore per riga), compact, natural, text (strutturato o compatto con frasi controllate), json e json:chiave per rinominare URL. In auto, text e json un URL isolato, eventualmente accompagnato dal solo importo numerico, resta una consultazione manuale storica tramite /markets ID. Usare standard per esigere un segnale con selezione ed esito. Nessuna consultazione parte automaticamente.
- `/signals ID` legge la configurazione. Il JSON aggiorna soltanto le proprietà indicate, sostituendo per intero le singole mappe. Usare {} per svuotare una mappa, null per cancellare importo, ordine o limite. Gli aggiornamenti valgono per i nuovi messaggi. La cronologia è locale in settings_history. Disattivare la fonte impedisce l'accesso ai dettagli e la consultazione delle richieste.
- `language` vale auto, it o en. Le chiavi canoniche inglesi sono sempre valide. Auto e it ammettono anche evento, mercato, selezione, partecipante, periodo, linea, esito, importo, ordine, prezzo, prezzo massimo, quota decimale, quota americana e competizione. Le selezioni italiane includono casa, ospite, pareggio, vittoria, più di e meno di. Le frasi controllate richiedono il link iniziale e ammettono solo il prefisso della lingua selezionata o entrambi in auto.
- `fields` mappa nomi di campo locali a chiavi canoniche minuscole con spazi. `aliases` mappa selezioni locali a etichette canoniche. Usare da una a quattro parole minuscole, fino a 40 caratteri e 24 voci per mappa. Nessuna ridefinizione dei termini riservati. Alias e lingua non traducono YES o NO.
- `amount` e `max_price` nelle impostazioni richiedono stringhe decimali. `order` vale market o limit, solo informativo. Con `precedence=message` (default) il segnale può sostituire importo e tipo ordine. Con reject, differenze esplicite vengono respinte. Il tetto di fonte può solo essere ridotto. Limit richiede un tetto effettivo.
- `ttl` da 1 a 3600 secondi, default 3600. Si usa la prima scadenza fra data Telegram, origine inoltrata disponibile e timestamp dichiarato. Una modifica osservata sospende la richiesta anche durante la pausa. Per correggere inviare un nuovo ID e contenuto. Nessuna ricostruzione delle modifiche non ricevute.
- `dedup=exact` blocca ID o identico testo nella stessa fonte anche dopo riavvio. semantic aggiunge il confronto dei campi normalizzati, esclusa la scadenza, con decimali equivalenti. Non si può disattivare la protezione di base. Nessuna scadenza automatica dei duplicati.

## Grammatica e dizionario locale

Massimo 4096 caratteri. Chiavi senza distinzione di maiuscole, underscore equivalenti agli spazi. Rifiuto di chiavi sconosciute, duplicate, mancanti o vuote. Per i segnali sono obbligatori URL, Selection e Outcome. L'assenza di Market non introduce un mercato predefinito. In forma compatta sono possibili over, under, home, away, draw, btts e relativi alias. Non inserire testo libero aggiuntivo.

- URL HTTPS esatto su polymarket.com o www.polymarket.com, percorso event, market o sports con 1–6 segmenti alfanumerici ASCII, trattini o underscore. Prefissi facoltativi it, en, es, fr, de, pt, pl, ja, ko, zh. Nessuna query, frammento, porta o decodifica. Massimo 1024 caratteri. L'ammissione sintattica non attesta l'esistenza della pagina.
- Event è il riferimento evento esplicito confrontato con event_id. Sport, Competition e Participant sono dimensioni testuali indipendenti. Nessuna deduzione dallo slug. I nomi usano lettere, cifre, spazi, underscore, punto, apostrofo o trattino, fino a 80 caratteri.
- Period facoltativo tra full, first half, second half, primo tempo, secondo tempo, intero evento, oppure period, quarter, set, inning, half seguiti da un intero 1–99. Nessuna equivalenza implicita fra periodi. Line può essere separata o inserita dopo la selezione, mai entrambe. Outcome è YES o NO. NO non implica mai la selezione contraria.
- Importo positivo USD (suffisso facoltativo), Price e Max Price in (0,1], Decimal Odds maggiore di 1, American Odds con segno e modulo 100–999999999. Scegliere al massimo una fra Price, Decimal Odds e American Odds. Nessuna conversione di quote. Numeri in base dieci con punto, massimo 12 cifre per parte e senza esponente. Timestamp ISO 8601 con fuso orario.
- Il testo filtrato per contenuti riservati non viene inoltrato. Non inserire credenziali o dati privati nei segnali o negli alias.

| Market | Selection e vincoli |
|---|---|
| moneyline | home, away, draw oppure win con partecipante |
| home win, away win, draw | rispettivamente home, away, draw |
| over under, total goals, total points, total games, total sets, total runs, total hits | over o under con linea non negativa |
| btts | btts |
| spread, handicap | home o away con linea anche negativa, oppure nome del mercato con linea e partecipante |
| exact score | due interi di 1–3 cifre separati da trattino |
| player points, player goals, player prop | partecipante e over o under con linea. Player prop ammette anche proposition senza linea |
| non sport | proposition con partecipante esplicito |

Sport è aperto, inclusi tennis, basket, baseball e hockey. Per estendere il lessico modificare MARKETS e i vincoli del parser con test positivi e negativi. Questa tabella non attesta il supporto di alcun provider.

## Risultati e verifiche residue

`/signal` elenca le ultime 20 richieste. `/signal ID` legge i dati locali e rivaluta la scadenza. La fonte resta separata dal provider selezionato. Il comando usa solo l'ultima revisione di ciascuna istantanea market del provider, account e versione di mapping correnti. Una versione precedente aperta non sostituisce una successiva chiusa. La verifica richiede catalogo completo, regole di liquidazione, rimborsi e validità dell'evento certificati dall'adattatore per quel tipo di mercato, URL esatto, ID evento e mercato, selezione, partecipante, lato, periodo e linea compatibili, stato open e aggiornamento entro 60 secondi. Quote dichiarate nel segnale restano indicative. Prezzo e limite si confrontano solo con il lato richiesto.

- invalid_signal, incomplete_signal, restricted_content, parameter_conflict e price_conflict indicano rifiuto. I contenuti riservati generano solo evento locale generico. duplicate blocca la ripetizione.
- stale indica scadenza o data Telegram futura, edited sospende l'originale. unverified_market include assenza di prove, indisponibilità o dimensioni discordanti. ambiguous indica più corrispondenze. amount_conflict e price_conflict segnalano vincoli economici incompatibili.
- matched indica una corrispondenza informativa singola. Anche in questo caso la richiesta resta sospesa e il riepilogo non autorizza ordini. Ogni consultazione di dettaglio del segnale registra solo ID locale ed esito negli eventi.

PolyGun mantiene vuoto verified_signal_markets. Nessun mercato verificato autenticamente. Prima di abilitarne uno occorrono evidenze reali complete dal proprietario, normalizzazione nel relativo adattatore, verifica dei regolamenti e nuova revisione. I link correlati, le impronte HMAC e le etichette dei pulsanti non costituiscono queste prove. PolyCopy resta inattivo.

Il percorso operativo è runtime → Intake → parsers/signals.py → SQLite v5 → /signal → signals/resolution.py. I vecchi test test_issue20_compatibility.py descrivono esclusivamente la funzione storica parse_message, esclusa dal percorso operativo. Eseguire `python -m pytest tests/test_signals.py tests/test_connected.py` per parser, configurazione, risoluzione sintetica e dispatcher offline. Restano i collaudi autentici.

## Estensione a pulsanti

Usare [il pannello guidato](TELEGRAM_PANEL.md) per configurare e provare anche regole a colonne, prefisso, filtro sport, avvisi per fonte e associazione provider/account. I comandi JSON preesistenti restano disponibili. La conferma in Cronologia avvia una consultazione informativa distinta dalla risoluzione economica e dalla sola anteprima. Le modifiche del parser sono versionate. La [matrice della issue ampliata](ISSUE_20_MATRIX.md) distingue prove eseguite e collaudi residui.
