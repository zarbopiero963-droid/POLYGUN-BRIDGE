# Manuale tecnico e limiti

Il runtime richiede attivazione locale. Telethon riceve eventi e Aiogram gestisce il proprietario esclusivamente in privato. Il database SQLite locale contiene messaggi in chiaro. Usare un volume protetto e autorizzare solo fonti pertinenti. La transazione di intake serializza il controllo e la registrazione. Per fonte, stesso ID o stesso contenuto comportano scarto anche a distanza di tempo. Messaggi con più URL o oltre un'ora vengono sospesi. Il parser conserva campi JSON piatti e righe chiave-valore. L'accettazione indica un link consultabile, senza attestare la correttezza semantica del pronostico.

Una richiesta informativa per provider alla volta. Il limite complessivo del lettore è 25 secondi. Il termine FloodWait del peer è persistente in SQLite. Il trasporto condiviso e il processo restano punti comuni di guasto. Le notifiche sono best effort e il RetryAfter del gestionale resta in memoria.

Il gestionale restituisce i valori estratti in privato. La mappatura 2 accetta solo un sottoinsieme di etichette documentate ed esplicitamente valorizzate. Nessuna garanzia che la grafica Telegram reale adotti il separatore e le unità riconosciute. Una modifica concorrente dello stesso messaggio può rimanere ambigua. Le risposte non riconosciute sono escluse dagli snapshot. I prezzi non sono prezzi garantiti di esecuzione. Nessuna API sviluppatori, conferma di ordine o modalità PAPER.

## Fonti economiche

[Indice PolyGun](https://polygun.gitbook.io/polygun-docs/llms.txt), Quick Start, FAQ, Navigating, Buying Positions, Trading Mode, Trade Threshold, Wallet, Managing your Portfolio, [Dynamic Fees](https://polygun.gitbook.io/polygun-docs/telegram-bot-user-guide/dynamic-fees) e [Slippage Tolerance](https://polygun.gitbook.io/polygun-docs/telegram-bot-user-guide/copy-trading/slippage-tolerance).

Secondo main e #3 il minimo è 1,10 USD, la commissione standard è 1% in acquisto e vendita e quella di acquisto scende sempre allo 0,5% sopra 0,90 USD per share. A 0,90 resta l'1%. Nessun arrotondamento monetario. La documentazione pubblica descrive una curva dinamica senza formula completa. support_fee modella solo lo scenario del supporto. Restano da quantificare costi Polymarket e rete. La profondità del book determina lo slippage. La tolleranza massima configurabile riguarda solo copy trading. Nessun riscontro su fondi reali.

## Riproduzione

    python3.12 -m venv .venv
    .venv/bin/python -m pip install . pytest
    .venv/bin/python -m pip check
    .venv/bin/python -m pytest

Su da399ca sono stati installati pacchetti da wheel locali nei container python:3.12-slim-bookworm e ubuntu:24.04 con python3.12-venv. systemctl daemon-reload era simulato. Verificati pip check, backup manuale, proprietari, modi 0600 e uscita network_disabled come polygun. Nessun boot reale. L'archivio Fernet richiede memoria proporzionale al DB. Lo schema 2 aggiunge indici. Il ripristino ammette la versione corrente. La chiave sullo stesso host non protegge da compromissione root.
