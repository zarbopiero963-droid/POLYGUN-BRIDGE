# Integrazione operativa · ricostruzione della #10

Base ff1da884, schema SQLite v4. Il ramo originale della #10 resta separato. La ricostruzione riprende le funzioni mancanti sul runtime della #21 e sul registro della #22. Il vecchio client di prova e il ricevitore simulato erano già assenti. La registrazione delle capacità conserva il blocco dei callback privi di evidenza autentica. Una coincidenza di URL senza riferimento Telegram esplicito, ammessa dal ramo originale, resta insufficiente.

| Verifica | Prova riproducibile | Limite |
|---|---|---|
| Ricezione → coda → comando privato → registro → risposta → SQLite | test_runtime_to_private_dispatcher | Dispatcher e modelli Telegram reali, trasporti simulati |
| Prezzi e aggregati | test_telethon_message, test_price_not_selection, test_visible_no_click | Formati sintetici, nessuna certezza sul formato effettivo |
| Correlazione e modifiche | test_edited_dashboard, test_market_correlation, test_navigation.py | Abbinamento di callback solo nei test |
| Recupero | test_lookup_flood_restart, test_flood_reopen, test_provider_recovery.py | Riapertura SQLite reale. Nessuna richiesta ripetuta automaticamente |
| Avvisi | test_notifications, test_notification_retry_persistent | Bot API simulata |
| Attivazione | test_activation, test_gate_released_only_while_connected | File, SQLite e cifratura reali. Comandi systemd simulati |

## Riproduzione

Usare Python 3.12 e un ambiente virtuale. Installare il pacchetto con pytest ed eseguire dalla radice `python -m pytest`. Per i collaudi offline preparare immagini locali Debian 12 e Ubuntu 24.04 con Git, setpriv, runuser, Python 3.12 con venv, certificati CA e una directory dedicata di wheel per il progetto, setuptools e pytest.

    sh tests/linux-offline.sh IMMAGINE_LOCALE /percorso/assoluto/wheels

Il test usa Docker senza rete, simula systemctl e opera solo nella copia temporanea. Installa, avvia in modalità locale, verifica backup e ripristino, prepara una release, la attiva e provoca un guasto dopo il segnale di disponibilità. Verifica il ritorno alla release precedente e disinstalla conservando i dati. Il candidato usa lo stesso sorgente in una seconda directory. Non è un aggiornamento di una VPS.

Per una verifica separata dell'installazione con rete e CA di sistema usare `sh tests/install-container.sh python:3.12-slim-bookworm` oppure `sh tests/install-container.sh ubuntu:24.04`. Anche qui systemctl è simulato. Non montare credenziali.

## Collaudi mancanti

Con il proprietario verificare credenziali e 2FA, formati di risposta, effettiva disponibilità delle funzioni, notifiche private, disconnessioni, timer, riavvio reale e funzionamento H24. Nessun ordine, trasferimento, prelievo o esportazione di chiavi. PolyCopy resta disabilitato.

## Seconda revisione della #23

Il test del flusso /markets 1 ora richiede correlated e l'assenza del prezzo nel gestionale e nel database. L'aspettativa precedente accettava una coppia di prezzi dopo la sola conferma del link evento. test_recent_balance_dispatcher verifica separatamente il percorso positivo fino alla risposta protetta e all'istantanea di saldo. tests/test_read_evidence.py copre soglie temporali, date anomale, edit, prezzi non attribuibili, mercati multipli e ambiguità della selezione. I dati Telegram sono sintetici.
