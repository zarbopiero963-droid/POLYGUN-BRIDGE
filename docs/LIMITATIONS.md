# Manuale tecnico e limiti

Il runtime richiede attivazione locale. Telethon riceve eventi e Aiogram gestisce il proprietario esclusivamente in privato. Il database SQLite locale contiene messaggi in chiaro. Usare un volume protetto e autorizzare solo fonti pertinenti. La transazione di intake serializza il controllo e la registrazione. Per fonte, stesso ID o stesso contenuto comportano scarto anche a distanza di tempo. Messaggi con più URL o oltre un'ora vengono sospesi. Il parser conserva campi JSON piatti e righe chiave-valore. L'accettazione indica un link consultabile, senza attestare la correttezza semantica del pronostico.

Una richiesta informativa per volta, timeout complessivo 25 secondi, attesa FloodWait del lettore persistente in SQLite, riconnessioni Telethon limitate. Il gestionale non inoltra il corpo delle risposte. Le etichette riportate dal proprietario sono indizi visivi. Markets e Search Markets sono alias, con emoji decorative ai bordi. Serve un solo candidato per la lettura richiesta. Nessun callback autentico è stato fornito, quindi il registro degli abbinamenti verificati è vuoto. Le schermate da sole non autorizzano alcun clic. Serviranno una revisione dei byte esatti per bot e azione e un validatore della relativa risposta. Prelievi, trasferimenti ed esportazioni restano esclusi dal perimetro delle letture. Non esiste uno sblocco dal gestionale.

Il lettore richiede una risposta diretta nella stessa chat al messaggio esatto. Le modifiche di una schermata richiedono lo stesso ID, una modifica recente, testo cambiato e validazione della schermata. Eventi concorrenti già rilevati vengono rifiutati. La gestione dei clic e delle modifiche è provata solo sinteticamente. Lo stato received non certifica prezzi, saldo o significato economico. Restano da verificare Telegram, H24 e la copertura degli eventi. Vedere anche [compatibilità dei segnali](ISSUE_20_COMPATIBILITY.md). Nessuna API sviluppatori, conferma di ordine o modalità PAPER.

## Fonti economiche

[Indice PolyGun](https://polygun.gitbook.io/polygun-docs/llms.txt), Quick Start, FAQ, Navigating, Buying Positions, Trading Mode, Trade Threshold, Wallet, Managing your Portfolio, [Dynamic Fees](https://polygun.gitbook.io/polygun-docs/telegram-bot-user-guide/dynamic-fees) e [Slippage Tolerance](https://polygun.gitbook.io/polygun-docs/telegram-bot-user-guide/copy-trading/slippage-tolerance).

Secondo lo scenario del supporto in #3 il minimo è 1,10 USD, la commissione standard è 1% in acquisto e vendita e quella di acquisto può scendere allo 0,5% sopra 0,90 USD per share. A 0,90 resta l'1%. Nessun arrotondamento monetario. La documentazione pubblica descrive una curva dinamica senza formula completa. support_fee modella solo lo scenario del supporto. Restano da quantificare costi Polymarket e rete. La profondità del book determina lo slippage. La tolleranza massima configurabile riguarda solo copy trading. Nessun riscontro su fondi reali.

## Riproduzione

    python3.12 -m venv .venv
    .venv/bin/python -m pip install . pytest
    .venv/bin/python -m pip check
    .venv/bin/python -m pytest

Su da399ca sono stati installati pacchetti da wheel locali nei container python:3.12-slim-bookworm e ubuntu:24.04 con python3.12-venv. systemctl daemon-reload era simulato. Verificati pip check, backup manuale, proprietari, modi 0600 e uscita network_disabled come polygun. Nessun boot reale. L'archivio Fernet richiede memoria proporzionale al DB. Lo schema 2 aggiunge indici. Il ripristino ammette la versione corrente. La chiave sullo stesso host non protegge da compromissione root.

## Limiti dell'integrazione operativa

Lettura del messaggio visibile facoltativa, senza aggiornamento della schermata. Le notifiche sono soggette alla disponibilità del bot e al limite di invio. Interruzioni inferiori all'intervallo di monitoraggio di cinque secondi possono sfuggire. Il controllo di stabilità precede il polling. Dopo l'apertura del servizio non è sicuro sovrascrivere automaticamente un database che ha già ricevuto nuovi eventi. Vedere [prove e limiti](INTEGRATION_REPORT.md).

Il catalogo osserva solo messaggi ricevuti o consultati durante il funzionamento autorizzato. Non effettua scansioni retroattive. Telethon consegna i messaggi in memoria prima del filtro. Il catalogo esclude corpi, destinazioni in chiaro ed etichette sconosciute. I filtri linguistici e di contenuto sono euristici, possono rifiutare anche testo innocuo e non coprono ogni lingua. I controlli sconosciuti restano comunque inaccessibili. Nessuna deduzione di selezione o prezzo per la #20.

## Cronologia e ripresa

Le pagine mostrano lo stato locale al momento della lettura. Nuove osservazioni possono spostare gli elementi tra pagine. Usare l'ID della revisione per tornare alla stessa schermata. Un cambiamento della chiave HMAC o della mappatura può rendere diverse impronte della stessa destinazione. Gli elementi oscurati per sicurezza non permettono un confronto completo. La cronologia non ricostruisce modifiche avvenute durante una disconnessione.

Gli intervalli di riconnessione sono minimi e dipendono dal monitor e dall'orologio del sistema. Errori di identità richiedono intervento locale. Le notifiche dopo un limite esplicito conservano un evento per tipo e proprietario. La consegna può andare persa dopo timeout o interruzione. Nessuna certificazione H24 o di interazione autentica.
