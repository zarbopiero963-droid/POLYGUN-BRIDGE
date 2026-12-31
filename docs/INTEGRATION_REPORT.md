# Verifiche di integrazione · PR #10

| Livello | Prova | Confine |
|---|---|---|
| Pacchetto operativo | test_production_no_fakes e ricerca nel sorgente | Nessun trasporto dimostrativo o ricevitore simulato nel pacchetto |
| Librerie | test_telethon_message, test_dispatcher_private_messages | Oggetti Message reali costruiti con dati sintetici e Dispatcher Aiogram locale |
| Flusso | test_runtime_to_private_dispatcher | Ricezione, parser, coda, SQLite, dispatcher, registro, adattatore, snapshot e risposta privata. Rete, polling e invio simulati |
| Correlazione | test_edited_dashboard, test_direct_reply_rejected, test_unknown | Eventi sintetici, nessuna garanzia sul formato autentico |
| Riavvio | test_flood_reopen e test_activation | Riapertura SQLite effettiva, sostituzione release e ripristino reali in directory temporanee. Comandi systemd simulati |
| Linux | tests/install-container.sh | Due container isolati, dipendenze via HTTPS con CA attendibile, pip check, backup, controllo permessi e uscita con rete Telegram disattivata |
| Servizio reale | Da eseguire | Accesso personale, sessione 2FA, token, dashboard, callback, allarmi, disconnessioni, reboot, timer e H24 |

Eseguire da un checkout pulito con Docker disponibile. La prova monta il bundle pubblico delle CA di sistema in sola lettura. Non monta le credenziali.

    sh tests/install-container.sh python:3.12-slim-bookworm
    sh tests/install-container.sh ubuntu:24.04

## Regole informative

Le etichette sono quelle della documentazione ufficiale. La sintassi di estrazione è un'ipotesi conservativa da verificare. Una riga deve avere una chiave riconosciuta, due punti e valore numerico con unità quando richiesta. Risposte prive di riscontro restano unknown. Per URL espliciti occorre riferimento al messaggio inviato o corrispondenza univoca del link. Per callback occorre la modifica dello stesso messaggio o una risposta diretta. Il saldo e il capitale impegnato negli ordini possono essere letti dalla dashboard già visibile. La data visualizzata è quella del messaggio, che può essere precedente alla consultazione.

Il valore degli ordini limite aperti è capitale impegnato. Il bridge non deduce il numero di ordini. Non vengono ricostruite singole posizioni da aggregati. Nessun comando di trading. PolyCopy resta privo di factory.

Le notifiche usano Bot API e preferenze locali. Un errore di autenticazione impedisce la notifica se il bot stesso è irraggiungibile. Le interruzioni brevi possono sfuggire al monitor. Lo staging di una release è locale. Non sono previsti download automatici di codice da provider esterni.
